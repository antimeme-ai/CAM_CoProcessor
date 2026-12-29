//! Paid observations on one piece and support transfer to a fresh blank.
//! Physical measurements are the only path from the real surface to the tool.

use crate::fixtures::Prefix;
use crate::policy::limit_and_min;
use crate::search::{Continuation, Outcome, Plan, code};
use crate::{Action, Body, Error, Mode, Problem, Reading, Score, Site, Stop, Tool};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Contract {
    Fixed,
    Radius,
    Response,
    Any,
}

impl Contract {
    pub const ALL: [Self; 4] = [Self::Fixed, Self::Radius, Self::Response, Self::Any];

    /// Union of possible successors of a nonempty support. The low and high
    /// nibbles encode the same four joint gain/loss responses at each radius.
    pub fn prior(self, mask: u8) -> u8 {
        assert_ne!(mask, 0, "a conflict supplies no transferable support");
        match self {
            Self::Fixed => mask,
            Self::Radius if mask & 15 == 0 => 240,
            Self::Radius if mask & 240 == 0 => 15,
            Self::Radius | Self::Any => 255,
            Self::Response => mask | mask.rotate_left(4),
        }
    }
}

/// One physical realization. The first `steps` entries include any paid prefix.
/// Loss and conflict positions are one-based, with zero meaning absent.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Trial {
    pub codes: [u32; 3],
    pub readings: [u8; 3],
    pub masks: [u8; 3],
    pub steps: u8,
    pub calibration: u8,
    pub mask: u8,
    pub declared: bool,
    pub score: Score,
    pub first_loss: u8,
    pub conflict: u8,
    pub probes: u8,
}

impl Trial {
    /// Match the plan's cost convention. The current prefix is a cut or
    /// empty. Its material is included in the terminal survey.
    pub fn outcome(&self) -> Outcome {
        Outcome {
            declarations: u32::from(self.declared),
            passes: u32::from(self.score.remaining == 0 && self.score.lost == 0),
            remaining: self.score.remaining,
            interactions: u32::from(self.steps - self.calibration),
            optional: self.score.optional,
            probes: u32::from(self.probes),
        }
    }
}

/// Build a search-table state. Verify the complete public prefix before
/// conditioning on a subset. Its members retain their own predicted surfaces.
pub fn observer(p: &Problem, start: Prefix, mask: u8, job: u64) -> Result<Tool<'_>, Error> {
    if start.history > 2 || mask == 0 || mask & start.mask != mask {
        return Err(Error::InvalidPrior);
    }
    let mut t = start.observer(p, job)?;
    t.worlds.retain(|w| mask & w.body.bit() != 0);
    Ok(t)
}

fn dwell(p: &Problem, depth: u8) -> Result<Action, Error> {
    if p.dimensions() != (25, 9) {
        return Err(Error::InvalidTask);
    }
    let center = Site(4 * 25 + 4);
    let (id, _) = p
        .segments()
        .find(|(_, s)| s.ends() == (center, center))
        .ok_or(Error::InvalidTask)?;
    Ok(Action::Cut(id, depth))
}

/// Commitment has already advanced the predicted surfaces. Check all
/// branches here, before the first measurement filters the observer.
fn check_branches(t: &Tool<'_>, site: Site, branches: &[Continuation]) -> Result<(), Error> {
    let mut groups = [0u8; 17];
    for w in &t.worlds {
        groups[usize::from(w.z[site.0])] |= w.body.bit();
    }
    for b in branches {
        let group = groups
            .get_mut(usize::from(b.reading))
            .ok_or(Error::InvalidPrior)?;
        if b.mask == 0 || std::mem::take(group) != b.mask {
            return Err(Error::InvalidPrior);
        }
        if let Some(action) = b.second {
            let p = t.problem;
            p.sample(action)?;
            let mut unfinished = false;
            for w in t.worlds.iter().filter(|w| b.mask & w.body.bit() != 0) {
                unfinished |= !w.complete(p);
                if let Action::Cut(id, d) = action
                    && d > limit_and_min(p, p.segment(id).unwrap(), w.body, &w.z).0
                {
                    return Err(Error::NotAdmitted);
                }
            }
            if !unfinished {
                return Err(Error::OutOfSequence);
            }
        }
    }
    if groups.iter().any(|&m| m != 0) {
        return Err(Error::InvalidPrior);
    }
    Ok(())
}

struct Run<'a> {
    tool: Tool<'a>,
    surface: Vec<u8>,
    actual: Body,
    check_truth: bool,
    trial: Trial,
}

impl<'a> Run<'a> {
    fn new(
        p: &'a Problem,
        job: u64,
        prior: u8,
        actual: Body,
        calibration: u8,
    ) -> Result<Self, Error> {
        let surface = p.blank();
        let tool = Tool::new(
            p,
            job,
            &surface,
            prior,
            2 + u16::from(calibration),
            Mode::Dual,
        )?;
        Ok(Self {
            tool,
            surface,
            actual,
            check_truth: prior & actual.bit() != 0,
            trial: Trial {
                calibration,
                mask: prior,
                ..Trial::default()
            },
        })
    }

    /// The branch list, if present, belongs to this opening. A contradiction
    /// returns no usable reading. Every other protocol error aborts the study.
    fn step(&mut self, a: Action, branches: Option<&[Continuation]>) -> Result<Option<u8>, Error> {
        let ticket = self.tool.commit(self.tool.propose(a)?)?;
        if let Some(branches) = branches {
            check_branches(&self.tool, ticket.site, branches)?;
        }
        let p = self.tool.problem;
        let y = p.apply(&mut self.surface, self.actual, a)?;
        let r = &mut self.trial;
        let i = usize::from(r.steps);
        r.steps += 1;
        r.codes[i] = code(p, a);
        r.readings[i] = y;
        r.probes += u8::from(matches!(a, Action::Probe(_)));
        if r.first_loss == 0
            && let Action::Cut(id, _) = a
            && p.segment(id)
                .unwrap()
                .support(self.actual)
                .iter()
                .any(|s| self.surface[s.0] > p.bands()[s.0].hi)
        {
            r.first_loss = r.steps;
        }
        let result = self.tool.observe(Some(Reading::exact(ticket, y)));
        r.mask = self.tool.mask();
        r.masks[i] = r.mask;
        if self.check_truth
            && (r.first_loss != 0 || self.tool.estimate(self.actual) != Some(&self.surface))
        {
            return Err(Error::InvalidStock);
        }
        match result {
            Ok(()) => Ok(Some(y)),
            Err(Stop::Conflict) => {
                r.conflict = r.steps;
                Ok(None)
            }
            Err(_) => Err(Error::OutOfSequence),
        }
    }

    fn finish(mut self) -> Result<Trial, Error> {
        self.trial.declared =
            self.tool.fault.is_none() && self.tool.pending.is_none() && self.tool.complete();
        self.trial.score = self.tool.problem.score(&self.surface)?;
        if self.check_truth && self.trial.declared && self.trial.outcome().passes == 0 {
            return Err(Error::InvalidStock);
        }
        Ok(self.trial)
    }
}

/// Execute a two-action tree after the prescribed current history. Only a
/// live posterior reaches the caller. A free stop consumes no ticket.
pub fn execute(
    p: &Problem,
    job: u64,
    history: u8,
    prior: u8,
    actual: Body,
    plan: impl FnOnce(u8) -> Plan,
) -> Result<Trial, Error> {
    let prefix = match history {
        0 => None,
        1 => Some(dwell(p, 5)?),
        2 => Some(dwell(p, 7)?),
        _ => return Err(Error::InvalidPrior),
    };
    let mut run = Run::new(p, job, prior, actual, u8::from(prefix.is_some()))?;
    if let Some(a) = prefix
        && run.step(a, None)?.is_none()
    {
        return run.finish();
    }
    if run.tool.complete() {
        return run.finish();
    }
    let tree = plan(run.tool.mask());
    if let Some(first) = tree.first {
        if let Some(y) = run.step(first, Some(&tree.branches))? {
            let branch = tree
                .branches
                .iter()
                .find(|b| b.reading == y && b.mask == run.tool.mask())
                .ok_or(Error::InvalidPrior)?;
            if let Some(a) = branch.second {
                run.step(a, None)?;
            }
        }
    } else if !tree.branches.is_empty() {
        return Err(Error::InvalidAction);
    }
    run.finish()
}

/// The old job spends its two ordinary actions on the witness, with no
/// calibration prefix or access to the identity of the next piece.
pub fn witness(p: &Problem, job: u64, actual: Body, depth: u8) -> Result<Trial, Error> {
    if !matches!(depth, 3 | 5) {
        return Err(Error::InvalidAction);
    }
    let mut run = Run::new(p, job, 255, actual, 0)?;
    run.step(dwell(p, depth)?, None)?;
    run.step(Action::Probe(Site(2 * 25 + 4)), None)?;
    run.finish()
}
