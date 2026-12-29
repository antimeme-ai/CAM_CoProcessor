use std::collections::{BTreeSet, VecDeque};

use cam_coprocessor::{Action, Band, Body, Problem, SegmentId, Site};

fn uniform(w: usize, h: usize, hi: u8) -> Problem {
    Problem::new(w, h, vec![Band { lo: 0, hi }; w * h]).unwrap()
}

// Build the sweep as the union of individual discs, independently of the
// projection used by the forward model. The two radii are small enough to list.
fn reference(w: usize, a: Site, b: Site, radius: u8) -> BTreeSet<Site> {
    let offsets = [
        (0, 0),
        (1, 0),
        (-1, 0),
        (0, 1),
        (0, -1),
        (2, 0),
        (-2, 0),
        (0, 2),
        (0, -2),
        (1, 1),
        (1, -1),
        (-1, 1),
        (-1, -1),
    ];
    let mut support = BTreeSet::new();
    for x in a.0 % w..=b.0 % w {
        for y in a.0 / w..=b.0 / w {
            for &(dx, dy) in &offsets[..if radius == 1 { 5 } else { 13 }] {
                support.insert(Site(
                    x.wrapping_add_signed(dx) + w * y.wrapping_add_signed(dy),
                ));
            }
        }
    }
    support
}

#[test]
fn the_catalogue_contains_every_sweep_exactly_once_with_caps_and_tangencies() {
    let p = uniform(11, 10, 16);
    let mut wanted = BTreeSet::new();
    for y in 2..8 {
        for x in 2..9 {
            for (dx, dy) in [(0, 1), (1, 0)] {
                for n in 0..=4 {
                    if x + n * dx < 9 && y + n * dy < 8 {
                        wanted.insert((Site(y * 11 + x), Site((y + n * dy) * 11 + x + n * dx)));
                    }
                }
            }
        }
    }
    assert!(
        p.segments()
            .map(|(_, seg)| seg.ends())
            .eq(wanted.iter().copied())
    );
    for (_, seg) in p.segments() {
        let (a, b) = seg.ends();
        assert!(wanted.remove(&(a, b)));
        for r in [1, 2] {
            let footprint = seg.support(Body::new(r, 3, 0).unwrap());
            let expected = reference(11, a, b, r);
            assert_eq!(footprint.len(), expected.len());
            assert_eq!(footprint.iter().copied().collect::<BTreeSet<_>>(), expected);
        }
    }
    assert!(wanted.is_empty());
}

fn cut(p: &Problem, a: Site, b: Site, d: u8) -> Action {
    Action::Cut(p.segments().find(|(_, s)| s.ends() == (a, b)).unwrap().0, d)
}

#[test]
fn every_response_matches_integer_increment_thresholds() {
    let p = uniform(5, 5, 16);
    let action = |d| Action::Cut(SegmentId(0), d);
    for h in Body::ALL {
        let footprint = reference(5, Site(12), Site(12), h.radius());
        for m in 0..=16 {
            for d in 1..=16 {
                let mut z = vec![m; 25];
                // An increment n is attained at the first request satisfying
                // the inverse inequality, including exact threshold ties.
                let extra = (1..=16u16)
                    .filter(|n| {
                        m as u16 + h.loss() as u16 + (3 * n).div_ceil(h.gain() as u16) <= d as u16
                    })
                    .count() as u8;
                let measured = p.apply(&mut z, h, action(d)).unwrap();
                assert_eq!(measured, m + extra);
                for (i, &depth) in z.iter().enumerate() {
                    let expected = if footprint.contains(&Site(i)) {
                        m + extra
                    } else {
                        m
                    };
                    assert_eq!(depth, expected);
                }
            }
        }
    }
}

#[test]
fn a_split_motion_revisits_stock_and_the_endpoint_can_be_deeper_than_the_cut() {
    let p = uniform(6, 5, 6);
    let h = Body::new(1, 2, 0).unwrap();
    let (a, b) = (Site(14), Site(15));
    let segment = cut(&p, a, b, 6);
    let mut z = vec![0; 30];
    for i in [9, 16, 21] {
        z[i] = 4;
    }
    let mut split = z.clone();
    let mut old = z.clone();
    old[b.0] = 5;
    assert_eq!(p.apply(&mut z, h, segment).unwrap(), 4);
    assert_eq!(p.apply(&mut split, h, cut(&p, a, a, 6)).unwrap(), 4);
    assert_eq!(p.apply(&mut split, h, cut(&p, b, b, 6)).unwrap(), 5);
    assert_eq!(p.apply(&mut old, h, segment).unwrap(), 5);
    assert_eq!(old[a.0], 4);
    let before = old.clone();
    assert_eq!(p.apply(&mut old, h, Action::Probe(a)).unwrap(), 4);
    assert_eq!(old, before);
}

#[test]
fn separate_local_losses_survive_cancellation_and_the_truth_can_exceed_the_cap() {
    let mut bands = vec![Band { lo: 0, hi: 0 }; 25];
    bands[6] = Band { lo: 4, hi: 5 };
    bands[16] = Band { lo: 1, hi: 3 };
    let p = Problem::new(5, 5, bands).unwrap();
    let mut z = vec![0; 25];
    z[12] = 4;
    z[16] = 3;
    let score = p.score(&z).unwrap();
    assert_eq!(
        (
            score.remaining,
            score.lost,
            score.optional,
            score.worst,
            score.at
        ),
        (4, 4, 2, 4, Some(Site(12)))
    );
    let h = Body::new(1, 2, 1).unwrap();
    let mut bands = vec![Band { lo: 0, hi: 16 }; 25];
    bands[12].lo = 15;
    let p = Problem::new(5, 5, bands).unwrap();
    let mut z = p.blank();
    assert!(!p.reachable(&z, h).unwrap());
    assert!(p.reachable(&z, Body::new(1, 2, 0).unwrap()).unwrap());
    z[12] = 15;
    assert!(p.reachable(&z, h).unwrap());
}

fn by_search(p: &Problem, h: Body) -> bool {
    let mut queue = VecDeque::from([vec![0; 30]]);
    let mut seen = BTreeSet::new();
    while let Some(z) = queue.pop_front() {
        if !seen.insert(z.clone()) {
            continue;
        }
        if z.iter().zip(p.bands()).all(|(&v, b)| v >= b.lo) {
            return true;
        }
        for (i, _) in p.segments() {
            for d in 1..=16 {
                let mut next = z.clone();
                p.apply(&mut next, h, Action::Cut(i, d)).unwrap();
                if next != z && next.iter().zip(p.bands()).all(|(&v, b)| v <= b.hi) {
                    queue.push_back(next)
                }
            }
        }
    }
    false
}

#[test]
fn known_body_criterion_agrees_with_exhaustive_reachability_on_small_problems() {
    for h in Body::ALL {
        for hi in [1, 2, 3] {
            for a in [0, 8, 9, 14, 15, 16] {
                for b in [0, 8, 9, 14, 15, 16] {
                    let mut bands = vec![Band { lo: 0, hi }; 30];
                    bands[a].hi = 0;
                    if a != b {
                        bands[b].lo = hi;
                    }
                    bands[20].lo = 1;
                    let p = Problem::new(6, 5, bands).unwrap();
                    assert_eq!(
                        p.reachable(&[0; 30], h).unwrap(),
                        by_search(&p, h),
                        "{h:?}, {a} forbidden, {b} required, hi {hi}"
                    );
                }
            }
        }
    }
}

#[test]
fn malformed_inputs_do_not_mutate_stock() {
    assert!(Problem::new(5, 6, vec![Band { lo: 0, hi: 0 }; 25]).is_err());
    assert!(Problem::new(5, 5, vec![Band { lo: 3, hi: 2 }; 25]).is_err());
    assert!(Problem::new(5, 5, vec![Band { lo: 0, hi: 17 }; 25]).is_err());
    assert!(Body::new(3, 3, 0).is_err());
    let p = uniform(5, 5, 4);
    for action in [
        Action::Cut(SegmentId(0), 0),
        Action::Cut(SegmentId(0), 17),
        Action::Cut(SegmentId(1), 5),
        Action::Probe(Site(25)),
    ] {
        let mut z = vec![0; 25];
        assert!(p.apply(&mut z, Body::ALL[0], action).is_err());
        assert_eq!(z, vec![0; 25]);
    }
}
