use cam_coprocessor::fixtures::Goal;
use cam_coprocessor::search::{Catalogue, Continuation, Outcome, Plan};
use cam_coprocessor::{Action, Band, Body, Mode, Problem, Reading, SegmentId, Site, Tool};
use std::collections::{BTreeMap, BTreeSet};

type Key = [i64; 5];
type Future = [Outcome; 256];
type Worlds = Vec<(Body, Vec<u8>)>;

fn tool(p: &Problem, mask: u8, slots: u16) -> Tool<'_> {
    Tool::new(p, 1, &p.blank(), mask, slots, Mode::Dual).unwrap()
}

fn prior(mask: u8, z: &[u8]) -> Worlds {
    Body::ALL
        .into_iter()
        .filter(|h| mask & h.bit() != 0)
        .map(|h| (h, z.to_vec()))
        .collect()
}

fn support(s: &Worlds) -> u8 {
    s.iter().fold(0, |m, (h, _)| m | h.bit())
}

fn add(to: &mut Outcome, rhs: Outcome) {
    to.declarations += rhs.declarations;
    to.passes += rhs.passes;
    to.remaining += rhs.remaining;
    to.interactions += rhs.interactions;
    to.optional += rhs.optional;
    to.probes += rhs.probes;
}

// Model each possible physical execution separately. Use the environment to
// apply raw commands, the bands to reject excess, and the actual observations
// to recurse. No catalogue filtering, caps or merging equivalent actions.
fn raw(
    p: &Problem,
    s: &Worlds,
    slots: u16,
    future: &Future,
    scale: u32,
    seen: &mut BTreeSet<u8>,
) -> (Plan, Key, u32) {
    let mask = support(s);
    seen.insert(mask);
    let mut score = Outcome::default();
    for (_, z) in s {
        let v = p.score(z).unwrap();
        score.remaining += v.remaining;
        score.optional += v.optional;
        score.passes += u32::from(v.remaining == 0);
    }
    if score.remaining == 0 {
        score.declarations = score.passes;
    }
    let mut best = Plan {
        first: None,
        branches: vec![],
        score,
        legal_seconds: 0,
    };
    let mut key = future[usize::from(mask)].key();
    for (v, x) in key.iter_mut().zip(score.key()) {
        *v += i64::from(scale) * x;
    }
    let mut admitted = 0;
    if slots == 0 || score.remaining == 0 {
        return (best, key, admitted);
    }
    let probes = (0..p.bands().len()).map(|i| Action::Probe(Site(i)));
    let cuts = (1..=16).flat_map(|d| p.segments().map(move |(id, _)| Action::Cut(id, d)));
    'action: for action in probes.chain(cuts) {
        let mut groups = BTreeMap::<u8, Worlds>::new();
        for (h, old) in s {
            let mut z = old.clone();
            let y = p.apply(&mut z, *h, action).unwrap();
            if z.iter().zip(p.bands()).any(|(&d, b)| d > b.hi) {
                continue 'action;
            }
            groups.entry(y).or_default().push((*h, z));
        }
        admitted += 1;
        let mut now = Plan {
            first: Some(action),
            branches: vec![],
            score: Outcome {
                interactions: s.len() as u32,
                probes: if matches!(action, Action::Probe(_)) {
                    s.len() as u32
                } else {
                    0
                },
                ..Default::default()
            },
            legal_seconds: 0,
        };
        let mut price = [0, 0, 0, -(s.len() as i64) * i64::from(scale), 0];
        for (reading, group) in groups {
            let (child, subkey, legal) = raw(p, &group, slots - 1, future, scale, seen);
            now.legal_seconds += legal;
            now.branches.push(Continuation {
                reading,
                mask: support(&group),
                second: child.first,
            });
            add(&mut now.score, child.score);
            for (v, b) in price.iter_mut().zip(subkey) {
                *v += b;
            }
        }
        if price > key {
            (best, key) = (now, price);
        }
    }
    (best, key, admitted)
}

#[test]
fn raw_recursion_agrees_on_full_trees_and_reachable_masks() {
    let zero = [Outcome::default(); 256];
    let varied = std::array::from_fn(|m| Outcome {
        declarations: (m as u32 * 23) % 17,
        passes: (m as u32 * 13) % 19,
        remaining: (m as u32 * 37) % 151,
        interactions: (m as u32 * 7) % 11,
        optional: (m as u32 * 113) % 257,
        probes: 18,
    });
    for (k, mask) in [255, 17, 146, 204, 129, 71, 182, 128, 9, 254]
        .into_iter()
        .enumerate()
    {
        let (w, h) = if k % 2 == 0 { (5, 6) } else { (6, 5) };
        let mut z = vec![0; 30];
        let mut bands = vec![Band::default(); 30];
        for (i, b) in bands.iter_mut().enumerate() {
            let n = (i * 13 + 19 * k + i * k) % 31;
            b.hi = (2 + n % 6) as u8;
            z[i] = (n % 3) as u8;
            if [12, 14, 17, 19].contains(&i) {
                b.lo = b.hi;
            }
        }
        let p = Problem::new(w, h, bands).unwrap();
        let s = prior(mask, &z);
        for slots in [1, 2] {
            let t = Tool::new(&p, 2, &z, mask, slots, Mode::Dual).unwrap();
            let cat = Catalogue::new(&t).unwrap();
            let f = cat.frontier();
            for (table, scale) in [(&zero, 1), (&varied, 1), (&varied, 13)] {
                let mut seen = BTreeSet::new();
                let (plan, key, _) = raw(&p, &s, slots, table, scale, &mut seen);
                if table == &zero {
                    assert_eq!(cat.best(), plan);
                }
                assert_eq!(f.masks(), seen.into_iter().collect::<Vec<_>>());
                assert_eq!(
                    f.select(table, scale),
                    (plan, key),
                    "case {k}, slots {slots}"
                );
            }
        }
    }
}

fn capped(center: u8) -> Problem {
    let mut b = vec![Band { lo: 0, hi: 1 }; 25];
    b[12] = Band {
        lo: center,
        hi: center,
    };
    Problem::new(5, 5, b).unwrap()
}

#[test]
fn late_probe_can_buy_a_future_even_with_no_current_pass() {
    // At depth one a ring mark distinguishes the two radii. The cap
    // prevents another productive dwell on the still unfinished center.
    let f = Catalogue::new(&tool(&capped(2), 17, 2)).unwrap().frontier();
    assert_eq!(f.masks(), [1, 16, 17]);
    let mut table = [Outcome::default(); 256];
    let max = u32::MAX;
    let m = i64::from(max);
    for i in [0, 1, 16] {
        table[i] = Outcome {
            declarations: max,
            passes: max,
            remaining: max,
            interactions: max,
            optional: max,
            probes: max,
        };
    }
    let (a, key) = f.select(&table, max);
    assert_eq!(a.first, Some(Action::Cut(SegmentId(0), 1)));
    assert_eq!(
        a.branches,
        [Continuation {
            reading: 1,
            mask: 17,
            second: Some(Action::Probe(Site(2)))
        }]
    );
    assert_eq!(a.score.key(), [0, 0, -2, -4, -16]);
    assert_eq!((a.legal_seconds, a.score.probes), (26, 2));
    assert_eq!(key, [2 * m, 2 * m, -4 * m, -6 * m, -18 * m]);

    // Give the unsplit future the exact cost of a probe. The combined
    // values tie, so free stop wins despite a different final partition.
    table[1] = Outcome::default();
    table[16] = Outcome::default();
    table[17].interactions = 2;
    let (a, key) = f.select(&table, 1);
    assert_eq!(a.branches[0].second, None);
    assert_eq!(a.score.key(), [0, 0, -2, -2, -16]);
    assert_eq!(key, [0, 0, -2, -4, -16]);
}

#[test]
fn replacing_stop_in_one_partition_must_restore_the_code_order() {
    // At 15 both weak bodies reach 10. Only repeating at 16 can finish
    // the center. A probe pays for the same total via a different future.
    let mut bands = vec![Band { lo: 0, hi: 14 }; 25];
    bands[12].lo = 14;
    let p = Problem::new(5, 5, bands).unwrap();
    let t = tool(&p, 68, 2);
    let cat = Catalogue::new(&t).unwrap();
    let f = cat.frontier();
    let mut v = [Outcome::default(); 256];
    let (a, key) = f.select(&v, 1);
    assert_eq!(a, cat.best());
    assert_eq!(a.branches[0].second, Some(Action::Cut(SegmentId(0), 16)));
    assert_eq!(key, [2, 2, 0, -4, -224]);

    v[68].remaining = 8;
    v[68].interactions = 2;
    for m in [4, 64] {
        v[m] = Outcome {
            declarations: 1,
            passes: 1,
            interactions: 1,
            optional: 32,
            ..Default::default()
        };
    }
    let (expected, price, _) = raw(&p, &prior(68, &p.blank()), 2, &v, 1, &mut BTreeSet::new());
    assert_eq!(price, [2, 2, -8, -6, -224]);
    assert_eq!(expected.first, Some(Action::Cut(SegmentId(0), 15)));
    assert_eq!(expected.branches[0].second, Some(Action::Probe(Site(2))));
    assert_eq!(f.select(&v, 1), (expected, price));
}

#[test]
fn mixed_completion_waits_for_the_ring_even_with_a_passing_survey() {
    let mut bands = vec![Band { lo: 0, hi: 1 }; 25];
    bands[2].lo = 1;
    let p = Problem::new(5, 5, bands).unwrap();
    let v = [Outcome::default(); 256];
    for (slots, expected) in [(1, [0, 1, -1, -2, -17]), (2, [1, 1, -1, -4, -17])] {
        let t = tool(&p, 17, slots);
        let cat = Catalogue::new(&t).unwrap();
        let (plan, key, _) = raw(
            &p,
            &prior(17, &p.blank()),
            slots,
            &v,
            1,
            &mut BTreeSet::new(),
        );
        assert_eq!(key, expected);
        assert_eq!(plan, cat.best());
        assert_eq!(cat.frontier().select(&v, 1), (plan, key));
    }
}

#[test]
fn certain_completion_ends_action_and_keeps_its_unsplit_future() {
    let p = capped(1);
    let mut t = tool(&p, 17, 2);
    let c = Action::Cut(SegmentId(0), 1);
    let mut table = [Outcome::default(); 256];
    table[1].declarations = 100;
    table[17].declarations = 1;
    let f = Catalogue::new(&t).unwrap().frontier();
    assert_eq!(f.masks(), [17]);
    let (a, key) = f.select(&table, 1);
    assert_eq!(a.first, Some(c));
    assert_eq!((a.branches[0].second, a.legal_seconds), (None, 0));
    assert_eq!(key, [3, 2, 0, -2, -16]);
    let req = t.commit(t.propose(c).unwrap()).unwrap();
    t.observe(Some(Reading::exact(req, 1))).unwrap();
    let f = Catalogue::new(&t).unwrap().frontier();
    let (a, key) = f.select(&table, 2);
    assert_eq!(a.first, None);
    assert_eq!(key, [5, 4, 0, 0, -32]);
}

#[test]
#[should_panic(expected = "scale")]
fn zero_scale_is_invalid() {
    Catalogue::new(&tool(&capped(1), 17, 1))
        .unwrap()
        .frontier()
        .select(&[Outcome::default(); 256], 0);
}

fn dwell(p: &Problem, site: usize, depth: u8) -> Action {
    let (id, _) = p
        .segments()
        .find(|(_, s)| s.ends() == (Site(site), Site(site)))
        .unwrap();
    Action::Cut(id, depth)
}

#[test]
fn equal_size_partitions_are_different_questions() {
    // A=901 after the depth-3 opening reads 2. B values are from
    // the independent checks in docs/reviews/10_search.md.
    let p = Goal::by_id(901).unwrap().problem();
    let mut t = tool(&p, 255, 2);
    let r = t.commit(t.propose(dwell(&p, 112, 3)).unwrap()).unwrap();
    t.observe(Some(Reading::exact(r, 2))).unwrap();
    assert_eq!(t.mask(), 102);
    let f = Catalogue::new(&t).unwrap().frontier();
    assert_eq!(f.masks(), [6, 34, 68, 96, 102]);
    for (goal, action, price) in [
        (912, Action::Probe(Site(62)), 290),
        (1102, dwell(&p, 104, 4), 466),
    ] {
        let b = Goal::by_id(goal).unwrap().problem();
        let mut table = [Outcome::default(); 256];
        for mask in f.masks() {
            table[mask as usize] = Catalogue::new(&tool(&b, mask, 2)).unwrap().best().score;
        }
        let (a, key) = f.select(&table, 1);
        assert_eq!(a.first, Some(action));
        assert_eq!(key, [4, 4, -16, -12, -price]);
        assert_eq!(a.legal_seconds, 0);
    }
}

fn discs(goal: u8, cap: u8, witness: u8) -> Problem {
    let mut b = vec![Band::default(); 65];
    for (i, band) in b.iter_mut().enumerate() {
        for (x, hi) in [(3, cap), (9, witness)] {
            if (i % 13).abs_diff(x).pow(2) + (i / 13).abs_diff(2).pow(2) <= 4 {
                band.hi = hi;
            }
        }
    }
    b[29].lo = goal;
    Problem::new(13, 5, b).unwrap()
}

#[test]
fn one_slot_reverses_with_tolerance_and_with_the_mix_of_futures() {
    let p = discs(1, 1, 6);
    let s = prior(255, &p.blank());
    let f = Catalogue::new(&tool(&p, 255, 1)).unwrap().frontier();
    let mut seen = BTreeSet::new();
    let zero = [Outcome::default(); 256];
    raw(&p, &s, 1, &zero, 1, &mut seen);
    assert_eq!(f.masks(), seen.iter().copied().collect::<Vec<_>>());
    let values = |b: Problem| {
        let mut v = zero;
        for &m in &seen {
            v[m as usize] = raw(&b, &prior(m, &b.blank()), 1, &zero, 1, &mut BTreeSet::new())
                .0
                .score;
        }
        v
    };
    let tight = values(discs(5, 5, 0));
    let loose = values(discs(1, 2, 0));
    let mut mix = tight;
    let part = dwell(&p, 29, 1);
    let witness = dwell(&p, 35, 5);
    for (x, y) in mix.iter_mut().zip(loose) {
        add(x, y);
    }
    let mut three = mix;
    for (x, y) in three.iter_mut().zip(loose) {
        add(x, y);
    }
    for (table, scale, action, expected) in [
        (&tight, 1, witness, [8, 8, -8, -16, -572]),
        (&loose, 1, part, [10, 10, -6, -16, -116]),
        (&mix, 2, witness, [16, 16, -16, -32, -888]),
        (&three, 3, part, [26, 26, -24, -48, -520]),
    ] {
        let (a, key, _) = raw(&p, &s, 1, table, scale, &mut BTreeSet::new());
        assert_eq!(a.first, Some(action));
        assert_eq!(key, expected);
        assert_eq!(f.select(table, scale), (a, key));
    }
}
