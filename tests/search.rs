use cam_coprocessor::search::{Catalogue, code};
use cam_coprocessor::{Action, Band, Body, Error, Mode, Problem, Reading, SegmentId, Site, Tool};
use std::collections::BTreeMap;

fn cross(t: u8) -> Problem {
    let bands = (0..25)
        .map(|i: usize| {
            let square = (i % 5).abs_diff(2).pow(2) + (i / 5).abs_diff(2).pow(2);
            Band {
                lo: u8::from(square <= 1) * t,
                hi: u8::from(square <= 4) * t,
            }
        })
        .collect();
    Problem::new(5, 5, bands).unwrap()
}

fn run(p: &Problem, mask: u8, budget: u16) -> Tool<'_> {
    Tool::new(p, 1, &p.blank(), mask, budget, Mode::Dual).unwrap()
}

fn issue(tool: &mut Tool<'_>, a: Action, lo: u8, hi: u8) {
    let request = tool.commit(tool.propose(a).unwrap()).unwrap();
    tool.observe(Some(Reading {
        request,
        depth: Band { lo, hi },
    }))
    .unwrap()
}

fn cut(d: u8) -> Action {
    Action::Cut(SegmentId(0), d)
}

#[test]
fn deadline_reverses_the_preference_and_completed_branches_stop() {
    for (t, expected) in [6, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 6, 4, 4, 2]
        .into_iter()
        .enumerate()
    {
        let p = cross(t as u8 + 1);
        let tool = run(&p, 255, 2);
        let cat = Catalogue::new(&tool).unwrap();
        assert_eq!(cat.best().score.declarations, expected, "T={}", t + 1);
    }
    let p = cross(7);
    let tool = run(&p, 255, 2);
    let cat = Catalogue::new(&tool).unwrap();
    assert_eq!(cat.openings().len(), 7);
    assert_eq!(cat.admitted, 32);
    assert_eq!(cat.best().first, Some(cut(5)));
    for (d, declared) in [4, 6, 6, 6, 8, 8, 6].into_iter().enumerate() {
        let plan = cat.expand(cat.index(cut(d as u8 + 1)).unwrap()).unwrap();
        assert_eq!(plan.score.declarations, declared);
        if d == 4 || d == 5 {
            assert_eq!(plan.score.key(), [8, 8, 0, -16, -224]);
        }
        if d == 6 {
            assert_eq!(plan.score.key(), [6, 6, -10, -14, -216]);
            assert_eq!(
                plan.branches
                    .iter()
                    .map(|b| (b.reading, b.second))
                    .collect::<Vec<_>>(),
                [(4, Some(cut(9))), (6, Some(cut(8))), (7, None)]
            );
            assert_eq!(plan.legal_seconds, 25 + 9 + 25 + 8);
        }
    }
    assert!(cat.index(cut(8)).is_none());
    assert!(cat.index(cut(0)).is_none());
    assert!(cat.index(Action::Probe(Site(0))).is_none());
    let last = run(&p, 255, 1);
    let one = Catalogue::new(&last).unwrap().best();
    assert_eq!(one.first, Some(cut(7)));
    assert_eq!(one.score.declarations, 2);
    assert_eq!(one.legal_seconds, 0);
}

#[test]
fn only_exact_idle_observers_with_the_scored_horizon_can_enter() {
    let p = cross(7);
    for budget in [0, 3] {
        assert!(Catalogue::new(&run(&p, 255, budget)).is_err())
    }
    let mut t = run(&p, 255, 3);
    t.commit(t.propose(cut(6)).unwrap()).unwrap();
    assert!(Catalogue::new(&t).is_err());
    t.observe(None).unwrap_err();
    assert!(Catalogue::new(&t).is_err());
    let mut t = run(&p, 255, 4);
    issue(&mut t, cut(5), 5, 6);
    issue(&mut t, Action::Probe(Site(2)), 0, 0);
    assert_eq!(t.mask(), 1);
    assert!(Catalogue::new(&t).is_err());
    let mut t = run(&p, 255, 4);
    issue(&mut t, cut(5), 5, 5);
    issue(&mut t, Action::Probe(Site(2)), 0, 0);
    assert!(Catalogue::new(&t).is_ok());
    let err = Catalogue::new(&Tool::new(&p, 4, &p.blank(), 1, 2, Mode::Withheld).unwrap()).err();
    assert_eq!(err, Some(Error::OutOfSequence));
    let mut t = run(&p, 1, 2);
    issue(&mut t, cut(7), 7, 7);
    let cat = Catalogue::new(&t).unwrap();
    assert!(cat.openings().is_empty());
    assert_eq!(cat.best().score.key(), [1, 1, 0, 0, 0]);
    assert!(cat.expand(0).is_err());
}

fn islands(t: u8, kind: u8) -> Problem {
    let mut bands = vec![Band::default(); 225];
    for x in [4, 12, 20] {
        if kind == 0 && x == 20 {
            continue;
        }
        for (i, b) in bands.iter_mut().enumerate() {
            let ds = (i % 25).abs_diff(x).pow(2) + (i / 25).abs_diff(4).pow(2);
            if ds <= 4 {
                b.hi = if kind == 0 && x == 4 { 7 } else { t };
            }
            if kind != 0 && x == 4 && ds <= 1 {
                b.lo = t;
            }
        }
    }
    match kind {
        0 => bands[114].lo = t,
        1 => {
            bands[110].lo = t;
            bands[114].lo = t;
            bands[112].lo = 1;
        }
        _ => {
            bands[112].lo = t;
            bands[120].lo = t;
            bands[111].lo = 1;
        }
    }
    Problem::new(25, 9, bands).unwrap()
}
fn dwell(p: &Problem, site: usize, d: u8) -> Action {
    let id = p
        .segments()
        .find(|(_, s)| s.ends() == (Site(site), Site(site)))
        .unwrap()
        .0;
    Action::Cut(id, d)
}

#[test]
fn retain_mixed_completions_and_use_the_correct_last_probe() {
    let p = islands(3, 0);
    let mut t = run(&p, 255, 3);
    issue(&mut t, dwell(&p, 104, 5), 5, 5);
    let c = Catalogue::new(&t).unwrap();
    let first = dwell(&p, 112, 3);
    assert_eq!(code(&p, first), 2003);
    let i = c.index(first).unwrap();
    let offer = &c.openings()[i];
    assert_eq!(
        c.x,
        [
            0.25,
            0.5,
            0.,
            0.,
            0.5,
            1. / 32.,
            3. / 512.,
            3. / 16.,
            0.,
            0.,
            1.,
            26. / 225.
        ]
    );
    assert_eq!(offer.u, [0., 3. / 16., 0., 0.5, 0., 0.5, 0., 0., 1.]);
    assert_eq!(offer.rank, [3, 0, 0, 2]);
    assert_eq!(offer.branches.len(), 1);
    let b = &offer.branches[0];
    assert_eq!((b.reading, b.mask), (3, 17));
    let mut sx = c.x;
    for i in [4, 5, 6, 7, 10] {
        sx[i] *= 0.5;
    }
    assert_eq!(b.x, sx);
    let plan = c.expand(i).unwrap();
    assert_eq!(plan.score.key(), [1, 1, -3, -4, -141]);
    assert_eq!(plan.score.probes, 2);
    assert_eq!(plan.branches[0].second, Some(Action::Probe(Site(54))));
    assert_eq!(plan.legal_seconds, 235);
    let best = c.best();
    assert_eq!(best.first, Some(Action::Probe(Site(54))));
    assert_eq!(best.score.key(), [2, 2, 0, -4, -138]);
    issue(&mut t, first, 3, 3);
    let last = Catalogue::new(&t).unwrap();
    assert_eq!(last.index(Action::Probe(Site(54))), Some(0));
    assert_eq!(last.index(Action::Probe(Site(62))), Some(0));
    assert_eq!(last.best().first, Some(Action::Probe(Site(54))));
}

#[test]
fn an_unchanged_cut_may_be_a_probe_alias() {
    let p = islands(3, 0);
    let mut t = run(&p, 255, 3);
    issue(&mut t, dwell(&p, 104, 5), 2, 2);
    let c = Catalogue::new(&t).unwrap();
    assert_eq!(c.index(dwell(&p, 54, 1)), Some(0));
    assert_eq!(c.openings()[0].action, Action::Probe(Site(54)));
    let mut t = run(&p, 255, 4);
    issue(&mut t, dwell(&p, 104, 5), 2, 2);
    issue(&mut t, Action::Probe(Site(54)), 0, 0);
    let c = Catalogue::new(&t).unwrap();
    let i = c.index(dwell(&p, 112, 4)).unwrap();
    assert!(c.expand(i).unwrap().legal_seconds >= 1595);
}

#[test]
fn same_gain_and_entropy_require_opposite_choices() {
    for kind in [1, 2] {
        let p = islands(6, kind);
        let mut t = run(&p, 255, 3);
        issue(&mut t, dwell(&p, 104, 6), 6, 6);
        let c = Catalogue::new(&t).unwrap();
        let probe = c.index(Action::Probe(Site(54))).unwrap();
        let work = c.index(dwell(&p, 112, 6)).unwrap();
        assert_eq!(c.openings()[work].rank[0], 14);
        assert_eq!(
            (
                c.expand(probe).unwrap().score.declarations,
                c.expand(work).unwrap().score.declarations
            ),
            if kind == 1 { (2, 1) } else { (0, 2) }
        );
        assert_eq!(
            c.best().first,
            Some(c.openings()[if kind == 1 { probe } else { work }].action)
        );
    }
}

// Deliberately keep every command, including duplicate or useless requests.
// Search with explicit cells and no segment support, limit, merge or score routines.
type State = Vec<(Body, Vec<u8>)>;

fn raw_stop(p: &Problem, s: &State) -> [i64; 5] {
    let (mut passes, mut w, mut extra) = (0, 0, 0);
    for (_, z) in s {
        let mut left = 0;
        for (i, &v) in z.iter().enumerate() {
            let l = i64::from(p.bands()[i].lo);
            let d = i64::from(v);
            left += (l - d).max(0);
            extra += (d - l).max(0);
        }
        passes += i64::from(left == 0);
        w += left;
    }
    [if w == 0 { passes } else { 0 }, passes, -w, 0, -extra]
}

fn raw(p: &Problem, s: &State, depth: u8) -> ([i64; 5], Option<Action>) {
    let mut best = (raw_stop(p, s), None);
    if depth == 0 || best.0[2] == 0 {
        return best;
    }
    let w = p.dimensions().0;
    let probes = (0..p.bands().len()).map(|i| Action::Probe(Site(i)));
    let cuts = (1..=16).flat_map(|d| p.segments().map(move |(id, _)| Action::Cut(id, d)));
    'action: for a in probes.chain(cuts) {
        let mut children = BTreeMap::<u8, State>::new();
        for (h, orig) in s {
            let mut z = orig.clone();
            let site = match a {
                Action::Probe(t) => t,
                Action::Cut(id, d) => {
                    let (l, r) = p.segment(id).unwrap().ends();
                    let cells: Vec<_> = (0..z.len())
                        .filter(|&j| {
                            (l.0 / w..=r.0 / w).any(|y| {
                                (l.0 % w..=r.0 % w).any(|x| {
                                    x.abs_diff(j % w).pow(2) + y.abs_diff(j / w).pow(2)
                                        <= usize::from(h.radius()).pow(2)
                                })
                            })
                        })
                        .collect();
                    let bottom = cells.iter().map(|&i| i16::from(orig[i])).min().unwrap();
                    let nominal = i16::from(d) - i16::from(h.loss());
                    let floor = bottom + (nominal - bottom).max(0) * i16::from(h.gain()) / 3;
                    for i in cells {
                        if floor > i16::from(p.bands()[i].hi) {
                            continue 'action;
                        }
                        if floor > i16::from(orig[i]) {
                            z[i] = floor as u8;
                        }
                    }
                    r
                }
            };
            children.entry(z[site.0]).or_default().push((*h, z));
        }
        let mut value = [0, 0, 0, -(s.len() as i64), 0];
        for child in children.values() {
            let q = raw(p, child, depth - 1).0;
            for (v, b) in value.iter_mut().zip(q) {
                *v += b;
            }
        }
        if value > best.0 {
            best = (value, Some(a));
        }
    }
    best
}

#[test]
fn raw_grid_oracle_agrees_on_nonuniform_material_and_subsets() {
    for case in 0..15 {
        let mut z = vec![0u8; 30];
        let mut bands = vec![Band::default(); 30];
        for i in 0..30 {
            let phase = (i * 17 + case * 13 + i * case * 3) % 23;
            let hi = (2 + phase % 6) as u8;
            z[i] = (phase % 3) as u8;
            let needed = [12, 13, 16].contains(&i) || (case % 4 == 0 && i == 19);
            bands[i] = Band {
                lo: if needed { hi - 1 } else { 0 },
                hi,
            };
        }
        let mask = [255, 17, 68, 85, 195, 9, 92, 128][case % 8];
        let p = Problem::new(6, 5, bands).unwrap();
        let s = Body::ALL
            .into_iter()
            .filter(|h| h.bit() & mask != 0)
            .map(|h| (h, z.clone()))
            .collect();
        let tool = Tool::new(&p, 11, &z, mask, 2, Mode::Dual).unwrap();
        let c = Catalogue::new(&tool).unwrap();
        let plan = c.best();
        assert_eq!(
            (plan.score.key(), plan.first),
            raw(&p, &s, 2),
            "case {case}"
        );
    }
}

#[test]
fn the_certificate_prices_extra_scans_even_when_it_falls_back_to_dual() {
    for kind in [1, 2] {
        let p = islands(6, kind);
        let mut t = run(&p, 255, 3);
        issue(&mut t, dwell(&p, 104, 6), 6, 6);
        let c = Catalogue::new(&t).unwrap();
        let a = code(&p, dwell(&p, 112, 6));
        let b = code(&p, Action::Probe(Site(54)));
        assert_eq!(
            c.challengers(),
            if kind == 1 {
                [a, b, 3, 3]
            } else {
                [a, a, 3, 6]
            }
        );
    }
}

#[test]
fn the_same_changes_with_different_readings_need_distinct_lookahead() {
    let mut z = vec![6; 35];
    let mut bands = vec![Band { lo: 0, hi: 6 }; 35];
    for (i, d) in [(15, 2), (16, 6)] {
        z[i] = 0;
        bands[i] = Band { lo: d, hi: d };
    }
    let p = Problem::new(7, 5, bands).unwrap();
    let mut t = Tool::new(&p, 21, &z, 17, 3, Mode::Dual).unwrap();
    issue(&mut t, Action::Cut(SegmentId(5), 6), 6, 6);
    let c = Catalogue::new(&t).unwrap();
    let [a, b, alias] = [0, 1, 2].map(|s| c.index(Action::Cut(SegmentId(s), 2)).unwrap());
    assert_eq!(b, alias);
    assert_ne!(a, b);
    let first = c.expand(a).unwrap();
    let second = c.expand(b).unwrap();
    assert_eq!(first.score.key(), [2, 2, 0, -3, -396]);
    assert_eq!(second.score.key(), [1, 1, -4, -4, -396]);
    assert_eq!((first.legal_seconds, second.legal_seconds), (59, 51));
}
