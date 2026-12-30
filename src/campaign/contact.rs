use crate::{Action, Band, Error, Problem, SegmentId, Site};

pub type Surface = [u8; 225];

const C: Site = Site(4 * 25 + 12);
const T: Site = Site(2 * 25 + 12);
pub(super) const WEST: Site = Site(C.0 - 1);
pub(super) const X: Site = Site(C.0 - 25);

/// All runtime accounting is integral in half units, including the point fee.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
#[repr(u8)]
pub enum Price {
    Standard = 13,
    Dear = 14,
}

impl TryFrom<u8> for Price {
    type Error = Error;
    fn try_from(value: u8) -> Result<Self, Error> {
        match value {
            13 => Ok(Self::Standard),
            14 => Ok(Self::Dear),
            _ => Err(Error::InvalidTask),
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Mark {
    pub depth: u8,
    pub stroke: bool,
}
impl Mark {
    pub fn cost(self, price: Price) -> u8 {
        if self.stroke { 24 } else { price as u8 }
    }
}

/// Actions in the reduced controller. A C mark does not include either point.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
#[repr(u8)]
pub enum Port {
    C,
    West,
    North,
    T,
}

impl Port {
    pub fn site(self) -> Site {
        match self {
            Self::C => C,
            Self::West => WEST,
            Self::North => X,
            Self::T => T,
        }
    }

    pub fn stroke(self) -> bool {
        matches!(self, Self::C | Self::T)
    }
}

/// The two responses of the same axis are tied throughout the piece.
fn flank(class: u8, level: u8) -> u8 {
    let (a, b) = [(0, 1), (1, 1), (1, 2), (2, 2), (2, 3)][class as usize];
    if level == 1 { a } else { b + (level - 2) }
}

pub struct Contact {
    problem: Problem,
    c: SegmentId,
    t: SegmentId,
}

impl Default for Contact {
    fn default() -> Self {
        Self::new()
    }
}

impl Contact {
    pub fn new() -> Self {
        let mut bands = vec![Band::default(); 225];
        for center in [C, T] {
            for i in [center.0, center.0 + 1, center.0 + 25] {
                // X is south of T and north of C. Keep both allowances.
                bands[i].hi = bands[i].hi.max(2);
            }
            for i in [center.0 - 1, center.0 - 25] {
                bands[i].hi = 3;
            }
        }
        for site in [C, WEST, X] {
            bands[site.0].lo = 2;
        }
        let problem = Problem::new(25, 9, bands).expect("fixed four-piece drawing");
        let dwell = |s| {
            problem
                .segments()
                .find(|(_, p)| p.ends() == (s, s))
                .expect("interior dwell")
                .0
        };
        Self {
            c: dwell(C),
            t: dwell(T),
            problem,
        }
    }
    pub fn problem(&self) -> &Problem {
        &self.problem
    }

    pub(super) fn command(&self, port: Port) -> Action {
        match port {
            Port::C => Action::Cut(self.c, 2),
            Port::T => Action::Cut(self.t, 2),
            _ => Action::Probe(port.site()),
        }
    }

    /// Check the entire proposal on one explanation before changing stock.
    /// The observer calls this separately for every surviving explanation.
    pub fn apply(&self, z: &mut Surface, profile: u8, action: Action) -> Result<Mark, Error> {
        if profile >= 25 {
            return Err(Error::InvalidBody);
        }
        let fits = |s: &Surface| s.iter().zip(self.problem.bands()).all(|(&v, b)| v <= b.hi);
        if !fits(z) {
            return Err(Error::InvalidStock);
        }
        let (segment, level) = match action {
            Action::Probe(s) => {
                return z
                    .get(s.0)
                    .map(|&depth| Mark {
                        depth,
                        stroke: false,
                    })
                    .ok_or(Error::InvalidAction);
            }
            Action::Cut(id, q @ 0..=15) => {
                (self.problem.segment(id).ok_or(Error::InvalidAction)?, q)
            }
            _ => return Err(Error::InvalidAction),
        };
        let (Site(start), Site(end)) = segment.ends();
        if level == 0 {
            return Ok(Mark {
                depth: z[end],
                stroke: false,
            });
        }
        let step = if end - start < 25 { 1 } else { 25 };
        let west = flank(profile / 5, level);
        let north = flank(profile % 5, level);
        let mut proposed = *z;
        for i in (start..=end).step_by(step) {
            for (j, d) in [
                (i, level),
                (i + 1, level),
                (i + 25, level),
                (i - 1, west),
                (i - 25, north),
            ] {
                proposed[j] = proposed[j].max(d);
            }
        }
        if !fits(&proposed) {
            return Err(Error::NotAdmitted);
        }
        *z = proposed;
        Ok(Mark {
            depth: z[end],
            stroke: true,
        })
    }
}
