//! Offline generation, exhaustive audit and closed-loop trials of fitted scores.
//! See docs/INTERVENTION_PLAN.md §7 for the binary records.
mod replay;
mod scene;
mod student;
#[cfg(test)]
mod tests;

use cam_coprocessor::fixtures::{Goal, Prefix};
use cam_coprocessor::search::{Catalogue, Plan, code};
use replay::verify;
use std::io::{self, ErrorKind, Write};
use std::time::Instant;
use student::Student;

const HELP: &str = "cam-rank teach|offer|audit|play|full small|fit|test [STUDENT]
cam-rank scene GOAL HISTORY MASK
Write a binary experiment stream to stdout. Only play requires a student.
scene writes the grids and verified alternatives for one observed group.
teach is limited to training goals. small uses fitting goals 1–12.
Set CAM_THREADS=1 to run serially. All experiments are offline.";

#[derive(Clone, Copy, PartialEq, Eq)]
#[repr(u32)]
enum Mode {
    Teach = 1,
    Offer,
    Audit,
    Play,
    Full,
}

#[derive(Default)]
struct Product {
    bytes: Vec<u8>,
    ns: [u64; 6],
}

impl Product {
    fn ints(&mut self, values: &[u32]) {
        for v in values {
            self.bytes.extend_from_slice(&v.to_le_bytes());
        }
    }
    fn reals(&mut self, values: &[f64]) {
        for v in values {
            self.bytes.extend_from_slice(&v.to_le_bytes());
        }
    }
    fn measure(&mut self, phase: usize, start: &mut Instant) {
        let now = Instant::now();
        self.ns[phase] += now.duration_since(*start).as_nanos() as u64;
        *start = now;
    }
}

struct Selection {
    plan: Plan,
    branches: u32,
    work: u32,
}

/// Only the caller's selected candidates get a continuation search.
fn select(cat: &Catalogue<'_, '_>, indices: &[usize]) -> Selection {
    let mut plan = cat.stop();
    let mut best_code = 0;
    let (mut branches, mut work) = (0, 0);
    for &i in indices {
        let proposal = cat.expand(i).unwrap();
        let k = cat.openings()[i].code;
        branches += proposal.branches.len() as u32;
        work += proposal.legal_seconds;
        if proposal.score.key() > plan.score.key()
            || (proposal.score.key() == plan.score.key() && k < best_code)
        {
            plan = proposal;
            best_code = k;
        }
    }
    Selection {
        plan,
        branches,
        work,
    }
}

fn public(out: &mut Product, cat: &Catalogue<'_, '_>) {
    out.reals(&cat.x);
    for row in cat.openings() {
        out.ints(&[row.code]);
        out.ints(&row.rank);
        out.reals(&row.u);
    }
}

fn one(number: u32, mode: Mode, net: Option<&Student>) -> io::Result<Product> {
    let mut out = Product::default();
    let mut start = Instant::now();
    let p = Goal::by_id(number).unwrap().problem();
    let roots = Prefix::all(&p);
    assert_eq!(roots.len(), 22);
    for (state, r) in roots.into_iter().enumerate() {
        let job = (u64::from(number) * 32 + state as u64) * 100_000;
        let tool = r.observer(&p, job).unwrap();
        out.measure(0, &mut start);
        let cat = Catalogue::new(&tool).unwrap();
        let m = cat.openings().len();
        out.measure(1, &mut start);
        out.ints(&[number, r.history.into(), r.mask.into(), m as u32]);
        let job = job + 8;
        match mode {
            Mode::Offer => public(&mut out, &cat),
            Mode::Teach => {
                public(&mut out, &cat);
                out.measure(5, &mut start);
                for i in 0..m {
                    let plan = cat.expand(i).unwrap();
                    out.ints(&[plan.score.declarations, plan.branches.len() as u32]);
                }
                out.measure(3, &mut start);
                for row in cat.openings() {
                    for b in &row.branches {
                        out.ints(&[b.reading.into(), b.mask.count_ones()]);
                        out.reals(&b.x);
                    }
                }
            }
            Mode::Audit => {
                public(&mut out, &cat);
                let stop = cat.stop().score;
                out.ints(&[stop.remaining, stop.optional, cat.admitted]);
                out.measure(5, &mut start);
                out.ints(&cat.challengers());
                out.measure(2, &mut start);
                for i in 0..m {
                    let plan = cat.expand(i).unwrap();
                    out.measure(3, &mut start);
                    let record = verify(&p, r, &plan, job + i as u64 * 8);
                    out.measure(4, &mut start);
                    out.ints(&record);
                    out.measure(5, &mut start);
                }
            }
            Mode::Play | Mode::Full => {
                let mut codes = [0, 0];
                let indices = if mode == Mode::Play {
                    let list = net.unwrap().shortlist(&cat.x, cat.openings())?;
                    for (dst, &idx) in codes.iter_mut().zip(&list) {
                        *dst = cat.openings()[idx].code;
                    }
                    list
                } else {
                    (0..m).collect()
                };
                out.measure(2, &mut start);
                let chosen = select(&cat, &indices);
                out.measure(3, &mut start);
                let rec = verify(&p, r, &chosen.plan, job);
                out.measure(4, &mut start);
                let winner = chosen.plan.first.map_or(0, |a| code(&p, a));
                out.ints(&codes);
                out.ints(&[winner, chosen.branches, chosen.work]);
                out.ints(&rec);
            }
        }
        out.measure(5, &mut start);
    }
    Ok(out)
}

fn usage() -> io::Error {
    io::Error::new(ErrorKind::InvalidInput, HELP)
}

fn main() -> io::Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if args == ["--help"] {
        println!("{HELP}");
        return Ok(());
    }
    if args.len() < 2 {
        return Err(usage());
    }
    let mode = match args[0].as_str() {
        "scene" => return scene::write(&args[1..]),
        "teach" => Mode::Teach,
        "offer" => Mode::Offer,
        "audit" => Mode::Audit,
        "play" => Mode::Play,
        "full" => Mode::Full,
        _ => return Err(usage()),
    };
    let (fold, goals) = match args[1].as_str() {
        "small" => (1, 1u32..=12),
        "fit" => (2, 1..=900),
        "test" if mode != Mode::Teach => (3, 901..=1620),
        _ => return Err(usage()),
    };
    if args.len() != 2 + usize::from(mode == Mode::Play) {
        return Err(usage());
    }
    let net = if mode == Mode::Play {
        Some(Student::read(&std::fs::read(&args[2])?)?)
    } else {
        None
    };
    let threads = std::env::var("CAM_THREADS")
        .unwrap_or_else(|_| "8".into())
        .parse::<usize>()
        .ok()
        .filter(|n| (1..=64).contains(n))
        .ok_or_else(usage)?;
    let goals: Vec<_> = goals.collect();
    let elapsed = Instant::now();
    let mut totals = [0u64; 6];
    let mut out = io::BufWriter::new(io::stdout().lock());
    out.write_all(b"CAMRANK1")?;
    for k in [mode as u32, fold, goals.len() as u32 * 22] {
        out.write_all(&k.to_le_bytes())?;
    }
    let student = net.as_ref();
    for block in goals.chunks(threads) {
        std::thread::scope(|scope| -> io::Result<()> {
            let jobs: Vec<_> = block
                .iter()
                .map(|&g| scope.spawn(move || one(g, mode, student)))
                .collect();
            for handle in jobs {
                let product = handle.join().expect("trial worker")?;
                for (v, c) in totals.iter_mut().zip(product.ns) {
                    *v += c;
                }
                out.write_all(&product.bytes)?;
            }
            Ok(())
        })?;
    }
    out.flush()?;
    eprintln!(
        "{} {}   goals={} threads={} wall_s={:.6}   cumulative worker seconds",
        args[0],
        args[1],
        goals.len(),
        threads,
        elapsed.elapsed().as_secs_f64()
    );
    for (name, t) in ["setup", "openings", "rank", "search", "verify", "encode"]
        .into_iter()
        .zip(totals)
    {
        eprint!("  {name}={:.6}", t as f64 / 1e9);
    }
    eprintln!();
    Ok(())
}
