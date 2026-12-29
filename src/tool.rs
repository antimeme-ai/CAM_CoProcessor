//! Observation ownership and the material constraint. A policy can rank
//! candidates, but only a successful commit produces a request for the body.
use crate::geometry::minimum;
use crate::{Action, Band, Body, Error, Problem, Site};

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Mode {
    Withheld,
    Repeat,
    Passive,
    Rate,
    Dual,
    Known,
    Prepared,
}

impl Mode {
    pub const ALL: [Self; 7] = [
        Self::Withheld,
        Self::Repeat,
        Self::Passive,
        Self::Rate,
        Self::Dual,
        Self::Known,
        Self::Prepared,
    ];

    pub fn privileged(self) -> bool {
        matches!(self, Self::Known | Self::Prepared)
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Request {
    pub job: u64,
    pub step: u16,
    pub action: Action,
    pub site: Site,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Reading {
    pub request: Request,
    pub depth: Band,
}

impl Reading {
    pub fn exact(request: Request, value: u8) -> Self {
        Self {
            request,
            depth: Band {
                lo: value,
                hi: value,
            },
        }
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Stop {
    Missing,
    Stale,
    Conflict,
    InvalidReading,
    Infeasible,
    Stalled,
    Budget,
}

#[derive(Clone)]
pub(crate) struct World {
    pub body: Body,
    pub z: Vec<u8>,
}

impl World {
    pub fn complete(&self, p: &Problem) -> bool {
        self.z.iter().zip(p.bands()).all(|(&v, b)| v >= b.lo)
    }
}

pub(crate) struct Nominal {
    pub z: Vec<u8>,
    pub short: Option<Action>,
}

pub struct Tool<'a> {
    pub(crate) problem: &'a Problem,
    pub(crate) mode: Mode,
    pub(crate) worlds: Vec<World>,
    pub(crate) nominal: Option<Nominal>,
    job: u64,
    spent: u16,
    budget: u16,
    pub(crate) pending: Option<Request>,
    pub(crate) fault: Option<Stop>,
    pub(crate) exact_history: bool,
}

impl<'a> Tool<'a> {
    /// Each set bit in the prior admits one possible body. The caller must
    /// assign a new job number when moving to a fresh piece.
    pub fn new(
        problem: &'a Problem,
        job: u64,
        initial: &[u8],
        prior: u8,
        budget: u16,
        mode: Mode,
    ) -> Result<Self, Error> {
        if prior == 0 || (mode.privileged() && prior.count_ones() != 1) {
            return Err(Error::InvalidPrior);
        }
        if problem.score(initial)?.lost != 0 {
            return Err(Error::InvalidStock);
        }
        let worlds = Body::ALL
            .into_iter()
            .filter(|h| h.bit() & prior != 0)
            .map(|body| World {
                body,
                z: initial.to_vec(),
            })
            .collect();
        let nominal = (mode == Mode::Repeat).then(|| Nominal {
            z: initial.to_vec(),
            short: None,
        });
        Ok(Self {
            problem,
            mode,
            worlds,
            nominal,
            job,
            spent: 0,
            budget,
            pending: None,
            fault: None,
            exact_history: true,
        })
    }

    pub fn mask(&self) -> u8 {
        self.worlds.iter().fold(0, |bits, w| bits | w.body.bit())
    }
    pub(crate) fn spent(&self) -> u16 {
        self.spent
    }
    pub fn remaining(&self) -> u16 {
        self.budget - self.spent
    }
    pub fn estimate(&self, h: Body) -> Option<&[u8]> {
        self.worlds
            .iter()
            .find(|w| w.body == h)
            .map(|w| w.z.as_slice())
    }

    pub(crate) fn complete(&self) -> bool {
        !self.worlds.is_empty() && self.worlds.iter().all(|w| w.complete(self.problem))
    }

    /// Check the full proposal again at commitment. No policy score enters.
    pub fn admitted(&self, action: Action) -> bool {
        if self.problem.sample(action).is_err() || self.worlds.is_empty() {
            return false;
        }
        let Action::Cut(id, d) = action else {
            return true;
        };
        let seg = self.problem.segment(id).unwrap();
        self.worlds.iter().all(|w| {
            let footprint = seg.support(w.body);
            let floor = w.body.result(minimum(footprint, &w.z), d);
            footprint
                .iter()
                .all(|s| floor <= self.problem.bands()[s.0].hi)
        })
    }

    /// Bind a new proposal to this job and the next interaction. Callers must
    /// retain the resulting ticket when deciding whether to commit later.
    pub fn propose(&self, action: Action) -> Result<Request, Error> {
        if self.pending.is_some()
            || self.fault.is_some()
            || self.remaining() == 0
            || self.complete()
        {
            return Err(Error::OutOfSequence);
        }
        let site = self.problem.sample(action)?;
        Ok(Request {
            job: self.job,
            step: self.spent + 1,
            action,
            site,
        })
    }

    /// Commitment spends the interaction. The matching observation is still
    /// outstanding. A lost reply leaves the predicted changes in place.
    pub fn commit(&mut self, request: Request) -> Result<Request, Error> {
        let action = request.action;
        if self.propose(action)? != request {
            return Err(Error::OutOfSequence);
        }
        if !self.admitted(action) {
            return Err(Error::NotAdmitted);
        }
        for w in &mut self.worlds {
            self.problem.apply(&mut w.z, w.body, action)?;
        }
        if let Some(nominal) = &mut self.nominal {
            self.problem.apply(&mut nominal.z, Body::ALL[0], action)?;
        }
        self.spent += 1;
        self.pending = Some(request);
        Ok(request)
    }

    /// A failed observation is terminal. Exact, deterministic observations
    /// leave the uniform prior uniform on the surviving subset. Wider intervals
    /// yield only a support set.
    pub fn observe(&mut self, reading: Option<Reading>) -> Result<(), Stop> {
        if let Some(f) = self.fault {
            return Err(f);
        }
        let outcome = self.match_reply(reading);
        if let Err(f) = outcome {
            self.fault = Some(f)
        }
        outcome
    }

    fn match_reply(&mut self, reading: Option<Reading>) -> Result<(), Stop> {
        let issued = self.pending.take().ok_or(Stop::Stale)?;
        let reply = reading.ok_or(Stop::Missing)?;
        if reply.request != issued {
            return Err(Stop::Stale);
        }
        let Band { lo, hi } = reply.depth;
        if lo > hi || hi > 16 {
            return Err(Stop::InvalidReading);
        }
        self.exact_history &= lo == hi;
        let i = issued.site.0;
        if self.mode != Mode::Withheld {
            self.worlds.retain(|w| (lo..=hi).contains(&w.z[i]));
        }
        if self.worlds.is_empty() {
            return Err(Stop::Conflict);
        }
        if let Some(nominal) = &mut self.nominal {
            nominal.z[i] = nominal.z[i].clamp(lo, hi);
            nominal.short = match issued.action {
                Action::Cut(_, d) if hi < d => Some(issued.action),
                _ => None,
            };
        }
        Ok(())
    }
}
