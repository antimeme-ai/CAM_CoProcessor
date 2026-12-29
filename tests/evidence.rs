use cam_coprocessor::{
    Action, Band, Body, Error, Mode, Problem, Reading, SegmentId, Site, Stop, Tool,
};

fn flat(hi: u8) -> Problem {
    Problem::new(5, 5, vec![Band { lo: 1, hi }; 25]).unwrap()
}

fn issue(t: &mut Tool<'_>, action: Action) -> Result<cam_coprocessor::Request, Error> {
    t.commit(t.propose(action)?)
}

fn step(p: &Problem, tool: &mut Tool<'_>, actual: &mut [u8], h: Body, action: Action) {
    let request = issue(tool, action).unwrap();
    let value = p.apply(actual, h, action).unwrap();
    tool.observe(Some(Reading::exact(request, value))).unwrap();
    assert_eq!(tool.estimate(h), Some(&*actual));
    assert_eq!(p.score(actual).unwrap().lost, 0);
}

#[test]
fn keep_joint_stocks_and_filter_on_the_ring() {
    let p = flat(6);
    for h in Body::ALL {
        let mut actual = p.blank();
        let mut tool = Tool::new(&p, 1, &actual, 255, 3, Mode::Dual).unwrap();
        step(&p, &mut tool, &mut actual, h, Action::Cut(SegmentId(0), 6));
        let narrow = Body::new(1, h.gain(), h.loss()).unwrap();
        let wide = Body::new(2, h.gain(), h.loss()).unwrap();
        assert_eq!(tool.mask(), narrow.bit() | wide.bit());
        assert_eq!(tool.estimate(narrow).unwrap()[2], 0);
        assert_eq!(tool.estimate(wide).unwrap()[2], actual[12]);
        step(&p, &mut tool, &mut actual, h, Action::Probe(Site(2)));
        assert_eq!(tool.mask(), h.bit());
        assert_eq!(tool.remaining(), 1);
    }
}

#[test]
fn the_guard_rejects_a_single_disagreeing_explanation_before_any_effect() {
    let mut bands = vec![Band { lo: 0, hi: 6 }; 25];
    bands[12].lo = 6;
    bands[2].hi = 0;
    let p = Problem::new(5, 5, bands).unwrap();
    let fast = Body::new(2, 3, 0).unwrap();
    let slow = Body::new(1, 2, 1).unwrap();
    let a = Action::Cut(SegmentId(0), 6);
    let mut tool = Tool::new(&p, 1, &p.blank(), fast.bit() | slow.bit(), 2, Mode::Dual).unwrap();
    assert_eq!(issue(&mut tool, a), Err(Error::NotAdmitted));
    assert_eq!(tool.remaining(), 2);
    assert_eq!(tool.estimate(slow), Some(&p.blank()[..]));
    let mut known = Tool::new(&p, 1, &p.blank(), slow.bit(), 1, Mode::Known).unwrap();
    assert!(issue(&mut known, a).is_ok());
}

#[test]
fn closed_interval_includes_both_endpoints_and_contradiction_is_terminal() {
    let p = flat(6);
    let mut t = Tool::new(&p, 1, &p.blank(), 255, 3, Mode::Passive).unwrap();
    let request = issue(&mut t, Action::Cut(SegmentId(0), 6)).unwrap();
    t.observe(Some(Reading {
        request,
        depth: Band { lo: 4, hi: 5 },
    }))
    .unwrap();
    for h in Body::ALL {
        assert_eq!(
            t.estimate(h).is_some(),
            (h.gain(), h.loss()) == (2, 0) || (h.gain(), h.loss()) == (3, 1)
        );
    }
    let request = issue(&mut t, Action::Probe(Site(12))).unwrap();
    assert_eq!(
        t.observe(Some(Reading::exact(request, 6))),
        Err(Stop::Conflict)
    );
    assert_eq!(t.mask(), 0);
    assert_eq!(
        issue(&mut t, Action::Probe(Site(12))),
        Err(Error::OutOfSequence)
    );
}

#[test]
fn only_the_live_request_can_advance_the_estimator() {
    let p = flat(6);
    let cut = Action::Cut(SegmentId(0), 6);
    for error in 0..5 {
        let mut t = Tool::new(&p, 2, &p.blank(), 255, 3, Mode::Dual).unwrap();
        let mut r = issue(&mut t, cut).unwrap();
        assert_eq!(issue(&mut t, cut), Err(Error::OutOfSequence));
        match error {
            0 => r.job = 1,
            1 => r.step += 1,
            2 => r.action = Action::Probe(r.site),
            3 => r.site = Site(2),
            _ => {
                t.observe(Some(Reading::exact(r, 6))).unwrap();
            }
        }
        let prior = t.mask();
        assert_eq!(t.observe(Some(Reading::exact(r, 5))), Err(Stop::Stale));
        assert_eq!(t.mask(), prior);
        assert_eq!(issue(&mut t, cut), Err(Error::OutOfSequence));
    }
}

#[test]
fn a_missing_reply_is_not_a_rollback() {
    let p = flat(6);
    let cut = Action::Cut(SegmentId(0), 6);
    let mut t = Tool::new(&p, 1, &p.blank(), 255, 3, Mode::Dual).unwrap();
    let r = issue(&mut t, cut).unwrap();
    let mut z = p.blank();
    p.apply(&mut z, Body::ALL[0], r.action).unwrap();
    assert_eq!(t.observe(None), Err(Stop::Missing));
    assert_eq!(t.remaining(), 2);
    assert_eq!(z[12], 6);
    assert_eq!(t.estimate(Body::ALL[0]), Some(&z[..]));
    assert_eq!(issue(&mut t, cut), Err(Error::OutOfSequence));
}

#[test]
fn no_empty_or_inconsistent_start_and_no_unpaid_request() {
    let p = flat(6);
    assert!(Tool::new(&p, 1, &p.blank(), 0, 1, Mode::Dual).is_err());
    assert!(Tool::new(&p, 1, &p.blank(), 255, 1, Mode::Known).is_err());
    assert!(Tool::new(&p, 1, &[7; 25], 255, 1, Mode::Dual).is_err());
    let mut t = Tool::new(&p, 1, &p.blank(), 255, 0, Mode::Dual).unwrap();
    assert_eq!(
        issue(&mut t, Action::Probe(Site(12))),
        Err(Error::OutOfSequence)
    );
}

#[test]
fn a_delayed_proposal_cannot_commit_as_a_fresh_step() {
    let p = flat(6);
    let mut t = Tool::new(&p, 6, &p.blank(), 255, 3, Mode::Dual).unwrap();
    let request = issue(&mut t, Action::Cut(SegmentId(0), 6)).unwrap();
    t.observe(Some(Reading::exact(request, 6))).unwrap();
    assert!(t.admitted(request.action));
    assert_eq!(t.commit(request), Err(Error::OutOfSequence));
    assert_eq!(t.remaining(), 2);
}
