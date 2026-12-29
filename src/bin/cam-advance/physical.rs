//! Physical accounting common to the tables and the live demonstration.
use cam_coprocessor::life::{Trial, execute};
use cam_coprocessor::search::{Catalogue, ColdPartition, Continuation, Outcome, Plan};
use cam_coprocessor::{Action, Body, Error, Mode, Problem, Site, Tool};

pub const MASKS: [u8; 21] = [
    1, 2, 4, 6, 8, 12, 16, 17, 32, 34, 64, 68, 96, 102, 128, 136, 192, 196, 204, 238, 255,
];

#[derive(Clone, Copy)]
pub enum Piece {
    First,
    Second,
}
impl Piece {
    pub fn job(self, goal: u32) -> u64 {
        2 * u64::from(goal) + u64::from(matches!(self, Self::Second))
    }
}

pub fn cold(p: &Problem, mask: u8, job: u64) -> Result<Tool<'_>, Error> {
    Tool::new(p, job, &p.blank(), mask, 2, Mode::Dual)
}

/// Full local tie order. Count every admitted second considered by the
/// distinct first requests, not only the seconds under the final winner.
pub fn full(c: &Catalogue<'_, '_>) -> Result<(Plan, u64), Error> {
    let mut best = c.stop();
    let mut work = 0u64;
    for i in 0..c.openings().len() {
        let plan = c.expand(i)?;
        work += u64::from(plan.legal_seconds);
        if plan.score.key() > best.score.key() {
            best = plan;
        }
    }
    Ok((best, work))
}

pub struct Execution {
    pub trials: Vec<(Body, Trial)>,
    pub total: Outcome,
}

impl Execution {
    pub fn partition(&self) -> Result<ColdPartition, Error> {
        if self.trials.len() != 8 {
            return Err(Error::InvalidPrior);
        }
        let mut number = 0;
        for (body, t) in &self.trials {
            number |= t.mask.trailing_zeros() << (3 * body.bit().trailing_zeros());
        }
        let part = ColdPartition::new(number).ok_or(Error::InvalidPrior)?;
        for (_, t) in &self.trials {
            if !part.masks().contains(&t.mask) {
                return Err(Error::InvalidPrior);
            }
        }
        Ok(part)
    }
}

pub fn single(p: &Problem, job: u64, prior: u8, body: Body, plan: &Plan) -> Result<Trial, Error> {
    if prior & body.bit() == 0
        || plan.branches.len() > 4
        || plan
            .branches
            .windows(2)
            .any(|b| b[0].reading >= b[1].reading)
    {
        return Err(Error::InvalidPrior);
    }
    let trial = execute(p, job, 0, prior, body, |_| plan.clone())?;
    if trial.steps > 2
        || trial.calibration != 0
        || trial.first_loss != 0
        || trial.conflict != 0
        || trial.score.lost != 0
        || (trial.declared && trial.score.remaining != 0)
    {
        return Err(Error::InvalidStock);
    }
    let mut old = prior;
    for &mask in trial.masks.iter().take(usize::from(trial.steps)) {
        if mask & body.bit() == 0 || old & mask != mask {
            return Err(Error::InvalidPrior);
        }
        old = mask;
    }
    if old != trial.mask {
        return Err(Error::InvalidPrior);
    }
    Ok(trial)
}

pub fn replay(p: &Problem, job: u64, prior: u8, plan: &Plan) -> Result<Execution, Error> {
    let mut trials = Vec::with_capacity(prior.count_ones() as usize);
    let mut total = Outcome::default();
    for h in Body::ALL {
        if h.bit() & prior == 0 {
            continue;
        }
        let t = single(p, job, prior, h, plan)?;
        total.add(t.outcome());
        trials.push((h, t));
    }
    if trials.is_empty() {
        return Err(Error::InvalidPrior);
    }
    // The full observed history identifies the terminal set. A matching
    // last reading alone does not. Reconstruct the declaration from surveys.
    for (_, t) in &trials {
        let mut mask = 0;
        let mut passes = true;
        for (h, other) in &trials {
            if other.steps == t.steps && other.readings == t.readings {
                if other.codes != t.codes {
                    return Err(Error::InvalidAction);
                }
                mask |= h.bit();
                passes &= other.score.remaining == 0;
            }
        }
        if mask != t.mask || passes != t.declared {
            return Err(Error::InvalidPrior);
        }
    }
    Ok(Execution { trials, total })
}

/// A paid diagnostic on the witness, without a free calibration prefix.
pub fn diagnostic(p: &Problem, depth: u8) -> Result<Plan, Error> {
    let center = Site(104);
    let (id, _) = p
        .segments()
        .find(|(_, s)| s.ends() == (center, center))
        .ok_or(Error::InvalidAction)?;
    let first = Action::Cut(id, depth);
    let mut groups = [0u8; 17];
    for h in Body::ALL {
        let y = p.apply(&mut p.blank(), h, first)?;
        groups[usize::from(y)] |= h.bit();
    }
    let branches = groups
        .into_iter()
        .enumerate()
        .filter(|&(_, mask)| mask != 0)
        .map(|(y, mask)| Continuation {
            reading: y as u8,
            mask,
            second: Some(Action::Probe(Site(54))),
        })
        .collect();
    // Prescriptions are evaluated by replay. No search cost is imputed.
    Ok(Plan {
        first: Some(first),
        branches,
        score: Outcome::default(),
        legal_seconds: 0,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use cam_coprocessor::{Reading, Stop, fixtures::Goal};
    #[test]
    fn same_goal_different_blank_rejects_old_reading() {
        let p = Goal::by_id(901).unwrap().problem();
        let mut a = cold(&p, 255, Piece::First.job(901)).unwrap();
        let mut b = cold(&p, 255, Piece::Second.job(901)).unwrap();
        let action = Action::Probe(Site(54));
        let old = a.commit(a.propose(action).unwrap()).unwrap();
        b.commit(b.propose(action).unwrap()).unwrap();
        assert_eq!(b.observe(Some(Reading::exact(old, 0))), Err(Stop::Stale));
    }
}
