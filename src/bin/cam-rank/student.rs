//! Inference only. Fixed-size four-layer scorer with no observation target.
use cam_coprocessor::search::Opening;
use std::io::{self, ErrorKind};

pub struct Student([f64; 789]);

fn invalid(msg: &'static str) -> io::Error {
    io::Error::new(ErrorKind::InvalidData, msg)
}

pub fn key(score: f64) -> io::Result<i64> {
    let value = (score * 1e8).round_ties_even();
    if !value.is_finite() || value.abs() > ((1u64 << 53) - 1) as f64 {
        return Err(invalid("nonfinite or unrepresentable score"));
    }
    Ok(value as i64)
}

fn linear<const A: usize, const B: usize>(x: &[f64; A], weights: &[f64]) -> [f64; B] {
    debug_assert_eq!(weights.len(), (A + 1) * B);
    let mut y = [0.; B];
    for (&value, w) in x.iter().zip(weights.as_chunks::<B>().0) {
        for (v, &coeff) in y.iter_mut().zip(w) {
            *v += value * coeff;
        }
    }
    for (v, &bias) in y.iter_mut().zip(&weights[A * B..]) {
        *v += bias;
    }
    y
}

impl Student {
    pub fn read(bytes: &[u8]) -> io::Result<Self> {
        if bytes.len() != 6320 || &bytes[..8] != b"CAMNET01" {
            return Err(invalid("expected a 6320-byte CAMNET01 student"));
        }
        let mut weights = [0.; 789];
        for (v, item) in weights.iter_mut().zip(bytes[8..].as_chunks::<8>().0) {
            *v = f64::from_le_bytes(*item);
            if !v.is_finite() {
                return Err(invalid("invalid student weights"));
            }
        }
        Ok(Self(weights))
    }

    pub fn score(&self, x: &[f64; 12], u: &[f64; 9]) -> f64 {
        let ctx = linear::<12, 12>(x, &self.0[..156]).map(f64::tanh);
        let mut joined = [0.; 21];
        joined[..12].copy_from_slice(&ctx);
        joined[12..].copy_from_slice(u);
        let hidden = linear::<21, 24>(&joined, &self.0[156..684]).map(f64::tanh);
        let latent = linear::<24, 4>(&hidden, &self.0[684..784]);
        linear::<4, 1>(&latent, &self.0[784..])[0]
    }

    pub fn shortlist(&self, x: &[f64; 12], offers: &[Opening]) -> io::Result<Vec<usize>> {
        let mut scored = Vec::with_capacity(offers.len());
        for (i, candidate) in offers.iter().enumerate() {
            scored.push((-key(self.score(x, &candidate.u))?, candidate.code, i));
        }
        scored.sort_unstable();
        Ok(scored.into_iter().take(2).map(|(_, _, i)| i).collect())
    }
}
