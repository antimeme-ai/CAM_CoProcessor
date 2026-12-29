//! Execute a fixed contingent plan against each possible actual body.
//! The observer never receives the actual surface or a private body index.

use cam_coprocessor::fixtures::Prefix;
use cam_coprocessor::search::{Outcome, Plan, code};
use cam_coprocessor::{Action, Body, Mode, Problem, Reading, Tool};

fn act(p: &Problem, t: &mut Tool<'_>, z: &mut [u8], h: Body, action: Action) -> u8 {
    let request = t.commit(t.propose(action).unwrap()).unwrap();
    let y = p.apply(z, h, request.action).unwrap();
    t.observe(Some(Reading::exact(request, y))).unwrap();
    assert_eq!(t.estimate(h), Some(&*z));
    y
}

fn complete(p: &Problem, observer: &Tool<'_>) -> bool {
    Body::ALL
        .iter()
        .filter_map(|&h| observer.estimate(h))
        .all(|z| z.iter().zip(p.bands()).all(|(&depth, b)| depth >= b.lo))
}

struct Trial {
    job: u64,
    prefix: Prefix,
    opening: u32,
}

impl Drop for Trial {
    fn drop(&mut self) {
        if std::thread::panicking() {
            eprintln!(
                "verification failed for goal {}, job {}, {:?}, opening {}",
                self.job / 100000 / 32,
                self.job,
                self.prefix,
                self.opening
            );
        }
    }
}

pub fn verify(p: &Problem, r: Prefix, plan: &Plan, job: u64) -> [u32; 16] {
    capture(p, r, plan, job, |_, _| {})
}

pub(super) enum Stage {
    Calibrated,
    AfterFirst,
    Terminal,
}

/// Visit each body's actual grids in execution order. Normal verification
/// specializes this with an empty callback and retains no extra surfaces.
pub(super) fn capture(
    p: &Problem,
    r: Prefix,
    plan: &Plan,
    job: u64,
    mut save: impl FnMut(Stage, &[u8]),
) -> [u32; 16] {
    let _trial = Trial {
        job,
        prefix: r,
        opening: plan.first.map_or(0, |a| code(p, a)),
    };
    let mut first_groups = [0u8; 17];
    let mut totals = Outcome::default();
    let mut record = [0u32; 16];
    let mut histories = [const { None }; 8];
    let prefix = r.calibration(p);
    for (i, h) in Body::ALL.into_iter().enumerate() {
        if h.bit() & r.mask == 0 {
            continue;
        }
        let mut actual = p.blank();
        let mut tool = Tool::new(
            p,
            job + i as u64,
            &p.blank(),
            255,
            2 + prefix.len() as u16,
            Mode::Dual,
        )
        .unwrap();
        for &(a, y) in &prefix {
            assert_eq!(act(p, &mut tool, &mut actual, h, a), y);
        }
        assert_eq!(tool.mask(), r.mask);
        save(Stage::Calibrated, &actual);
        if let Some(first) = plan.first {
            let y = act(p, &mut tool, &mut actual, h, first);
            save(Stage::AfterFirst, &actual);
            first_groups[y as usize] |= h.bit();
            let branch = plan
                .branches
                .iter()
                .find(|b| b.reading == y)
                .expect("missing continuation");
            assert_eq!(branch.mask, tool.mask());
            totals.probes += u32::from(matches!(first, Action::Probe(_)));
            let mut word = u32::from(y) + 1;
            if let Some(second) = branch.second {
                let z = act(p, &mut tool, &mut actual, h, second);
                word |= code(p, second) << 5;
                word |= (u32::from(z) + 1) << 19;
                totals.probes += u32::from(matches!(second, Action::Probe(_)));
            }
            record[i + 8] = word;
        } else {
            save(Stage::AfterFirst, &actual);
        }
        // Declaration precedes the independent survey. No plan is allowed to
        // discard a physically complete member of an unresolved group.
        let declared = complete(p, &tool);
        if declared && plan.first.is_some() {
            record[i + 8] |= 1 << 24;
        }
        let survey = p.score(&actual).unwrap();
        save(Stage::Terminal, &actual);
        assert_eq!(survey.lost, 0, "protected removal in job {job}");
        assert!(!declared || survey.remaining == 0);
        totals.interactions += u32::from(2 - tool.remaining());
        totals.remaining += survey.remaining;
        totals.optional += survey.optional;
        totals.passes += u32::from(survey.remaining == 0);
        totals.declarations += u32::from(declared);
        histories[i] = Some((tool, actual));
    }
    // Independently reconstruct every posterior from equal observation
    // histories. Compare all the paired surfaces, including non-actual ones.
    let observed = first_groups
        .into_iter()
        .enumerate()
        .filter(|&(_, m)| m != 0);
    assert!(
        observed.eq(plan
            .branches
            .iter()
            .map(|b| (usize::from(b.reading), b.mask))),
        "the planned continuations must match the observed groups exactly"
    );
    let readings = |i: usize| record[8 + i] & (31 | (31 << 19));
    for (i, trial) in histories.iter().enumerate() {
        let Some((tool, _)) = trial else {
            continue;
        };
        for (j, &h) in Body::ALL.iter().enumerate() {
            let expected = histories[j]
                .as_ref()
                .filter(|_| readings(i) == readings(j))
                .map(|(_, z)| z.as_slice());
            assert_eq!(tool.estimate(h), expected);
        }
    }
    assert_eq!(
        totals, plan.score,
        "job {job}, prefix {r:?}, opening {:?}",
        plan.first
    );
    record[..8].copy_from_slice(&[
        totals.declarations,
        totals.passes,
        totals.remaining,
        totals.interactions,
        totals.optional,
        totals.probes,
        plan.branches.len() as u32,
        plan.legal_seconds,
    ]);
    record
}
