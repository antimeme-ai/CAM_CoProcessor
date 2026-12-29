//! Boundary arithmetic and physical replay for the two-piece study.
use cam_coprocessor::fixtures::{Goal, Prefix};
use cam_coprocessor::life::{Contract, Trial, execute, observer, witness};
use cam_coprocessor::search::{Catalogue, Outcome, Plan, code};
use cam_coprocessor::{Action, Body, Error, Problem, Site};

fn problem(number: u32) -> Problem {
    Goal::by_id(number).unwrap().problem()
}

fn cut(p: &Problem, x: usize, y: usize, end_x: usize, d: u8) -> Action {
    let ends = (Site(25 * y + x), Site(25 * y + end_x));
    let (id, _) = p.segments().find(|(_, s)| s.ends() == ends).unwrap();
    Action::Cut(id, d)
}

fn plan(p: &Problem, h: u8, mask: u8) -> Plan {
    let prefix = Prefix::all(p)
        .into_iter()
        .find(|f| f.history == h && (mask & f.mask) == mask)
        .unwrap();
    let t = observer(p, prefix, mask, 2).unwrap();
    Catalogue::new(&t).unwrap().best()
}

// Old and new numbers here follow the displayed numbering 1..8.
fn stationary(number: u32, history: u8, old: usize, new: usize) -> Trial {
    let p = problem(number);
    let paid = witness(&problem(1), 1, Body::ALL[old - 1], 5).unwrap();
    execute(
        &p,
        2,
        history,
        Contract::Fixed.prior(paid.mask),
        Body::ALL[new - 1],
        |m| plan(&p, history, m),
    )
    .unwrap()
}

#[test]
fn the_two_witnesses_are_paid_and_keep_different_evidence() {
    let p = problem(1);
    for (depth, expected, totals) in [(3, [3, 2, 2, 1], 144), (5, [5, 4, 3, 2], 252)] {
        let mut optional = 0;
        for (i, b) in Body::ALL.into_iter().enumerate() {
            let r = witness(&p, 1, b, depth).unwrap();
            let y = expected[i % 4];
            let bit = 1u8 << i;
            let response = if depth == 3 && y == 2 {
                102
            } else {
                (bit & 15 | bit >> 4) * 17
            };
            assert_eq!(r.codes, [code(&p, cut(&p, 4, 4, 4, depth)), 55, 0]);
            assert_eq!(r.readings, [y, if i < 4 { 0 } else { y }, 0]);
            assert_eq!(
                r.masks,
                [response, response & if i < 4 { 15 } else { 240 }, 0]
            );
            assert_eq!(
                (r.steps, r.probes, r.calibration, r.mask),
                (2, 1, 0, r.masks[1])
            );
            assert_eq!((r.first_loss, r.conflict, r.declared), (0, 0, false));
            assert_eq!(
                r.outcome(),
                Outcome {
                    remaining: 3,
                    interactions: 2,
                    probes: 1,
                    optional: u32::from(y) * if i < 4 { 5 } else { 13 },
                    ..Outcome::default()
                }
            );
            optional += r.score.optional;
        }
        assert_eq!(optional, totals);
    }
    assert!(witness(&p, 1, Body::ALL[0], 4).is_err());
}

#[test]
fn support_unions_preserve_joint_responses() {
    assert_eq!(Contract::ALL.map(|c| c as u8), [0, 1, 2, 3]);
    assert_eq!(Contract::ALL.map(|c| c.prior(6)), [6, 15, 102, 255]);
    for mask in 1..=255 {
        for c in Contract::ALL {
            let mut expected = 0u8;
            for old in 0..8 {
                if mask & (1 << old) == 0 {
                    continue;
                }
                for new in 0..8 {
                    if match c {
                        Contract::Fixed => new == old,
                        Contract::Radius => new / 4 == old / 4,
                        Contract::Response => new % 4 == old % 4,
                        Contract::Any => true,
                    } {
                        expected |= 1 << new;
                    }
                }
            }
            assert_eq!(c.prior(mask), expected);
        }
    }
}

#[test]
fn replay_every_member_of_the_288_starts_with_free_stop() {
    let p = problem(901);
    let mut counts = [[0u32; 4]; 3];
    for start in Prefix::all(&p).into_iter().filter(|s| s.history <= 2) {
        let row = &mut counts[start.history as usize];
        for mask in 1..=255 {
            if mask & start.mask != mask {
                continue;
            }
            let t = observer(&p, start, mask, 2).unwrap();
            assert_eq!((t.mask(), t.remaining()), (mask, 2));
            row[0] += 1;
            let stop = Plan {
                first: None,
                branches: vec![],
                score: Outcome::default(),
                legal_seconds: 0,
            };
            for b in Body::ALL.into_iter().filter(|b| mask & b.bit() != 0) {
                let r = execute(&p, 2, start.history, mask, b, |m| {
                    assert_eq!(m, mask);
                    stop.clone()
                })
                .unwrap();
                assert_eq!(r.score, p.score(t.estimate(b).unwrap()).unwrap());
                assert_eq!(r.mask, mask);
                assert_eq!(
                    (r.steps, r.probes, r.outcome().interactions),
                    (r.calibration, 0, 0)
                );
                assert_eq!(r.calibration, u8::from(start.history > 0));
                row[1] += 1;
                row[2] += u32::from(r.steps);
                row[3] += r.outcome().optional;
            }
        }
    }
    assert_eq!(
        counts,
        [[255, 1024, 0, 0], [12, 16, 16, 504], [21, 40, 40, 1620]]
    );
}

#[test]
fn invalid_inputs_cannot_create_a_live_plan() {
    let p = problem(901);
    let f = Prefix {
        history: 1,
        mask: 17,
        readings: [5, 0],
    };
    for (prefix, mask) in [
        (f, 0),
        (f, 3),
        (Prefix { mask: 1, ..f }, 1),
        (Prefix { history: 9, ..f }, 1),
        (
            Prefix {
                readings: [4, 0],
                ..f
            },
            1,
        ),
        (
            Prefix {
                readings: [5, 1],
                ..f
            },
            1,
        ),
    ] {
        assert!(observer(&p, prefix, mask, 2).is_err());
    }
    for (h, m) in [(0, 0), (3, 255), (4, 255), (255, 255)] {
        assert!(execute(&p, 2, h, m, Body::ALL[0], |_| panic!("invalid prefix")).is_err());
    }
}

#[test]
fn the_same_support_can_require_different_unvisited_branches() {
    let p = problem(901);
    let narrow = cut(&p, 11, 4, 13, 3);
    let wide = cut(&p, 12, 4, 12, 3);
    for (history, y, total) in [(1, 5, 148), (2, 7, 184)] {
        let tree = plan(&p, history, 17);
        assert_eq!(tree.first, Some(Action::Probe(Site(54))));
        assert_eq!(
            tree.score,
            Outcome {
                declarations: 2,
                passes: 2,
                remaining: 0,
                optional: total,
                interactions: 4,
                probes: 2
            }
        );
        let mut optional = 0;
        for (i, b) in [(0, Body::ALL[0]), (4, Body::ALL[4])] {
            let r = execute(&p, 2, history, 255, b, |m| {
                assert_eq!(m, 17);
                tree.clone()
            })
            .unwrap();
            assert_eq!(
                r.codes,
                [
                    code(&p, cut(&p, 4, 4, 4, y)),
                    55,
                    code(&p, if i == 0 { narrow } else { wide })
                ]
            );
            assert_eq!(r.readings, [y, if i == 0 { 0 } else { y }, 3]);
            assert_eq!(r.masks, [17, 1 << i, 1 << i]);
            assert_eq!(
                (r.steps, r.calibration, r.probes, r.outcome().interactions),
                (3, 1, 1, 2)
            );
            assert!(r.declared);
            optional += r.score.optional;
        }
        assert_eq!(optional, total);
    }
    let old = plan(&p, 1, 17);
    for b in [Body::ALL[0], Body::ALL[4]] {
        assert!(execute(&p, 2, 2, 17, b, |_| old.clone()).is_err());
    }
    let mut corrupt = old.clone();
    corrupt.branches.push(corrupt.branches[0]);
    assert!(execute(&p, 2, 1, 17, Body::ALL[0], |_| corrupt).is_err());
    for (y, mask) in [(5, 0), (5, 1), (0, 16), (255, 16)] {
        let mut bad = old.clone();
        let other = bad.branches.iter_mut().find(|b| b.reading == 5).unwrap();
        other.reading = y;
        other.mask = mask;
        assert!(execute(&p, 2, 1, 17, Body::ALL[0], |_| bad).is_err());
    }
    let mut bad = old;
    bad.first = None;
    assert!(execute(&p, 2, 1, 17, Body::ALL[0], |_| bad).is_err());
}

#[test]
fn all_prefix_conflicts_are_paid_and_stop_before_planning() {
    let p = problem(901);
    let mut clashes = [[0; 3]; 4];
    for c in Contract::ALL {
        for (i, old) in Body::ALL.into_iter().enumerate() {
            let old_mask = witness(&problem(1), 1, old, 5).unwrap().mask;
            for (j, new) in Body::ALL.into_iter().enumerate() {
                for (h, answers) in [[0; 4], [5, 4, 3, 2], [7, 6, 4, 4]].into_iter().enumerate() {
                    let fail = matches!(c, Contract::Fixed | Contract::Response)
                        && answers[i % 4] != answers[j % 4];
                    let r = execute(&p, 2, h as u8, c.prior(old_mask), new, |m| {
                        assert!(!fail && m != 0);
                        Plan {
                            first: None,
                            branches: vec![],
                            score: Outcome::default(),
                            legal_seconds: 0,
                        }
                    })
                    .unwrap();
                    assert_eq!(r.conflict, u8::from(fail));
                    assert_eq!(r.mask == 0, fail);
                    assert_eq!(r.readings, [answers[j % 4], 0, 0]);
                    assert_eq!((r.steps, r.calibration), (u8::from(h > 0), u8::from(h > 0)));
                    assert_eq!(r.score.remaining, 7);
                    assert_eq!(
                        r.score.optional,
                        u32::from(answers[j % 4]) * if j < 4 { 5 } else { 13 }
                    );
                    assert_eq!((r.first_loss, r.declared), (0, false));
                    clashes[c as usize][h] += usize::from(fail);
                }
            }
        }
    }
    assert_eq!(clashes, [[0, 48, 40], [0; 3], [0, 48, 40], [0; 3]]);
}

#[test]
fn damage_is_private_even_when_another_action_remains() {
    let p = problem(1082);
    let ok = stationary(1082, 0, 1, 1);
    let r = stationary(1082, 0, 1, 5);
    assert_eq!(
        (r.codes, r.masks, r.readings),
        (ok.codes, ok.masks, ok.readings)
    );
    assert_eq!(
        r.codes,
        [
            code(&p, cut(&p, 20, 3, 20, 3)),
            code(&p, cut(&p, 11, 4, 11, 3)),
            0
        ]
    );
    assert_eq!(r.masks, [1, 1, 0]);
    assert_eq!(r.readings, [3, 3, 0]);
    assert_eq!(ok.outcome().passes, 1);
    assert_eq!(ok.score.optional, 23);
    assert_eq!((r.first_loss, r.conflict), (1, 0));
    assert_eq!(
        (r.score.remaining, r.score.lost, r.score.optional),
        (0, 30, 41)
    );
    assert_eq!(
        r.outcome(),
        Outcome {
            declarations: 1,
            interactions: 2,
            optional: 41,
            ..Outcome::default()
        }
    );
}

#[test]
fn silent_shortfall_and_excess_can_each_invalidate_a_declaration() {
    for (goal, old, new, w, v) in [(1081, 1, 5, 0, 15), (1441, 5, 1, 6, 0)] {
        let r = stationary(goal, 0, old, new);
        assert_eq!(
            (r.declared, r.steps, r.conflict, r.outcome().passes),
            (true, 1, 0, 0)
        );
        assert_eq!((r.score.remaining, r.score.lost), (w, v));
        assert_eq!(r.readings, [3, 0, 0]);
    }
}

#[test]
fn changed_body_distinguishes_aliases_and_can_conflict_after_loss() {
    let p = problem(1121);
    let r = stationary(1121, 0, 3, 4);
    assert_eq!(r.codes, [code(&p, cut(&p, 11, 4, 11, 9)), 0, 0]);
    assert_eq!(
        (r.readings, r.masks, r.score.remaining),
        ([5, 0, 0], [0; 3], 1)
    );
    assert_eq!(
        (r.steps, r.first_loss, r.conflict, r.declared),
        (1, 0, 1, false)
    );
    let r = stationary(1081, 2, 4, 3);
    assert_eq!(r.readings, [4, 4, 0]);
    assert_eq!(r.masks, [8, 0, 0]);
    assert_eq!(
        (r.steps, r.calibration, r.first_loss, r.conflict),
        (2, 1, 2, 2)
    );
    assert_eq!((r.declared, r.score.lost, r.mask), (false, 5, 0));
    assert_eq!(r.outcome().interactions, 1);
}

#[test]
fn commit_rejects_an_unsafe_second_action() {
    let p = problem(901);
    let mut tree = plan(&p, 1, 17);
    tree.branches
        .iter_mut()
        .find(|b| b.reading == 0)
        .unwrap()
        .second = Some(cut(&p, 11, 4, 13, 4));
    assert_eq!(
        execute(&p, 2, 1, 17, Body::ALL[0], |_| tree),
        Err(Error::NotAdmitted)
    );
}

#[test]
fn the_survey_can_pass_without_a_declaration_on_a_valid_body() {
    // All eight bodies reach depth 3 on their own disc, with four wide
    // passes and only one isolated by the last ring reading.
    let p = problem(901);
    let tree = plan(&p, 0, 255);
    let mut total = Outcome::default();
    for (i, b) in Body::ALL.into_iter().enumerate() {
        let r = execute(&p, 1, 0, 255, b, |_| tree.clone()).unwrap();
        assert_eq!(r.mask, [1, 102, 102, 136, 16, 102, 102, 136][i]);
        assert_eq!(r.declared, i == 4);
        assert_eq!(r.outcome().passes, u32::from(i >= 4));
        assert_eq!(r.score.optional, if i < 4 { 14 } else { 32 });
        assert_eq!(r.probes, u8::from(i % 4 == 0));
        assert_eq!(r.steps, 2);
        let o = r.outcome();
        total.declarations += o.declarations;
        total.passes += o.passes;
        total.remaining += o.remaining;
        total.interactions += o.interactions;
        total.optional += o.optional;
        total.probes += o.probes;
    }
    assert_eq!(
        total,
        Outcome {
            declarations: 1,
            passes: 4,
            remaining: 24,
            interactions: 16,
            optional: 184,
            probes: 2
        }
    );
    assert_eq!(total, tree.score);
}

#[test]
fn complete_after_calibration_requires_no_plan() {
    // A noncatalogue goal asking only for the already paid witness center.
    let mut bands = problem(901).bands().to_vec();
    for b in &mut bands {
        b.lo = 0;
    }
    bands[104].lo = 2;
    let p = Problem::new(25, 9, bands).unwrap();
    let r = execute(&p, 2, 1, 255, Body::ALL[0], |_| panic!("complete observer")).unwrap();
    assert_eq!(
        (r.declared, r.steps, r.calibration, r.mask),
        (true, 1, 1, 17)
    );
    assert_eq!(r.outcome().interactions, 0);
}

#[test]
fn no_second_command_can_be_appended_to_a_complete_branch() {
    let p = problem(1081);
    let mut tree = plan(&p, 0, 1);
    assert_eq!(tree.branches.len(), 1);
    assert_eq!(tree.branches[0].second, None);
    tree.branches[0].second = Some(Action::Probe(Site(0)));
    assert_eq!(
        execute(&p, 2, 0, 1, Body::ALL[0], |_| tree),
        Err(Error::OutOfSequence)
    );
}
