//! Independent tests of footprint limits for a fresh blank.
use cam_coprocessor::{Action, Band, Body, Mode, Problem, Reading, Site, Tool};

// Squared distances 0,1,2,4 are exactly the integer diamonds here.
fn dwell(w: usize, h: usize, i: usize, radius: usize) -> Vec<usize> {
    (0..w * h)
        .filter(|j| (j % w).abs_diff(i % w) + (j / w).abs_diff(i / w) <= radius)
        .collect()
}

fn envelope(w: usize, h: usize, bands: &[Band]) -> Vec<u8> {
    let mut e = vec![0; w * h];
    for y in 2..h - 2 {
        for x in 2..w - 2 {
            for r in [1, 2] {
                let d = dwell(w, h, y * w + x, r);
                for depth in 1..=16 {
                    if d.iter().any(|&i| bands[i].hi < depth) {
                        break;
                    }
                    for &i in &d {
                        e[i] = e[i].max(depth);
                    }
                }
            }
        }
    }
    e
}

fn reduced(p: &Problem) -> Problem {
    let (w, h) = p.dimensions();
    let mut bands = p.bands().to_vec();
    let e = p.effective_depths();
    assert_eq!(e, envelope(w, h, &bands));
    for (b, &ceiling) in bands.iter_mut().zip(&e) {
        assert!(ceiling <= b.hi);
        b.hi = b.lo.max(ceiling);
    }
    let q = Problem::new(w, h, bands).unwrap();
    assert_eq!(e, q.effective_depths());
    q
}

fn caps(p: &Problem) -> Vec<u8> {
    p.segments()
        .flat_map(|(_, s)| {
            [Body::ALL[0], Body::ALL[4]].map(|h| {
                s.support(h)
                    .iter()
                    .map(|&Site(i)| p.bands()[i].hi)
                    .min()
                    .unwrap()
            })
        })
        .collect()
}

#[test]
fn levels_preserve_every_path_cap_including_impossible_goals() {
    for (w, h) in [(5, 5), (5, 13), (13, 5), (8, 7), (25, 9)] {
        for seed in 0..17 {
            let bands = (0..w * h)
                .map(|i| {
                    let hi = ((i * i + 17 * i + seed * (i + 7)) % 17) as u8;
                    Band {
                        lo: if i % 7 == 1 { hi } else { 0 },
                        hi,
                    }
                })
                .collect();
            let p = Problem::new(w, h, bands).unwrap();
            assert_eq!(caps(&p), caps(&reduced(&p)));
        }
    }
    let mut bands = vec![Band { lo: 0, hi: 2 }; 25];
    bands[0].hi = 16;
    bands[12] = Band { lo: 3, hi: 4 };
    let p = Problem::new(5, 5, bands).unwrap();
    assert_eq!((p.effective_depths()[0], p.effective_depths()[12]), (0, 2));
    assert_eq!(reduced(&p).bands()[12], Band { lo: 3, hi: 3 });
    assert!(
        Body::ALL
            .into_iter()
            .all(|h| !p.reachable(&p.blank(), h).unwrap())
    );
}

#[test]
fn narrow_and_boundary_wide_dwell_caps_are_indispensable() {
    let mut count = 0;
    for y in 2..=6 {
        for x in 2..=22 {
            let center = 25 * y + x;
            for r in 1..=2 {
                let tip = match (r, x, y) {
                    (1, _, _) => center + 1,
                    (2, 2, _) => center - 2,
                    (2, 22, _) => center + 2,
                    (2, _, 2) => center - 50,
                    (2, _, 6) => center + 50,
                    _ => continue,
                };
                let mut bands = vec![Band::default(); 225];
                for i in dwell(25, 9, center, r) {
                    bands[i].hi = 1;
                }
                bands[center].lo = 1;
                let p = Problem::new(25, 9, bands.clone()).unwrap();
                bands[tip].hi = 0;
                let q = Problem::new(25, 9, bands).unwrap();
                let a = caps(&p);
                let b = caps(&q);
                let row = p
                    .segments()
                    .find(|(_, s)| s.ends() == (Site(center), Site(center)))
                    .unwrap()
                    .0;
                assert_eq!((a[2 * row.0 + r - 1], b[2 * row.0 + r - 1]), (1, 0));
                assert_eq!(a.iter().zip(b).filter(|(u, v)| **u != *v).count(), 1);
                assert_eq!(
                    (p.effective_depths()[tip], q.effective_depths()[tip]),
                    (1, 0)
                );
                let f = |job: &Problem| {
                    Tool::new(
                        job,
                        1,
                        &job.blank(),
                        Body::ALL[(r - 1) * 4].bit(),
                        1,
                        Mode::Known,
                    )
                    .unwrap()
                    .admitted(Action::Cut(row, 1))
                };
                assert!(f(&p) && !f(&q));
                count += 1;
            }
        }
    }
    assert_eq!(count, 153);
}

fn mark(p: &Problem, i: usize, d: u8) -> Action {
    Action::Cut(
        p.segments()
            .find(|(_, s)| s.ends() == (Site(i), Site(i)))
            .unwrap()
            .0,
        d,
    )
}

#[test]
fn earlier_marks_change_readings_but_the_same_requests_remain_legal() {
    let mut bands = vec![Band { lo: 0, hi: 6 }; 81];
    bands[40].hi = 16;
    bands[42].hi = 10;
    bands[20].lo = 6;
    let p = Problem::new(9, 9, bands).unwrap();
    let q = reduced(&p);
    assert_ne!(p.bands(), q.bands());
    for h in Body::ALL {
        let mut z = p.blank();
        let mut a = Tool::new(&p, 11, &z, 255, 4, Mode::Dual).unwrap();
        let mut b = Tool::new(&q, 11, &z, 255, 4, Mode::Dual).unwrap();
        for action in [
            mark(&p, 40, 6),
            mark(&p, 42, 2),
            Action::Probe(Site(31)),
            mark(&p, 40, 5),
        ] {
            for (id, _) in p.segments() {
                for depth in 1..=16 {
                    let test = Action::Cut(id, depth);
                    assert_eq!(a.admitted(test), b.admitted(test));
                }
            }
            let request = a.propose(action).unwrap();
            assert_eq!(request, b.propose(action).unwrap());
            a.commit(request).unwrap();
            b.commit(request).unwrap();
            let reply = Reading::exact(request, p.apply(&mut z, h, action).unwrap());
            a.observe(Some(reply)).unwrap();
            b.observe(Some(reply)).unwrap();
            assert_eq!(a.mask(), b.mask());
            assert_ne!(a.mask() & h.bit(), 0);
            for k in Body::ALL {
                assert_eq!(a.estimate(k), b.estimate(k));
            }
            assert_eq!(p.score(&z), q.score(&z));
        }
    }
}

#[test]
fn use_actual_limits_to_measure_damage_after_a_body_change() {
    let mut losses = Vec::new();
    for permission in [0, 1] {
        let mut bands = vec![Band::default(); 49];
        for i in dwell(7, 7, 24, 1) {
            bands[i].hi = 1;
        }
        bands[24].lo = 1;
        bands[26].hi = permission;
        let p = Problem::new(7, 7, bands).unwrap();
        let action = mark(&p, 24, 1);
        assert!(
            Tool::new(&p, 1, &p.blank(), 1, 1, Mode::Known)
                .unwrap()
                .admitted(action)
        );
        let mut z = p.blank();
        assert_eq!(p.apply(&mut z, Body::ALL[4], action), Ok(1));
        assert_eq!(reduced(&p).score(&z).unwrap().lost, 8);
        losses.push(p.score(&z).unwrap().lost);
    }
    assert_eq!(losses, [8, 7]);
}
