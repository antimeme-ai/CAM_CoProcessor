//! Two-intervention goals and the paid history on each new piece.

use crate::{Action, Band, Body, Error, Mode, Problem, Reading, Site, Tool};
use std::collections::BTreeMap;

const WIDTH: usize = 25;
const HEIGHT: usize = 9;
const TARGETS: [u8; 9] = [3, 5, 6, 7, 8, 10, 12, 14, 15];

/// Families 1–5 are for fitting. The same numbering continues through family 9.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Goal {
    pub number: u32,
    pub family: u8,
    pub t: u8,
    pub e: u8,
    pub s: u8,
    /// Absent, center at t, right tip at t, center at 1, tight cross.
    pub b: u8,
}

impl Goal {
    pub fn by_id(number: u32) -> Option<Self> {
        if !(1..=1620).contains(&number) {
            return None;
        }
        let i = number - 1;
        Some(Self {
            number,
            family: (i / 180 + 1) as u8,
            t: TARGETS[(i / 20 % 9) as usize],
            e: (i / 10 % 2) as u8,
            s: (i / 5 % 2 * 2) as u8,
            b: (i % 5) as u8,
        })
    }

    /// Use a descriptor returned by by_id without changing its parameters.
    pub fn problem(&self) -> Problem {
        let mut bands = vec![Band::default(); WIDTH * HEIGHT];
        let end = 12 + usize::from(self.s);
        let b_radius_squared = if self.b == 4 { 1 } else { 4 };
        for (i, band) in bands.iter_mut().enumerate() {
            let (x, y) = (i % WIDTH, i / WIDTH);
            let d2 = |cx| x.abs_diff(cx).pow(2) + y.abs_diff(4).pow(2);
            if d2(4) <= 4 {
                band.hi = 7;
            } else if d2(x.clamp(12, end)) <= 4 {
                band.hi = self.t + self.e;
                let center = (x, y) == (12, 4);
                let right = (x, y) == (end + 2, 4);
                let full = match self.family {
                    1 | 7 => center,
                    2 => right,
                    3 => d2(12) <= 1,
                    4 | 6 => (x, y) == (10, 4) || right,
                    5 => d2(12) <= 4,
                    8 => matches!((x, y), (11, 3) | (13, 5)),
                    9 => (x, y) == (12, 2) || center || right,
                    _ => unreachable!(),
                };
                if full {
                    band.lo = self.t;
                } else if (self.family == 6 && center) || (self.family == 7 && (x, y) == (11, 4)) {
                    band.lo = 1;
                }
            } else if self.b != 0 && d2(20) <= b_radius_squared {
                band.hi = self.t + self.e;
                band.lo = match self.b {
                    1 if (x, y) == (20, 4) => self.t,
                    2 if (x, y) == (22, 4) => self.t,
                    3 if (x, y) == (20, 4) => 1,
                    4 => self.t,
                    _ => 0,
                };
            }
        }
        Problem::new(WIDTH, HEIGHT, bands).expect("well-formed intervention goal")
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Prefix {
    pub history: u8,
    pub mask: u8,
    /// Zero-padded. The history determines the number of observations.
    pub readings: [u8; 2],
}

fn actions(p: &Problem, history: u8) -> Vec<Action> {
    if history == 0 {
        return Vec::new();
    }
    let center = Site(4 * WIDTH + 4);
    let (id, _) = p
        .segments()
        .find(|(_, s)| s.ends() == (center, center))
        .expect("witness dwell");
    let depth = match history {
        1 | 3 => 5,
        2 | 4 => 7,
        _ => unreachable!(),
    };
    let cut = Action::Cut(id, depth);
    if history >= 3 {
        vec![cut, Action::Probe(Site(2 * WIDTH + 4))]
    } else {
        vec![cut]
    }
}

impl Prefix {
    /// Run all forty physical starts on a Goal problem. A history groups only identical observations.
    pub fn all(p: &Problem) -> Vec<Self> {
        let mut groups = BTreeMap::new();
        for history in 0..=4 {
            let steps = actions(p, history);
            for h in Body::ALL {
                let mut z = p.blank();
                let mut readings = [0; 2];
                for (value, &action) in readings.iter_mut().zip(&steps) {
                    *value = p.apply(&mut z, h, action).expect("calibration action");
                }
                *groups.entry((history, readings)).or_insert(0) |= h.bit();
            }
        }
        groups
            .into_iter()
            .map(|((history, readings), mask)| Self {
                history,
                mask,
                readings,
            })
            .collect()
    }

    /// Recover the actions for a generated prefix and its Goal problem.
    pub fn calibration(&self, p: &Problem) -> Vec<(Action, u8)> {
        actions(p, self.history)
            .into_iter()
            .zip(self.readings)
            .collect()
    }

    /// Replay the prefix from the full prior with a new ticket sequence.
    pub fn observer<'a>(&self, p: &'a Problem, job: u64) -> Result<Tool<'a>, Error> {
        if p.dimensions() != (WIDTH, HEIGHT) {
            return Err(Error::InvalidTask);
        }
        if self.history > 4
            || self.history == 0 && self.readings[0] != 0
            || self.history < 3 && self.readings[1] != 0
        {
            return Err(Error::InvalidPrior);
        }
        let steps = self.calibration(p);
        let mut tool = Tool::new(
            p,
            job,
            &p.blank(),
            u8::MAX,
            2 + steps.len() as u16,
            Mode::Dual,
        )?;
        for (action, y) in steps {
            let ticket = tool.commit(tool.propose(action)?)?;
            tool.observe(Some(Reading::exact(ticket, y)))
                .map_err(|_| Error::InvalidPrior)?;
        }
        if tool.mask() != self.mask {
            return Err(Error::InvalidPrior);
        }
        Ok(tool)
    }
}
