use cam_coprocessor::fixtures::{Goal, Prefix};
use cam_coprocessor::{Action, Band, Body, Error, Problem, SegmentId, Site};
use std::collections::BTreeSet;

// Radius 1 and 2 lattice discs have diamond-shaped rows. Enumerate these
// rows and the required sites independently of the production sweep.
fn reference(g: Goal) -> Vec<Band> {
    let mut grid = vec![Band::default(); 225];
    let mut patch = |x: usize, extension: usize, radius: usize, limit| {
        for y in 4 - radius..=4 + radius {
            let half = radius - y.abs_diff(4);
            for i in x - half..=x + extension + half {
                grid[25 * y + i].hi = limit;
            }
        }
    };
    patch(4, 0, 2, 7);
    patch(12, g.s.into(), 2, g.t + g.e);
    if g.b != 0 {
        patch(20, 0, if g.b == 4 { 1 } else { 2 }, g.t + g.e);
    }
    let right = 114 + usize::from(g.s);
    let at_t: &[usize] = match g.family {
        1 | 7 => &[112],
        2 => &[right],
        3 => &[87, 111, 112, 113, 137],
        4 | 6 => &[110, right],
        5 => &[62, 86, 87, 88, 110, 111, 112, 113, 114, 136, 137, 138, 162],
        8 => &[86, 138],
        9 => &[62, 112, right],
        _ => unreachable!(),
    };
    for &i in at_t {
        grid[i].lo = g.t;
    }
    match g.family {
        6 => grid[112].lo = 1,
        7 => grid[111].lo = 1,
        _ => {}
    }
    match g.b {
        0 => {}
        1 => grid[120].lo = g.t,
        2 => grid[122].lo = g.t,
        3 => grid[120].lo = 1,
        4 => {
            for i in [95, 119, 120, 121, 145] {
                grid[i].lo = g.t;
            }
        }
        _ => unreachable!(),
    }
    grid
}

#[test]
fn the_factorial_has_unique_full_grids_and_stable_one_based_ids() {
    for number in [0, 1621, u32::MAX] {
        assert!(Goal::by_id(number).is_none());
    }
    let mut grids = BTreeSet::new();
    let calibration = Prefix::all(&Goal::by_id(1).unwrap().problem());
    assert_eq!(calibration.len(), 22);
    assert_eq!(
        calibration.iter().map(|r| r.mask.count_ones()).sum::<u32>(),
        40
    );
    let mut number = 0;
    for family in 1..=9 {
        for t in [3, 5, 6, 7, 8, 10, 12, 14, 15] {
            for e in [0, 1] {
                for s in [0, 2] {
                    for b in 0..5 {
                        number += 1;
                        let g = Goal::by_id(number).unwrap();
                        assert_eq!(
                            (g.number, g.family, g.t, g.e, g.s, g.b),
                            (number, family, t, e, s, b)
                        );
                        let p = g.problem();
                        assert_eq!(p.dimensions(), (25, 9));
                        assert_eq!(p.bands(), reference(g), "{g:?}");
                        let grid: Vec<_> = p.bands().iter().map(|b| (b.lo, b.hi)).collect();
                        assert!(grids.insert(grid), "{g:?}");
                        let mut sizes = [0; 3];
                        for (i, band) in p.bands().iter().enumerate() {
                            if band.hi > 0 {
                                sizes[match i % 25 {
                                    0..=7 => 0,
                                    8..=17 => 1,
                                    _ => 2,
                                }] += 1;
                            }
                        }
                        assert_eq!(
                            sizes,
                            [13, 13 + 5 * s, [0, 13, 13, 13, 5][b as usize]],
                            "{g:?}"
                        );
                        assert_eq!(Prefix::all(&p), calibration, "{g:?}");
                    }
                }
            }
        }
        assert_eq!(number, 180 * u32::from(family));
    }
}

fn expected_stock(h: Body, first: u8) -> Vec<u8> {
    (0usize..225)
        .map(|i| {
            let distance = (i % 25).abs_diff(4) + (i / 25).abs_diff(4);
            if distance <= usize::from(h.radius()) {
                first
            } else {
                0
            }
        })
        .collect()
}

#[test]
fn each_history_partitions_the_original_bodies_and_charges_the_witness_once() {
    let p = Goal::by_id(1).unwrap().problem();
    let roots = Prefix::all(&p);
    let masks: &[&[u8]] = &[
        &[255],
        &[136, 68, 34, 17],
        &[204, 34, 17],
        &[8, 128, 4, 64, 2, 32, 1, 16],
        &[12, 192, 2, 32, 1, 16],
    ];
    let mut cost = [0u32; 5];
    let mut covered = [0u8; 5];
    for (i, root) in roots.iter().enumerate() {
        let history = usize::from(root.history);
        if i > 0 {
            let prev = &roots[i - 1];
            assert!((prev.history, prev.readings) < (root.history, root.readings));
        }
        let [first, second] = root.readings;
        let mut actions = Vec::new();
        if history > 0 {
            let d = if matches!(history, 1 | 3) { 5 } else { 7 };
            actions.push((Action::Cut(SegmentId(351), d), first));
        }
        if history > 2 {
            actions.push((Action::Probe(Site(54)), second));
        }
        assert_eq!(root.calibration(&p), actions, "{root:?}");
        let job = 100 + i as u64;
        let tool = root.observer(&p, job).unwrap();
        assert_eq!((tool.mask(), tool.remaining()), (root.mask, 2));
        let next = tool.propose(Action::Probe(Site(54))).unwrap();
        assert_eq!((next.job, next.step), (job, actions.len() as u16 + 1));
        for (index, h) in Body::ALL.into_iter().enumerate() {
            if h.bit() & root.mask == 0 {
                assert!(tool.estimate(h).is_none());
                continue;
            }
            assert_eq!(covered[history] & h.bit(), 0);
            covered[history] |= h.bit();
            let y = match history {
                0 => 0,
                1 | 3 => [5, 4, 3, 2][index % 4],
                _ => [7, 6, 4, 4][index % 4],
            };
            assert_eq!(
                root.readings,
                [y, if history > 2 && index >= 4 { y } else { 0 }]
            );
            let z = tool.estimate(h).unwrap();
            assert_eq!(z, expected_stock(h, y), "{root:?}, {h:?}");
            let score = p.score(z).unwrap();
            assert_eq!((score.remaining, score.lost), (3, 0));
            cost[history] += score.optional;
        }
    }
    for (history, expected) in masks.iter().enumerate() {
        assert!(
            roots
                .iter()
                .filter(|r| r.history as usize == history)
                .map(|r| r.mask)
                .eq(expected.iter().copied())
        );
    }
    assert_eq!(covered, [255; 5]);
    assert_eq!(cost, [0, 252, 378, 252, 378]);
}

#[test]
fn equal_progress_on_three_tips_leaves_different_patches_open() {
    let p = Goal::by_id(588).unwrap().problem();
    let root = Prefix::all(&p)
        .into_iter()
        .find(|r| r.history == 3 && r.readings == [5, 0])
        .unwrap();
    let h = Body::ALL[0];
    let tool = root.observer(&p, 1).unwrap();
    assert_eq!(tool.mask(), h.bit());
    let remaining = |x: usize| {
        let site = Site(100 + x);
        let id = p
            .segments()
            .find(|(_, s)| s.ends() == (site, site))
            .unwrap()
            .0;
        let mut z = tool.estimate(h).unwrap().to_vec();
        p.apply(&mut z, h, Action::Cut(id, 6)).unwrap();
        assert_eq!(p.score(&z).unwrap().remaining, 12);
        p.bands()
            .iter()
            .enumerate()
            .filter(|&(i, b)| z[i] < b.lo)
            .map(|(i, _)| i % 25)
            .collect::<Vec<_>>()
    };
    assert_eq!(remaining(11), [16, 22]);
    assert_eq!(remaining(21), [10, 16]);
}

#[test]
fn reconstruction_cannot_drop_the_wide_body_by_editing_the_mask() {
    let p = Goal::by_id(181).unwrap().problem();
    let mut root = Prefix::all(&p)
        .into_iter()
        .find(|r| r.history == 1 && r.readings == [5, 0])
        .unwrap();
    assert_eq!(root.mask, 17);
    root.mask = 1;
    assert!(matches!(root.observer(&p, 1), Err(Error::InvalidPrior)));
}

#[test]
fn no_unpaid_reading_or_nonexistent_history_can_seed_an_observer() {
    let p = Goal::by_id(1).unwrap().problem();
    let roots = Prefix::all(&p);
    for mut prefix in roots.iter().copied().filter(|r| r.history < 3) {
        prefix.readings[1] = 7;
        assert!(matches!(prefix.observer(&p, 2), Err(Error::InvalidPrior)));
    }
    let mut prefix = roots[0];
    prefix.history = 5;
    assert!(matches!(prefix.observer(&p, 3), Err(Error::InvalidPrior)));
    assert!(matches!(
        roots[0].observer(&Problem::new(5, 5, vec![Band::default(); 25]).unwrap(), 4),
        Err(Error::InvalidTask)
    ));
}
