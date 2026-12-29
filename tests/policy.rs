use cam_coprocessor::{
    Action, Band, Body, Decision, Mode, Problem, Purpose, Reading, Site, Stop, Tool,
};
use std::cmp::Reverse;

fn flat(w: usize, h: usize) -> Vec<Band> {
    vec![Band::default(); w * h]
}

fn patch(bands: &mut [Band], w: usize, x: usize, y: usize, r: usize, lo: u8, hi: u8) {
    for (i, b) in bands.iter_mut().enumerate() {
        let d = (i % w).abs_diff(x).pow(2) + (i / w).abs_diff(y).pow(2);
        if d <= r * r {
            b.lo = lo;
            b.hi = hi;
        }
    }
}

fn dwell(p: &Problem, x: usize, y: usize, d: u8) -> Action {
    let c = Site(y * p.dimensions().0 + x);
    Action::Cut(p.segments().find(|(_, s)| s.ends() == (c, c)).unwrap().0, d)
}

fn realize(p: &Problem, t: &mut Tool<'_>, z: &mut [u8], h: Body, expected: Action, why: Purpose) {
    assert_eq!(t.choose().unwrap(), Decision::Take(expected, why));
    let ticket = t.commit(t.propose(expected).unwrap()).unwrap();
    assert!(t.choose().is_err());
    let reading = p.apply(z, h, expected).unwrap();
    t.observe(Some(Reading::exact(ticket, reading))).unwrap();
    assert_eq!(t.estimate(h), Some(&*z));
}

fn two_patches() -> Problem {
    let mut b = flat(17, 9);
    for x in [4, 12] {
        patch(&mut b, 17, x, 4, 2, 0, 6);
    }
    patch(&mut b, 17, 4, 4, 1, 6, 6);
    b[4 * 17 + 14].lo = 6;
    Problem::new(17, 9, b).unwrap()
}

#[test]
fn same_start_same_center_but_the_ring_changes_the_last_cut() {
    let p = two_patches();
    for h in [Body::ALL[0], Body::ALL[4]] {
        let mut z = p.blank();
        let mut t = Tool::new(&p, 5, &z, 255, 3, Mode::Dual).unwrap();
        realize(&p, &mut t, &mut z, h, dwell(&p, 4, 4, 6), Purpose::Work);
        assert_eq!(t.mask(), 17);
        realize(
            &p,
            &mut t,
            &mut z,
            h,
            Action::Probe(Site(2 * 17 + 4)),
            Purpose::Sense,
        );
        assert_eq!(t.mask(), h.bit());
        let next = if h.radius() == 1 {
            // The stroke from 11 to 13 ties the dwell at 13 for useful
            // removal and wins on the specified row-major start order.
            let ends = (Site(4 * 17 + 11), Site(4 * 17 + 13));
            let seg = p.segments().find(|(_, s)| s.ends() == ends).unwrap().0;
            Action::Cut(seg, 6)
        } else {
            dwell(&p, 12, 4, 6)
        };
        realize(&p, &mut t, &mut z, h, next, Purpose::Work);
        assert_eq!((t.remaining(), t.choose().unwrap()), (0, Decision::Finish));
        assert_eq!(p.score(&z).unwrap().remaining, 0);
    }
}

#[test]
fn strict_rate_tie_costs_a_last_earning_opportunity() {
    let p = two_patches();
    for h in [Body::ALL[0], Body::ALL[4]] {
        let mut z = p.blank();
        let mut t = Tool::new(&p, 1, &z, 255, 3, Mode::Rate).unwrap();
        realize(&p, &mut t, &mut z, h, dwell(&p, 4, 4, 6), Purpose::Work);
        realize(&p, &mut t, &mut z, h, dwell(&p, 12, 4, 6), Purpose::Work);
        assert_eq!(t.mask(), 17);
        realize(
            &p,
            &mut t,
            &mut z,
            h,
            Action::Probe(Site(2 * 17 + 4)),
            Purpose::Sense,
        );
        assert_eq!(
            t.choose().unwrap(),
            if h.radius() == 1 {
                Decision::Stop(Stop::Budget)
            } else {
                Decision::Finish
            }
        );
    }
}

// Exhaust the actual remaining action set, applying one command to every world.
fn best_total(p: &Problem, pairs: &[(Body, Vec<u8>)]) -> u32 {
    let mut best = 0;
    for (id, _) in p.segments() {
        for d in 1..=16 {
            let mut total = 0;
            let mut allowed = true;
            for (h, z) in pairs {
                let mut next = z.clone();
                p.apply(&mut next, *h, Action::Cut(id, d)).unwrap();
                let result = p.score(&next).unwrap();
                allowed &= result.lost == 0;
                total += p.score(z).unwrap().remaining - result.remaining;
            }
            if allowed {
                best = best.max(total)
            }
        }
    }
    best
}

#[test]
fn actual_paired_continuation_gain_is_twelve_for_probe_and_six_for_cut() {
    let p = two_patches();
    let mut possible = vec![(Body::ALL[0], p.blank()), (Body::ALL[4], p.blank())];
    for (h, z) in &mut possible {
        assert_eq!(p.apply(z, *h, dwell(&p, 4, 4, 6)).unwrap(), 6);
    }
    let best_branch_sum: u32 = possible.chunks(1).map(|w| best_total(&p, w)).sum();
    assert_eq!(best_branch_sum, 12);
    let mut immediate = 0;
    for (h, z) in &mut possible {
        let before = p.score(z).unwrap().remaining;
        assert_eq!(p.apply(z, *h, dwell(&p, 12, 4, 6)).unwrap(), 6);
        immediate += before - p.score(z).unwrap().remaining;
    }
    assert_eq!(immediate + best_total(&p, &possible), 6);
}

fn tight(optional: bool) -> Problem {
    let mut b = flat(17, 9);
    patch(&mut b, 17, 4, 4, 1, 1, 1);
    if optional {
        patch(&mut b, 17, 12, 4, 2, 0, 6);
    }
    Problem::new(17, 9, b).unwrap()
}

#[test]
fn only_a_diagnostic_cut_can_resolve_the_tight_feature() {
    let p = tight(true);
    for h in Body::ALL {
        let mut z = p.blank();
        let mut t = Tool::new(&p, 1, &z, 255, 3, Mode::Dual).unwrap();
        realize(
            &p,
            &mut t,
            &mut z,
            h,
            dwell(&p, 12, 4, 5),
            Purpose::Diagnostic,
        );
        assert_eq!(p.score(&z).unwrap().remaining, 5);
        realize(
            &p,
            &mut t,
            &mut z,
            h,
            Action::Probe(Site(2 * 17 + 12)),
            Purpose::Sense,
        );
        if h.radius() == 1 {
            let d = if h.gain() == 2 { 2 } else { 1 };
            realize(
                &p,
                &mut t,
                &mut z,
                h,
                dwell(&p, 4, 4, d + h.loss()),
                Purpose::Work,
            );
            assert_eq!(t.choose().unwrap(), Decision::Finish);
        } else {
            assert_eq!(t.choose().unwrap(), Decision::Stop(Stop::Infeasible));
        }
    }
    let p = tight(false);
    let t = Tool::new(&p, 1, &p.blank(), 255, 32, Mode::Dual).unwrap();
    assert_eq!(t.choose().unwrap(), Decision::Stop(Stop::Stalled));
}

#[test]
fn reserve_time_for_a_follow_up_probe_if_the_endpoint_cannot_separate() {
    let p = tight(true);
    let t = Tool::new(&p, 1, &p.blank(), 17, 2, Mode::Dual).unwrap();
    assert_eq!(t.choose().unwrap(), Decision::Stop(Stop::Stalled));
    let t = Tool::new(&p, 1, &p.blank(), 17, 3, Mode::Dual).unwrap();
    assert_eq!(
        t.choose().unwrap(),
        Decision::Take(dwell(&p, 12, 4, 1), Purpose::Diagnostic)
    );
}

#[test]
fn greedy_can_stall_with_perfect_body_knowledge() {
    let mut b = flat(9, 9);
    patch(&mut b, 9, 3, 4, 1, 11, 11);
    patch(&mut b, 9, 5, 4, 1, 0, 15);
    b[40].lo = 15;
    let p = Problem::new(9, 9, b).unwrap();
    let h = Body::new(1, 2, 0).unwrap();
    let mut z = p.blank();
    let mut t = Tool::new(&p, 1, &z, h.bit(), 5, Mode::Prepared).unwrap();
    for d in [15, 12] {
        realize(&p, &mut t, &mut z, h, dwell(&p, 3, 4, d), Purpose::Work)
    }
    assert_eq!(p.score(&z).unwrap().remaining, 4);
    let greedy = Tool::new(&p, 2, &z, h.bit(), 3, Mode::Known).unwrap();
    assert_eq!(greedy.choose().unwrap(), Decision::Stop(Stop::Stalled));
    realize(&p, &mut t, &mut z, h, dwell(&p, 5, 4, 15), Purpose::Prepare);
    for _ in 0..2 {
        realize(&p, &mut t, &mut z, h, dwell(&p, 5, 4, 16), Purpose::Work)
    }
    assert_eq!(t.choose().unwrap(), Decision::Finish);
}

#[test]
fn repeating_an_admitted_command_can_stop_removing_stock() {
    let p = two_patches();
    let h = Body::new(1, 2, 0).unwrap();
    let mut z = p.blank();
    let mut t = Tool::new(&p, 1, &z, 255, 3, Mode::Repeat).unwrap();
    for (depth, why) in [
        (4, Purpose::Work),
        (5, Purpose::Repeat),
        (5, Purpose::Repeat),
    ] {
        realize(&p, &mut t, &mut z, h, dwell(&p, 4, 4, 6), why);
        assert_eq!(z[72], depth);
    }
    assert_eq!(t.choose().unwrap(), Decision::Stop(Stop::Budget));
}

#[test]
fn optimized_greedy_matches_all_depths_on_nonuniform_multibody_cases() {
    for (seed, mask) in (1..=24).zip([1u8, 4, 37, 93, 145, 250, 255].into_iter().cycle()) {
        let z: Vec<u8> = (0..35).map(|i| ((i * seed + 17) % 5) as u8).collect();
        let bands = z
            .iter()
            .enumerate()
            .map(|(i, &v)| {
                let hi = v + (3 + i * 11 + seed as usize).rem_euclid(12) as u8;
                Band {
                    lo: hi.saturating_sub((i % 3) as u8),
                    hi,
                }
            })
            .collect();
        let p = Problem::new(7, 5, bands).unwrap();
        let t = Tool::new(&p, 1, &z, mask, 2, Mode::Passive).unwrap();
        let mut best = None;
        for (id, _) in p.segments() {
            for d in 1..=16 {
                let mut sum = 0;
                let mut worst = u32::MAX;
                let mut legal = true;
                for h in Body::ALL.into_iter().filter(|h| h.bit() & mask != 0) {
                    let mut next = z.clone();
                    p.apply(&mut next, h, Action::Cut(id, d)).unwrap();
                    let score = p.score(&next).unwrap();
                    legal &= score.lost == 0;
                    let improvement = p.score(&z).unwrap().remaining - score.remaining;
                    sum += improvement;
                    worst = worst.min(improvement);
                }
                let rank = (sum, worst, Reverse(d), Reverse(id));
                if legal && sum > 0 && best.is_none_or(|old| rank > old) {
                    best = Some(rank);
                }
            }
        }
        let expected = match best {
            None => Decision::Stop(Stop::Stalled),
            Some((_, _, Reverse(d), Reverse(id))) => {
                Decision::Take(Action::Cut(id, d), Purpose::Work)
            }
        };
        assert_eq!(t.choose().unwrap(), expected);
    }
}
