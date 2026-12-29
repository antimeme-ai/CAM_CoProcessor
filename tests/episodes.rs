use cam_coprocessor::{Body, Case, Mode, Purpose, Stop, run};

#[test]
fn transfer_only_the_observed_body_and_refuse_silent_damage() {
    let source = Case::Witness.problem();
    let target = Case::Tight.problem();
    let narrow = Body::new(1, 3, 0).unwrap();
    let wide = Body::new(2, 3, 0).unwrap();
    let prior = run(&source, 1, narrow, 255, 3, Mode::Dual).unwrap();
    assert!(prior.accepted());
    assert_eq!(prior.mask, narrow.bit());
    let fresh = run(&target, 2, narrow, 255, 3, Mode::Dual).unwrap();
    assert_eq!(fresh.stop, Some(Stop::Stalled));
    assert!(fresh.steps.is_empty());
    let transferred = run(&target, 3, narrow, prior.mask, 3, Mode::Dual).unwrap();
    assert!(transferred.accepted());
    assert_eq!(transferred.steps.len(), 1);
    let drift = run(&target, 4, wide, prior.mask, 3, Mode::Dual).unwrap();
    assert_eq!(drift.steps[0].value, transferred.steps[0].value);
    assert_eq!(
        drift.steps[0].request.action,
        transferred.steps[0].request.action
    );
    assert!(drift.requested_finish());
    assert!(!drift.accepted());
    assert_eq!((drift.survey.lost, drift.survey.worst), (8, 1));
    assert_eq!(drift.mask, narrow.bit());
}

#[test]
fn changed_depth_response_is_detected_after_the_irreversible_effect() {
    let p = Case::Tight.problem();
    let slow = Body::new(1, 2, 1).unwrap();
    let fast = Body::new(1, 3, 0).unwrap();
    let e = run(&p, 9, fast, slow.bit(), 3, Mode::Dual).unwrap();
    assert_eq!(e.steps.len(), 1);
    assert_eq!(e.stop, Some(Stop::Conflict));
    assert_eq!(e.mask, 0);
    assert_eq!(e.survey.lost, 10);
    assert!(!e.accepted());
}

#[test]
fn unseen_success_is_not_declared() {
    let p = Case::Twin.problem();
    let h = Body::ALL[4];
    let e = run(&p, 1, h, 255, 2, Mode::Rate).unwrap();
    assert_eq!(e.survey.remaining, 0);
    assert_eq!(e.survey.lost, 0);
    assert_eq!(e.stop, Some(Stop::Budget));
    assert!(!e.accepted());
}

#[test]
fn archived_episodes_reconcile_every_interaction_against_the_body() {
    for case in [Case::Twin, Case::Witness] {
        let p = case.problem();
        for h in Body::ALL {
            for mode in Mode::ALL {
                let prior = if mode.privileged() { h.bit() } else { 255 };
                let e = run(&p, 4, h, prior, 3, mode).unwrap();
                let mut z = p.blank();
                let mut mask = prior;
                for (i, step) in e.steps.iter().enumerate() {
                    assert_eq!(step.request.step as usize, i + 1);
                    assert_eq!(step.request.job, 4);
                    let value = p.apply(&mut z, h, step.request.action).unwrap();
                    assert_eq!((value, &z), (step.value, &step.actual));
                    assert_eq!(step.mask & mask, step.mask);
                    assert_ne!(step.mask & h.bit(), 0);
                    mask = step.mask;
                    if mode == Mode::Withheld {
                        assert_eq!(mask, 255)
                    }
                    assert_eq!(p.score(&z).unwrap().lost, 0);
                    for (j, &v) in z.iter().enumerate() {
                        let range = step.envelope.as_ref().unwrap()[j];
                        assert!((range.lo..=range.hi).contains(&v));
                    }
                }
                assert_eq!(e.mask, mask);
                assert_eq!(e.survey, p.score(&z).unwrap());
                assert_eq!(e.cuts() + e.probes(), e.steps.len());
                assert_eq!(
                    e.probes(),
                    e.steps
                        .iter()
                        .filter(|s| s.purpose == Purpose::Sense)
                        .count()
                );
                assert!(e.steps.len() <= 3);
                if e.requested_finish() {
                    assert!(e.accepted())
                }
            }
        }
    }
}

#[test]
fn catalogue_has_protected_cells_and_known_body_witnesses() {
    for case in Case::ALL {
        let p = case.problem();
        assert!(p.bands().iter().any(|b| b.hi == 0));
        assert!(p.bands().iter().any(|b| b.lo > 0));
        let feasible = Body::ALL
            .into_iter()
            .filter(|&h| p.reachable(&p.blank(), h).unwrap())
            .count();
        let wanted = match case {
            Case::Trap => 3,
            Case::Witness | Case::Tight | Case::Mixed => 4,
            _ => 8,
        };
        assert_eq!(feasible, wanted, "{case:?}");
    }
}
