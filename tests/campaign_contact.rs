//! Oracle for Study 47. Look back from the cell at every possible covering center.

use cam_coprocessor::campaign::{Contact, Engine, Port, Price, Surface};
use cam_coprocessor::{Action, Error, SegmentId, Site};

fn limits(i: usize) -> (u8, u8) {
    match (i % 25, i / 25) {
        (12, 4) => (2, 2),
        (11, 4) | (12, 3) => (2, 3),
        (13, 4) | (12, 5) | (12, 2) | (13, 2) => (0, 2),
        (11, 2) | (12, 1) => (0, 3),
        _ => (0, 0),
    }
}

fn depth(class: u8, level: u8) -> u8 {
    if level == 1 {
        [0, 1, 1, 2, 2][class as usize]
    } else {
        [1, 1, 2, 2, 3][class as usize] + level - 2
    }
}

fn mark(old: &Surface, profile: u8, (a, b): (Site, Site), q: u8) -> Surface {
    let center = |x, y| (a.0 % 25..=b.0 % 25).contains(&x) && (a.0 / 25..=b.0 / 25).contains(&y);
    std::array::from_fn(|i| {
        let (x, y) = (i % 25, i / 25);
        let mut d = old[i];
        if center(x, y) || (x > 0 && center(x - 1, y)) || (y > 0 && center(x, y - 1)) {
            d = d.max(q);
        }
        if center(x + 1, y) {
            d = d.max(depth(profile / 5, q));
        }
        if center(x, y + 1) {
            d = d.max(depth(profile % 5, q));
        }
        d
    })
}

#[test]
fn the_only_positive_marks_are_four_dwells_for_every_profile() {
    let tool = Contact::new();
    let problem = tool.problem();
    assert_eq!(problem.dimensions(), (25, 9));
    assert_eq!(problem.segments().len(), 685);
    for (i, b) in problem.bands().iter().enumerate() {
        assert_eq!(limits(i), (b.lo, b.hi));
    }
    for profile in 0..25 {
        let mut allowed = Vec::new();
        for (id, segment) in problem.segments() {
            let (a, b) = segment.ends();
            for level in 1..16 {
                let mut z = [0; 225];
                let expected = mark(&z, profile, (a, b), level);
                let got = tool.apply(&mut z, profile, Action::Cut(id, level));
                if expected.iter().enumerate().any(|(i, &d)| d > limits(i).1) {
                    assert_eq!(got.unwrap_err(), Error::NotAdmitted);
                    assert_eq!(z, [0; 225]);
                } else {
                    let reading = got.unwrap();
                    assert_eq!(z, expected);
                    assert_eq!(reading.depth, z[b.0]);
                    assert_eq!(reading.cost(Price::Standard), 24); // half units
                    assert_eq!(a, b);
                    allowed.push((a.0, level));
                }
            }
        }
        assert_eq!(allowed, [(62, 1), (62, 2), (112, 1), (112, 2)]);
    }
}

fn path(tool: &Contact, start: usize, end: usize) -> SegmentId {
    tool.problem()
        .segments()
        .find(|(_, s)| s.ends() == (Site(start), Site(end)))
        .unwrap()
        .0
}

#[test]
fn overlapping_marks_never_restore_material_and_zero_level_only_charges_a_point() {
    let tool = Contact::new();
    for profile in 0..25 {
        let mut z = [0; 225];
        for (target, level) in [(112, 2), (112, 1), (62, 1), (62, 2), (112, 2)] {
            let expected = mark(&z, profile, (Site(target), Site(target)), level);
            let got = tool
                .apply(
                    &mut z,
                    profile,
                    Action::Cut(path(&tool, target, target), level),
                )
                .unwrap();
            assert_eq!(got.depth, expected[target]);
            assert_eq!(z, expected);
            let point = tool
                .apply(&mut z, profile, Action::Cut(path(&tool, 62, 112), 0))
                .unwrap();
            assert_eq!(
                (
                    point.depth,
                    point.cost(Price::Standard),
                    point.cost(Price::Dear)
                ),
                (2, 13, 14)
            );
            for (i, &v) in expected.iter().enumerate() {
                let point = tool.apply(&mut z, profile, Action::Probe(Site(i))).unwrap();
                assert_eq!((point.depth, point.cost(Price::Standard)), (v, 13));
            }
            assert_eq!(z, expected);
        }
        let old = z;
        for (action, expected) in [
            (Action::Cut(path(&tool, 62, 112), 1), Error::NotAdmitted),
            (Action::Cut(SegmentId(685), 0), Error::InvalidAction),
            (Action::Probe(Site(225)), Error::InvalidAction),
            (Action::Cut(path(&tool, 112, 112), 16), Error::InvalidAction),
        ] {
            assert_eq!(tool.apply(&mut z, profile, action).unwrap_err(), expected);
            assert_eq!(z, old);
        }
    }
    let mut surface = [0; 225];
    let c = Action::Cut(path(&tool, 112, 112), 1);
    assert_eq!(
        tool.apply(&mut surface, 25, c).unwrap_err(),
        Error::InvalidBody
    );
    surface[220] = 1;
    assert_eq!(
        tool.apply(&mut surface, 0, c).unwrap_err(),
        Error::InvalidStock
    );
}

fn local_route(profile: u8, inspect: bool) -> Vec<Port> {
    let mut path = vec![Port::C, Port::West];
    if depth(profile / 5, 2) > 1 {
        if inspect {
            path.push(Port::North);
        }
        if !inspect || depth(profile % 5, 2) < 2 {
            path.push(Port::T);
        }
    }
    path
}

fn replay(profile: u8, path: &[Port]) -> (Surface, Vec<u8>) {
    let mut surface = [0; 225];
    let replies = path
        .iter()
        .map(|&op| {
            let i = match op {
                Port::C => 112,
                Port::T => 62,
                Port::West => 111,
                Port::North => 87,
            };
            if matches!(op, Port::C | Port::T) {
                surface = mark(&surface, profile, (Site(i), Site(i)), 2);
            }
            surface[i]
        })
        .collect();
    (surface, replies)
}

#[test]
fn truth_and_inference_follow_all_forty_routes_including_each_prefix() {
    let engine = Engine::new();
    let mut total = 0;
    for profile in 0..25 {
        for inspect in [false, true] {
            if inspect && profile < 10 {
                continue;
            }
            total += 1;
            let mut world = engine.blank(profile).unwrap();
            let mut observer = engine.observer();
            let ops = local_route(profile, inspect);
            for j in 0..=ops.len() {
                let (actual, replies) = replay(profile, &ops[..j]);
                assert_eq!(*world.surface(), actual);
                let holes = |s: &Surface| {
                    s.iter()
                        .enumerate()
                        .map(|(i, &v)| limits(i).0.saturating_sub(v) as u16)
                        .sum::<u16>()
                };
                let survey = world.survey();
                assert_eq!(survey.remaining, holes(&actual));
                assert_eq!(
                    survey.removed,
                    actual.iter().map(|&v| v as u16).sum::<u16>()
                );
                assert_eq!(survey.lost, 0);
                let mut possible = 0;
                let mut sure = true;
                for alt in 0..25 {
                    let (z, r) = replay(alt, &ops[..j]);
                    if r == replies {
                        assert_eq!(observer.surface(alt), Some(&z));
                        possible |= 1 << alt;
                        sure &= holes(&z) == 0;
                    } else {
                        assert_eq!(observer.surface(alt), None);
                    }
                }
                assert_eq!(observer.survivors(), possible);
                assert_eq!(observer.certified(), sure);
                for port in [Port::C, Port::West, Port::North, Port::T] {
                    let allowed = match j {
                        0 => port == Port::C,
                        1 => port == Port::West,
                        2 if profile >= 10 => matches!(port, Port::North | Port::T),
                        3 if ops.len() == 4 => port == Port::T,
                        _ => false,
                    };
                    assert_eq!(observer.allowed(port), allowed);
                    if !allowed {
                        assert_eq!(world.apply(port), Err(Error::OutOfSequence));
                        assert_eq!(*world.surface(), actual);
                    }
                    for b in 0..=255 {
                        let supported = allowed
                            && match port {
                                Port::C | Port::T => b == 2,
                                Port::West | Port::North => (1..=3).contains(&b),
                            };
                        assert_eq!(observer.receive(port, b).is_ok(), supported);
                    }
                }
                if let Some(&next) = ops.get(j) {
                    let receipt = world.apply(next).unwrap();
                    assert_eq!(receipt, *replay(profile, &ops[..=j]).1.last().unwrap());
                    observer = observer.receive(next, receipt).unwrap();
                }
            }
            assert_eq!(observer.certified(), profile >= 10);
        }
    }
    assert_eq!(total, 40);
    assert!(engine.blank(25).is_err());
}

#[test]
fn an_unmeasured_pass_cannot_skip_a_treatment_or_leak_a_label() {
    let engine = Engine::new();
    for profile in [10, 12] {
        let mut world = engine.blank(profile).unwrap();
        let mut observer = engine.observer();
        for port in [Port::C, Port::West] {
            observer = observer.receive(port, world.apply(port).unwrap()).unwrap();
        }
        assert!(!observer.certified());
        assert_eq!(world.survey().remaining == 0, profile == 12);
        let receipt = world.apply(Port::T).unwrap();
        assert_eq!(receipt, 2);
        observer = observer.receive(Port::T, receipt).unwrap();
        assert!(observer.certified());
        assert_eq!(observer.survivors().count_ones(), 10);
        assert_eq!(world.survey().removed, if profile == 10 { 17 } else { 18 });
        assert!(observer.receive(Port::North, 2).is_err());
    }
}
