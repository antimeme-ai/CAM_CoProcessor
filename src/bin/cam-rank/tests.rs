use super::*;
use cam_coprocessor::Problem;
use cam_coprocessor::search::Opening;
use cam_coprocessor::{Action, Site};

fn example(t: u32) -> (Problem, Prefix) {
    let p = Goal::by_id(t).unwrap().problem();
    let prefix = Prefix::all(&p)
        .into_iter()
        .find(|r| r.history == 1 && r.readings == [5, 0])
        .unwrap();
    (p, prefix)
}

#[test]
fn mixed_branches_keep_their_actual_readings() {
    let (p, r) = example(181);
    let obs = r.observer(&p, 9).unwrap();
    let cat = Catalogue::new(&obs).unwrap();
    let i = cat.openings().iter().position(|o| o.code == 2003).unwrap();
    let mut plan = cat.expand(i).unwrap();
    let outcome = verify(&p, r, &plan, 10);
    assert_eq!(
        outcome,
        [
            1, 1, 3, 4, 141, 2, 1, 235, 526052, 0, 0, 0, 19924708, 0, 0, 0
        ]
    );
    plan.branches[0].second = Some(Action::Probe(Site(62)));
    let altered = verify(&p, r, &plan, 30);
    assert_eq!(outcome[..8], altered[..8]);
    assert_ne!(outcome[8..], altered[8..]);
}

#[test]
fn bad_branch_membership_and_physical_total_fail_verification() {
    let (p, r) = example(181);
    let obs = r.observer(&p, 9).unwrap();
    let cat = Catalogue::new(&obs).unwrap();
    for corruption in 0..2 {
        let mut wrong = cat.best();
        if corruption == 0 {
            wrong.branches[0].mask = 17;
        } else {
            wrong.score.optional += 1;
        }
        assert!(std::panic::catch_unwind(|| verify(&p, r, &wrong, 10)).is_err());
    }
}

#[test]
fn full_verification_starts_with_exactly_the_paid_surface() {
    let (p, r) = example(181);
    let obs = r.observer(&p, 9).unwrap();
    let cat = Catalogue::new(&obs).unwrap();
    assert_eq!(
        verify(&p, r, &cat.stop(), 30),
        [0, 0, 6, 0, 90, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    );
    assert_eq!(verify(&p, r, &cat.best(), 50)[..6], [2, 2, 0, 4, 138, 2]);
}

fn synthetic(weights: [f64; 789]) -> Vec<u8> {
    let mut out = b"CAMNET01".to_vec();
    for w in weights {
        out.extend(w.to_le_bytes());
    }
    out
}

#[test]
fn only_the_student_layers_cross_into_scoring() {
    let mut w = [0.; 789];
    w[0] = 1.;
    w[156] = 2.;
    w[156 + 12 * 24] = -1.;
    w[684] = 3.;
    w[784] = 4.;
    w[788] = 0.5;
    let bytes = synthetic(w);
    assert_eq!(bytes.len(), 6320);
    let net = Student::read(&bytes).unwrap();
    let mut x = [0.; 12];
    x[0] = 0.25;
    let mut u = [0.; 9];
    u[0] = 0.5;
    let expected = (2. * 0.25_f64.tanh() - 0.5).tanh() * 12. + 0.5;
    assert!((net.score(&x, &u) - expected).abs() < 1e-14);
    assert!(Student::read(&bytes[1..]).is_err());
    let mut bad = bytes.clone();
    bad[0] = 0;
    assert!(Student::read(&bad).is_err());
    bad = bytes;
    bad.push(0);
    assert!(Student::read(&bad).is_err());
    w[300] = f64::NAN;
    assert!(Student::read(&synthetic(w)).is_err());
}

#[test]
fn quantization_is_half_even_and_ties_are_canonical() {
    for (f, n) in [(1.0_f64 / 512., 195312), (3. / 512., 585938)] {
        assert_eq!(student::key(f).unwrap(), n);
        assert_eq!(student::key(-f).unwrap(), -n);
        assert_eq!(
            student::key(f64::from_bits(f.to_bits() - 1)).unwrap(),
            (f * 1e8).floor() as i64
        );
        assert_eq!(
            student::key(f64::from_bits(f.to_bits() + 1)).unwrap(),
            (f * 1e8).ceil() as i64
        );
    }
    for f in [f64::INFINITY, f64::NAN, (1u64 << 53) as f64 / 1e8] {
        assert!(student::key(f).is_err());
    }
    let net = Student::read(&synthetic([0.; 789])).unwrap();
    let offers = [8, 2, 1, 7].map(|code| Opening {
        action: Action::Probe(Site((code - 1) as usize)),
        code,
        rank: [0; 4],
        u: [0.; 9],
        branches: vec![],
    });
    assert_eq!(net.shortlist(&[0.; 12], &offers).unwrap(), [2, 1]);
}

#[test]
fn a_restricted_pass_only_pays_for_its_two_continuations() {
    let (p, r) = example(181);
    let obs = r.observer(&p, 9).unwrap();
    let cat = Catalogue::new(&obs).unwrap();
    let two = select(&cat, &[1, 0]);
    let all = select(&cat, &(0..cat.openings().len()).collect::<Vec<_>>());
    assert!(two.branches < all.branches && two.work < all.work);
    let a = cat.expand(0).unwrap();
    let b = cat.expand(1).unwrap();
    assert_eq!(two.work, a.legal_seconds + b.legal_seconds);
    assert_eq!(two.branches as usize, a.branches.len() + b.branches.len());
    assert_eq!(two.plan, cat.best());
    assert_eq!(select(&cat, &[]).plan, cat.stop());
}

#[test]
fn the_auditor_rejects_an_unused_second_branch_for_the_same_reading() {
    let (p, r) = example(181);
    let obs = r.observer(&p, 9).unwrap();
    let cat = Catalogue::new(&obs).unwrap();
    let mut wrong = cat.best();
    let mut duplicate = wrong.branches[0];
    duplicate.second = None;
    wrong.branches.push(duplicate);
    assert!(std::panic::catch_unwind(|| verify(&p, r, &wrong, 10)).is_err());
    let mut empty = cat.stop();
    empty.branches.push(duplicate);
    assert!(std::panic::catch_unwind(|| verify(&p, r, &empty, 10)).is_err());
}
