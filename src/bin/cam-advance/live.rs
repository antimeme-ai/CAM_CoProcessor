//! One message, two new surfaces, one stationary simulated body.
use crate::bank::{outcome, track};
use crate::goals::{Grid, SITES, Task};
use crate::physical::{MASKS, Piece, cold, full, replay, single};
use crate::student::{Row, Student};
use cam_coprocessor::life::Trial;
use cam_coprocessor::search::{Catalogue, Frontier, Plan};
use cam_coprocessor::{Band, Body, Error, Problem};
use std::io::{self, BufRead, Read, Write};
use std::path::Path;

fn invalid() -> io::Error {
    io::Error::new(
        io::ErrorKind::InvalidInput,
        "expected a valid model, goal, band map and body 1..8",
    )
}

fn load(id: &str) -> io::Result<Task> {
    id.parse().ok().and_then(Task::new).ok_or_else(invalid)
}

pub(super) fn valid<T>(r: Result<T, Error>) -> io::Result<T> {
    r.map_err(|e| io::Error::other(format!("{e:?}")))
}

pub fn infer(path: &Path) -> io::Result<()> {
    let student = Student::read(path)?;
    let mut input = io::stdin().lock();
    let mut out = io::BufWriter::new(io::stdout().lock());
    let mut bytes = [0; 2 * SITES];
    let mut any = false;
    while !input.fill_buf()?.is_empty() {
        input.read_exact(&mut bytes)?;
        let bands: Grid = std::array::from_fn(|i| Band {
            lo: bytes[i * 2],
            hi: bytes[i * 2 + 1],
        });
        writeln!(out, "{}", student.message(&bands)?)?;
        any = true;
    }
    if !any {
        return Err(invalid());
    }
    out.flush()
}

pub(super) fn alternatives(p: &Problem, job: u64) -> io::Result<Frontier> {
    let prior = valid(cold(p, 255, job))?;
    let frontier = valid(Catalogue::new(&prior))?.frontier();
    if frontier.masks().iter().any(|m| !MASKS.contains(m)) {
        return Err(invalid());
    }
    Ok(frontier)
}

pub(super) fn select(frontier: &Frontier, row: Row) -> Plan {
    let (price, scale) = row.future();
    frontier.select(&price, scale).0
}

/// Audit each possible code without solving a single B.
pub fn plans(path: &Path) -> io::Result<()> {
    let s = Student::read(path)?;
    let mut out = io::BufWriter::new(io::stdout().lock());
    writeln!(
        out,
        "goal\tmessage\tpartition\tfirst\tnext1\tnext2\tnext3\tnext4\tD\tP\tW\tI\tO\tprobes"
    )?;
    for line in io::stdin().lock().lines() {
        let a = load(line?.trim())?;
        let p = valid(Problem::new(25, 9, a.grid().to_vec()))?;
        let job = Piece::First.job(a.id);
        let frontier = alternatives(&p, job)?;
        for (code, r) in s.table.iter().enumerate().filter(|(_, r)| r.active()) {
            let plan = select(&frontier, *r);
            let actual = valid(replay(&p, job, 255, &plan))?;
            if actual.total != plan.score {
                return Err(invalid());
            }
            let part = valid(actual.partition())?.number();
            write!(out, "{}\t{code}\t{part}", a.id)?;
            let mut row = Vec::new();
            outcome(&mut row, &p, &plan, actual.total)?;
            out.write_all(&row)?;
        }
    }
    out.flush()
}

fn explain(out: &mut impl Write, letter: char, id: u32, start: u8, t: &Trial) -> io::Result<()> {
    writeln!(
        out,
        "{letter} {id} starts on fresh stock with mask {start}."
    )?;
    for i in 0..usize::from(t.steps) {
        writeln!(
            out,
            "  {}. Request {} returned {}. Surviving mask {}.",
            i + 1,
            t.codes[i],
            t.readings[i],
            t.masks[i]
        )?;
    }
    let status = if t.declared {
        "Accepted"
    } else if t.score.remaining == 0 {
        "Survey passes. No declaration"
    } else {
        "Unfinished"
    };
    writeln!(
        out,
        "  {status}. Work left {}. Protected loss {}.",
        t.score.remaining, t.score.lost
    )
}

pub fn pair(path: &Path, a: &str, b: &str, body: &str, demo: bool) -> io::Result<()> {
    let model = Student::read(path)?;
    let a = load(a)?;
    let b = load(b)?;
    let h = body
        .parse::<usize>()
        .ok()
        .and_then(|n| n.checked_sub(1))
        .and_then(|i| Body::ALL.get(i).copied())
        .ok_or_else(invalid)?;
    let message = model.message(&b.grid())?;
    // The full B requirements stop here. Neither the A planner nor the
    // observer takes the actual simulated body as input.
    let p = valid(Problem::new(25, 9, a.grid().to_vec()))?;
    let first = Piece::First.job(a.id);
    let plan = select(&alternatives(&p, first)?, model.table[message]);
    let x = valid(single(&p, first, 255, h, &plan))?;

    // Reveal B with its own budget. Only the earned support crosses over.
    let q = valid(Problem::new(25, 9, b.grid().to_vec()))?;
    let second = Piece::Second.job(b.id);
    let prior = valid(cold(&q, x.mask, second))?;
    let cat = valid(Catalogue::new(&prior))?;
    let (last, _) = valid(full(&cat))?;
    let y = valid(single(&q, second, x.mask, h, &last))?;

    let mut out = io::stdout().lock();
    if demo {
        if model.failed() {
            writeln!(
                out,
                "Fixed fallback. The selected student failed during fitting."
            )?;
        }
        writeln!(
            out,
            "Offline simulation. Body {body} stays fixed. Advance message {message:03b}."
        )?;
        explain(&mut out, 'A', a.id, 255, &x)?;
        explain(&mut out, 'B', b.id, x.mask, &y)?;
        return writeln!(
            out,
            "{} of 2 pieces accepted.",
            u8::from(x.declared) + u8::from(y.declared)
        );
    }
    // Determine the partition number for comparison only after both jobs.
    let audit = valid(replay(&p, first, 255, &plan))?;
    let part = valid(audit.partition())?.number();
    let mut buffer = Vec::new();
    writeln!(
        out,
        "message\tgoal\tkind\tentry\tbody\tsteps\tfirst\ty1\tm1\tlast\ty2\tm2\tmask\tD\tP\tW\tV\tO\tprobes"
    )?;
    write!(buffer, "{message}\t")?;
    track(&mut buffer, a.id, 0, part, h, &x)?;
    write!(buffer, "{message}\t")?;
    track(&mut buffer, b.id, 4, u32::from(x.mask), h, &y)?;
    out.write_all(&buffer)
}
