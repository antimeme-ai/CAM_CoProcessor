use crate::Error;

use super::Price;

pub const POLICY_LEN: usize = 285;

/// The controller has already paid for every pair in h on a distinct piece.
/// Pending counts are in west type order (2,3).
pub fn state(history: &[u8], pending: [u8; 2]) -> Result<usize, Error> {
    let d = history.len();
    let k = usize::from(pending[0]) + usize::from(pending[1]);
    if k == 0 || d > 3 || k + d > 4 || history.iter().any(|&v| v > 5) {
        return Err(Error::InvalidTask);
    }
    let mut sorted = [0; 3];
    sorted[..d].copy_from_slice(history);
    sorted[..d].sort_unstable();
    // Count earlier nondecreasing tuples of length d. Following j, there
    // are 6-j choices for one more answer, (6-j)(7-j)/2 for two.
    let mut rank = 0;
    let mut lower = 0;
    for (pos, &v) in sorted[..d].iter().enumerate() {
        for j in lower..v {
            let n = usize::from(6 - j);
            rank += match d - pos - 1 {
                0 => 1,
                1 => n,
                _ => n * (n + 1) / 2,
            };
        }
        lower = v;
    }
    let start = [0, 14, 68, 173][d] + rank * [14, 9, 5, 2][d];
    Ok(start + (k - 1) * (k + 2) / 2 + usize::from(pending[0]))
}

/// One already-priced action at each uncommitted history, including the
/// complete three-answer continuation exactly when two pieces remain.
#[derive(Clone, Debug)]
pub struct Policy([u8; POLICY_LEN]);

impl Policy {
    pub fn decode(bytes: &[u8]) -> Result<Self, Error> {
        let entries: &[u8; POLICY_LEN] = bytes.try_into().map_err(|_| Error::InvalidTask)?;
        let mut i = 0;
        for (d, count) in [1, 6, 21, 56].into_iter().enumerate() {
            for _ in 0..count {
                for k in 1..=4 - d {
                    for twos in 0..=k {
                        let code = entries[i];
                        i += 1;
                        if code == 0 {
                            continue;
                        }
                        let available = match code & 3 {
                            2 => twos > 0,
                            3 => twos < k,
                            _ => false,
                        };
                        if !available || code > 31 || (k != 2 && code > 3) {
                            return Err(Error::InvalidTask);
                        }
                    }
                }
            }
        }
        debug_assert_eq!(i, POLICY_LEN);
        Ok(Self(*entries))
    }
    pub(super) fn entry(&self, row: usize) -> u8 {
        self.0[row]
    }
    pub fn choice(&self, h: &[u8], a: [u8; 2]) -> Result<u8, Error> {
        Ok(self.0[state(h, a)?])
    }
}

/// Collection rules can depend on the *order* of three paid answers.
/// They never go through the order-free policy index.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
#[repr(u8)]
pub enum Schedule {
    Direct,
    Full,
    Productive,
    Highs,
    Sparse,
    Intermediate,
}
impl TryFrom<u8> for Schedule {
    type Error = Error;
    fn try_from(x: u8) -> Result<Self, Error> {
        [
            Self::Direct,
            Self::Full,
            Self::Productive,
            Self::Highs,
            Self::Sparse,
            Self::Intermediate,
        ]
        .get(x as usize)
        .copied()
        .ok_or(Error::InvalidTask)
    }
}

impl Schedule {
    pub(super) fn singleton(self, answered: &[u8]) -> bool {
        match self {
            Self::Highs => matches!(answered, [2 | 3, 2 | 3, 2 | 3]),
            Self::Sparse => matches!(answered, [2, 2, 1] | [2, 3, 1] | [3, 3, 1] | [2, 2, 3]),
            Self::Intermediate => matches!(answered, [2, 2, 1] | [3, 3, 1] | [2, 2, 3] | [2, 3, 3]),
            _ => false,
        }
    }

    pub(super) fn buy(self, total: usize, earlier: &[u8], price: Price) -> bool {
        match self {
            Self::Direct => false,
            Self::Full => true,
            _ if total <= 1 => false,
            _ if total <= 3 => !earlier.contains(&1),
            _ => match earlier {
                [] => true,
                [1, ..] => false,
                [_, 1, ..] if price == Price::Dear => false,
                [_, 1, 1] => false,
                _ => true,
            },
        }
    }
}

#[derive(Clone, Copy, Debug)]
pub enum Rule<'a> {
    Collect(Schedule, Price),
    Learned(&'a Policy),
}
