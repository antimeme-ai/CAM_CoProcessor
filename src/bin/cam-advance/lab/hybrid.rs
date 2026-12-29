//! Reproduce the fitting-only projection under a new set of future bands.
use super::{invalid, patches};
use crate::physical::MASKS;
use crate::student::{COL, Student};
use cam_coprocessor::Problem;
use std::io;

const ROW: usize = 26;
const OFFSET: usize = 12 + 8 * ROW;
const RECORD: usize = 98 + ROW;
const GEO: &[u8; OFFSET + 576 * RECORD] =
    include_bytes!("../../../../docs/results/advance/geometry.bin");

#[derive(Default)]
struct Prices {
    n: u16,
    sums: [u16; 12],
}

fn numbers(raw: &[u8]) -> [u16; 13] {
    std::array::from_fn(|i| u16::from_le_bytes([raw[2 * i], raw[2 * i + 1]]))
}

pub(super) struct Reference {
    projection: [[u16; 13]; 8],
}

impl Reference {
    pub fn new(student: &Student) -> io::Result<Self> {
        if &GEO[..8] != b"CAMGEO01"
            || GEO[8..10] != 576u16.to_le_bytes()
            || GEO[10..12] != 1532u16.to_le_bytes()
        {
            return Err(invalid());
        }
        let projection = std::array::from_fn(|k| numbers(&GEO[12 + k * ROW..]));
        for (row, weights) in student.table.iter().zip(projection) {
            if row.active() != weights.iter().any(|&v| v > 0) {
                return Err(invalid());
            }
        }
        let count = GEO[OFFSET..]
            .as_chunks::<RECORD>()
            .0
            .iter()
            .map(|row| {
                let [n, rest @ ..] = numbers(&row[98..]);
                if n == 0 || rest.iter().any(|&h| u32::from(h) > 8 * u32::from(n)) {
                    return Err(invalid());
                }
                Ok(u32::from(n))
            })
            .sum::<io::Result<u32>>()?;
        if count != 1532 {
            return Err(invalid());
        }
        Ok(Self { projection })
    }

    fn project(&self, student: &Student, prices: &Prices) -> io::Result<u8> {
        let mut winner = None;
        for (k, &[c, u @ ..]) in self.projection.iter().enumerate() {
            if !student.table[k].active() {
                continue;
            }
            let penalty = u
                .into_iter()
                .zip(prices.sums)
                .map(|(x, y)| i64::from(x) * i64::from(y))
                .sum::<i64>();
            let score = i64::from(c) * i64::from(prices.n) - penalty;
            if winner.is_none_or(|(best, _)| score > best) {
                winner = Some((score, k as u8))
            }
        }
        winner.map(|(_, k)| k).ok_or_else(invalid)
    }
}

fn nearest(x: &[u16; 98]) -> (u16, Prices) {
    let mut least = u16::MAX;
    let mut prices = Prices::default();
    for row in GEO[OFFSET..].as_chunks::<RECORD>().0 {
        // At most four required sites with demand at most 16.
        let distance = x
            .iter()
            .zip(row)
            .map(|(&a, &b)| a.abs_diff(u16::from(b)))
            .sum::<u16>();
        if distance < least {
            prices = Prices::default();
            least = distance;
        }
        if distance == least {
            let [n, cost @ ..] = numbers(&row[98..]);
            prices.n += n;
            for (p, h) in prices.sums.iter_mut().zip(cost) {
                *p += h;
            }
        }
    }
    (least, prices)
}

fn uncertainty(d: [u8; 21]) -> io::Result<Prices> {
    let mut declared = [0u16; 256];
    for (m, v) in MASKS.into_iter().zip(d) {
        if u32::from(v) > m.count_ones() {
            return Err(invalid());
        }
        declared[usize::from(m)] = u16::from(v);
    }
    let loss = |m: u8| {
        let known = (0..8)
            .map(|i| 1u8 << i)
            .filter(|b| b & m != 0)
            .map(|b| declared[usize::from(b)])
            .sum::<u16>();
        known
            .checked_sub(declared[usize::from(m)])
            .ok_or_else(invalid)
    };
    let mut sums = [0; 12];
    for (h, m) in sums.iter_mut().zip(COL) {
        *h = loss(m)?;
    }
    sums[0] += loss(96)?;
    Ok(Prices { n: 1, sums })
}

pub(super) struct Estimate {
    code: u8,
    parts: u8,
    distance: u16,
    prices: Prices,
    pub exact: Option<[u8; 21]>,
}

impl Estimate {
    pub fn emit(&self, bytes: &mut Vec<u8>) {
        bytes.extend([self.code, self.parts]);
        bytes.extend(self.distance.to_le_bytes());
        bytes.extend(self.prices.n.to_le_bytes());
        for v in self.prices.sums {
            bytes.extend(v.to_le_bytes())
        }
        bytes.extend(self.exact.unwrap_or([255; 21]));
    }
}

pub(super) fn predict(p: &Problem, refs: &Reference, student: &Student) -> io::Result<Estimate> {
    let patches = patches::work(p);
    let exact = match patches.as_slice() {
        [] => return Err(invalid()),
        [_] => None,
        [a, b] => Some(patches::disconnected(p, a, b)?),
        // A positive contact requires an entire connected footprint.
        // Two contacts cannot cover more than two disconnected regions.
        _ => Some([0; 21]),
    };
    let (distance, prices) = match exact {
        Some(d) => (u16::MAX, uncertainty(d)?),
        None => nearest(&patches[0].descriptor()),
    };
    Ok(Estimate {
        code: refs.project(student, &prices)?,
        parts: patches.len() as u8,
        distance,
        prices,
        exact,
    })
}
