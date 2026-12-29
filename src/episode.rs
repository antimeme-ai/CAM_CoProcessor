//! Closed-loop trials. Observations pass into the tool one at a time.
//! Only the evaluator owns the actual surface and the body that made it.

use crate::{
    Action, Band, Body, Decision, Error, Mode, Problem, Purpose, Reading, Request, Score, Stop,
    Tool,
};

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Case {
    Channel,
    Elbow,
    Step,
    Island,
    Mixed,
    Twin,
    Witness,
    Tight,
    Trap,
}

impl Case {
    pub const ALL: [Self; 9] = [
        Self::Channel,
        Self::Elbow,
        Self::Step,
        Self::Island,
        Self::Mixed,
        Self::Twin,
        Self::Witness,
        Self::Tight,
        Self::Trap,
    ];

    /// These are sets of required and permitted sites. Only the resulting bands
    /// are passed to the observer. It receives no construction or action order.
    pub fn problem(self) -> Problem {
        let (w, h) = match self {
            Self::Channel => (19, 9),
            Self::Elbow => (17, 15),
            Self::Step => (17, 13),
            Self::Island => (19, 17),
            Self::Trap => (9, 9),
            _ => (17, 9),
        };
        let mut bands = vec![Band::default(); w * h];
        // Compose bands by union of required and permitted depth slices.
        let mut feature = |x: usize, y: usize, outer: usize, lo: u8, hi: u8| {
            for (i, b) in bands.iter_mut().enumerate() {
                let d2 = (i % w).abs_diff(x).pow(2) + (i / w).abs_diff(y).pow(2);
                if d2 <= outer * outer {
                    b.hi = b.hi.max(hi);
                }
                if d2 <= 1 {
                    b.lo = b.lo.max(lo);
                }
            }
        };
        match self {
            Self::Channel => {
                for x in 4..=14 {
                    feature(x, 4, 2, 6, 6)
                }
            }
            Self::Elbow => {
                for x in 4..=12 {
                    feature(x, 4, 2, 7, 8)
                }
                for y in 5..=10 {
                    feature(12, y, 2, 7, 8)
                }
            }
            Self::Step => {
                for y in 4..=8 {
                    for x in 4..=12 {
                        feature(x, y, 2, 4, 5)
                    }
                }
                for x in 7..=9 {
                    feature(x, 6, 2, 10, 10)
                }
            }
            Self::Island => {
                for x in 4..=14 {
                    for y in [4, 12] {
                        feature(x, y, 2, 6, 6)
                    }
                }
                for y in 5..12 {
                    for x in [4, 14] {
                        feature(x, y, 2, 6, 6)
                    }
                }
            }
            Self::Mixed => {
                feature(4, 4, 2, 6, 6);
                feature(12, 4, 1, 2, 2);
            }
            Self::Twin => {
                feature(4, 4, 2, 6, 6);
                feature(12, 4, 2, 0, 6);
                bands[4 * w + 14].lo = 6;
            }
            Self::Tight | Self::Witness => {
                feature(4, 4, 1, 1, 1);
                if self == Self::Witness {
                    feature(12, 4, 2, 0, 6)
                }
            }
            Self::Trap => {
                feature(3, 4, 1, 11, 11);
                feature(5, 4, 1, 0, 15);
                bands[4 * w + 4].lo = 15;
            }
        }
        Problem::new(w, h, bands).expect("well-formed experimental task")
    }
}

#[derive(Debug)]
pub struct Step {
    pub request: Request,
    pub purpose: Purpose,
    pub value: u8,
    /// Information available to the estimator after this observation.
    pub mask: u8,
    pub envelope: Option<Vec<Band>>,
    /// Evaluator-only data. Never returned to the policy as a measurement.
    pub actual: Vec<u8>,
    pub no_effect: bool,
}

#[derive(Debug)]
pub struct Episode {
    pub mode: Mode,
    pub steps: Vec<Step>,
    pub mask: u8,
    pub stop: Option<Stop>,
    pub survey: Score,
}

impl Episode {
    pub fn requested_finish(&self) -> bool {
        self.stop.is_none()
    }
    pub fn conforming(&self) -> bool {
        self.survey.remaining == 0 && self.survey.lost == 0
    }
    pub fn accepted(&self) -> bool {
        self.requested_finish() && self.conforming()
    }
    pub fn probes(&self) -> usize {
        self.steps
            .iter()
            .filter(|s| matches!(s.request.action, Action::Probe(_)))
            .count()
    }
    pub fn cuts(&self) -> usize {
        self.steps.len() - self.probes()
    }
    pub fn no_effect_cuts(&self) -> usize {
        self.steps
            .iter()
            .filter(|s| s.no_effect && matches!(s.request.action, Action::Cut(..)))
            .count()
    }
}

fn envelope(t: &Tool<'_>) -> Option<Vec<Band>> {
    let first = t.worlds.first()?;
    let mut bounds: Vec<_> = first.z.iter().map(|&v| Band { lo: v, hi: v }).collect();
    for world in t.worlds.iter().skip(1) {
        for (b, &z) in bounds.iter_mut().zip(&world.z) {
            b.lo = b.lo.min(z);
            b.hi = b.hi.max(z);
        }
    }
    Some(bounds)
}

/// Start a new blank. A prior learned on a different piece may be wrong.
pub fn run(
    p: &Problem,
    job: u64,
    actual: Body,
    prior: u8,
    budget: u16,
    mode: Mode,
) -> Result<Episode, Error> {
    if mode.privileged() && prior != actual.bit() {
        return Err(Error::InvalidPrior);
    }
    let mut z = p.blank();
    let mut t = Tool::new(p, job, &z, prior, budget, mode)?;
    let mut steps = Vec::new();
    let stop = loop {
        match t.choose()? {
            Decision::Finish => break None,
            Decision::Stop(reason) => break Some(reason),
            Decision::Take(action, purpose) => {
                let request = t.commit(t.propose(action)?)?;
                let before = z.clone();
                let value = p.apply(&mut z, actual, action)?;
                let response = t.observe(Some(Reading::exact(request, value)));
                steps.push(Step {
                    request,
                    purpose,
                    value,
                    mask: t.mask(),
                    envelope: envelope(&t),
                    actual: z.clone(),
                    no_effect: z == before,
                });
                if let Err(f) = response {
                    break Some(f);
                }
            }
        }
    };
    // Read every site once, after the last choice. There is deliberately no
    // path from this measurement back to the tool or the transferred mask.
    let mask = t.mask();
    let survey = p.score(&z)?;
    Ok(Episode {
        mode,
        steps,
        mask,
        stop,
        survey,
    })
}
