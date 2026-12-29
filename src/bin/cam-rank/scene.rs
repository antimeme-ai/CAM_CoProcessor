//! One CAMVIEW1 scene, generated from the same executions as the audit.
use super::replay::{Stage, capture};
use super::{Product, usage};
use cam_coprocessor::fixtures::{Goal, Prefix};
use cam_coprocessor::search::{Catalogue, code};
use std::io::{self, Write};

pub(super) fn write(args: &[String]) -> io::Result<()> {
    let [goal, history, mask] = args else {
        return Err(usage());
    };
    let number = goal.parse().map_err(|_| usage())?;
    let history: u8 = history.parse().map_err(|_| usage())?;
    let mask: u8 = mask.parse().map_err(|_| usage())?;
    let p = Goal::by_id(number).ok_or_else(usage)?.problem();
    let (state, r) = Prefix::all(&p)
        .into_iter()
        .enumerate()
        .find(|(_, r)| r.history == history && r.mask == mask)
        .ok_or_else(usage)?;
    let job = (u64::from(number) * 32 + state as u64) * 100_000;
    let tool = r.observer(&p, job).unwrap();
    let cat = Catalogue::new(&tool).unwrap();
    let m = cat.openings().len();

    let mut out = Product::default();
    out.bytes.extend_from_slice(b"CAMVIEW1");
    out.ints(&[number, history.into(), mask.into(), m as u32]);
    for (_, s) in p.segments() {
        let (a, b) = s.ends();
        out.ints(&[a.0 as u32, b.0 as u32]);
    }
    out.bytes.extend(p.bands().iter().map(|b| b.lo));
    out.bytes.extend(p.bands().iter().map(|b| b.hi));

    let start = out.bytes.len();
    let mut initial = Vec::new();
    let mut surfaces = Vec::new();
    let plans = std::iter::once(cat.stop()).chain((0..m).map(|i| cat.expand(i).unwrap()));
    for (i, plan) in plans.enumerate() {
        initial.clear();
        surfaces.clear();
        let id = job + 8 * (i as u64 + 1);
        let record = capture(&p, r, &plan, id, |stage, z| match stage {
            Stage::Calibrated => initial.extend_from_slice(z),
            Stage::AfterFirst | Stage::Terminal => surfaces.extend_from_slice(z),
        });
        if i == 0 {
            out.bytes.extend_from_slice(&initial);
        } else {
            assert_eq!(initial, out.bytes[start..start + initial.len()]);
        }
        out.ints(&[plan.first.map_or(0, |a| code(&p, a))]);
        out.ints(&record);
        out.bytes.extend_from_slice(&surfaces);
    }
    let mut sink = io::stdout().lock();
    sink.write_all(&out.bytes)?;
    sink.flush()
}
