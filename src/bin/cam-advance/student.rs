//! Only a band map enters the encoder. Only a three-bit code leaves it.
use crate::goals::Grid;
use crate::physical::MASKS;
use cam_coprocessor::search::Outcome;
use std::fs::File;
use std::io::{self, Read};
use std::path::Path;

const WIDTH: usize = 32;
const FEATURES: usize = 900;
const CODES: usize = 8;
pub(super) const COL: [u8; 12] = [6, 12, 17, 34, 68, 102, 136, 192, 196, 204, 238, 255];
const PARAMETERS: usize = (FEATURES + 1) * WIDTH + (WIDTH + 1) * CODES;
const FIXED: usize = 8 + 4 * (9 + CODES * 13);

fn invalid() -> io::Error {
    io::Error::new(
        io::ErrorKind::InvalidData,
        "invalid forecast, bands or student",
    )
}

#[derive(Clone, Copy, Default)]
pub struct Row {
    n: u32,
    sums: [u32; 12],
}

impl Row {
    pub fn active(&self) -> bool {
        self.n != 0
    }

    pub fn future(&self) -> ([Outcome; 256], u32) {
        let scale = self.n * 2;
        let mut future = [Outcome::default(); 256];
        for m in MASKS {
            let cost = match m {
                6 | 96 => self.sums[0],
                _ if m.is_power_of_two() => 0,
                _ => 2 * self.sums[COL.iter().position(|&s| s == m).expect("known support")],
            };
            future[usize::from(m)].declarations = scale * m.count_ones() - cost;
        }
        (future, scale)
    }
}

pub struct Student {
    pub table: [Row; CODES],
    parameters: Vec<f64>,
    fallback: usize,
}

impl Student {
    pub fn failed(&self) -> bool {
        self.parameters.is_empty()
    }

    pub fn read(path: &Path) -> io::Result<Self> {
        let mut bytes = Vec::new();
        File::open(path)?
            .take((FIXED + 8 * PARAMETERS + 1) as u64)
            .read_to_end(&mut bytes)?;
        Self::decode(&bytes)
    }

    pub(super) fn decode(bytes: &[u8]) -> io::Result<Self> {
        if bytes.len() < FIXED || &bytes[..8] != b"CAMADV01" {
            return Err(invalid());
        }
        let mut fixed = bytes[8..FIXED]
            .as_chunks::<4>()
            .0
            .iter()
            .map(|p| u32::from_le_bytes(*p));
        if !fixed.by_ref().take(7).eq([25, 9, 16, 900, 32, 8, 12]) {
            return Err(invalid());
        }
        let failed = fixed.next().unwrap();
        let fallback = fixed.next().unwrap() as usize;
        let mut table = [Row::default(); CODES];
        for r in &mut table {
            r.n = fixed.next().unwrap();
            if r.n > 1_000_000 {
                return Err(invalid());
            }
            for (slot, m) in r.sums.iter_mut().zip(COL) {
                let max = if m == 6 { 4 } else { m.count_ones() };
                *slot = fixed.next().unwrap();
                if *slot > max * r.n {
                    return Err(invalid());
                }
            }
        }
        if fallback >= CODES
            || !table[fallback].active()
            || failed > 1
            || bytes.len() != FIXED + if failed == 1 { 0 } else { PARAMETERS * 8 }
        {
            return Err(invalid());
        }
        let parameters = bytes[FIXED..]
            .as_chunks::<8>()
            .0
            .iter()
            .map(|w| f64::from_le_bytes(*w))
            .collect::<Vec<_>>();
        if parameters.iter().any(|w| !w.is_finite()) {
            return Err(invalid());
        }
        Ok(Self {
            table,
            parameters,
            fallback,
        })
    }

    pub fn message(&self, bands: &Grid) -> io::Result<usize> {
        if bands.iter().any(|b| b.hi > 16 || b.lo > b.hi) {
            return Err(invalid());
        }
        if self.failed() {
            return Ok(self.fallback);
        }
        let mut h = [0_f64; WIDTH];
        let (w, params) = self.parameters.split_at(FEATURES * WIDTH);
        let x = bands.iter().flat_map(|b| {
            [
                f64::from(b.lo) / 16.,
                f64::from(b.hi) / 16.,
                f64::from(b.lo > 0),
                f64::from(b.hi > 0),
            ]
        });
        // Do not contract these additions or reorder terms. Compare the
        // scalar evaluation with the portable student on every job.
        for (f, row) in x.zip(w.as_chunks::<WIDTH>().0.iter()) {
            for (a, b) in h.iter_mut().zip(row) {
                *a += f * b;
            }
        }
        let (bias, params) = params.split_at(WIDTH);
        for (value, b) in h.iter_mut().zip(bias) {
            let pre = *value + b;
            if !pre.is_finite() {
                return Err(invalid());
            }
            *value = pre.tanh();
        }
        let (head, offset) = params.split_at(WIDTH * CODES);
        let mut scores = [0_f64; CODES];
        for (f, row) in h.into_iter().zip(head.as_chunks::<CODES>().0.iter()) {
            for (a, b) in scores.iter_mut().zip(row) {
                *a += f * b;
            }
        }
        let mut best = None;
        for (i, (a, b)) in scores.into_iter().zip(offset).enumerate() {
            let v = a + b;
            if !(-2147483648_f64..2147483648_f64).contains(&v) {
                return Err(invalid());
            }
            let key = (v * 4294967296.).round_ties_even() as i64;
            if self.table[i].active() && best.is_none_or(|(k, _)| key > k) {
                best = Some((key, i));
            }
        }
        best.map(|(_, i)| i).ok_or_else(invalid)
    }
}
