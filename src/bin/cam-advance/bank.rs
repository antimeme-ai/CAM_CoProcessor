//! Each row refers to a simulated job or one executed member of a policy.
use crate::goals::{Fold, Task, new_dir, tasks};
use crate::physical::{Execution, MASKS, Piece, cold, diagnostic, full, replay};
use cam_coprocessor::search::{Catalogue, Outcome, Plan, code};
use cam_coprocessor::{Body, Error, Problem, life::Trial};
use std::fs::File;
use std::io::{self, BufWriter, Write};
use std::path::Path;
use std::time::Instant;

const A: usize = 0;
const B: usize = 1;
const TRACKS: usize = 2;
const OPEN: usize = 3;
const EFFORT: usize = 4;
const TABLES: [(&str, &str); 5] = [
    (
        "a.tsv",
        "goal\tkind\tpartition\tfirst\tnext1\tnext2\tnext3\tnext4\tD\tP\tW\tI\tO\tprobes",
    ),
    (
        "b.tsv",
        "goal\tmask\tfirst\tnext1\tnext2\tnext3\tnext4\tD\tP\tW\tI\tO\tprobes",
    ),
    (
        "tracks.tsv",
        "goal\tkind\tentry\tbody\tsteps\tfirst\ty1\tm1\tlast\ty2\tm2\tmask\tD\tP\tW\tV\tO\tprobes",
    ),
    ("open.tsv", "goal\tcode\tmultiplicity\tpartition\tD"),
    (
        "effort.tsv",
        "goal\trole\tmask\tadmitted\trepresentatives\tseconds\tclasses\tpartitions\toptions",
    ),
];

type Chunk = [Vec<u8>; TABLES.len()];
const SECOND: u8 = 4;

#[derive(Clone, Copy)]
struct Job {
    task: Task,
    first: bool,
    second: bool,
}

fn select(name: &str) -> io::Result<Vec<Job>> {
    use Fold::*;
    let mut picked = Vec::new();
    for t in tasks() {
        let (first, second) = match name {
            "development" => (
                matches!(t.id, 901 | 970 | 1081 | 1221 | 8001 | 8002),
                matches!(t.id, 901 | 902 | 912 | 1102 | 2193..=2196 | 8003),
            ),
            "earlier" if t.fold == Earlier => (true, true),
            "fit" if t.fold == Fit => (t.patches == 1, true),
            "tune" if t.fold == Tune => (t.patches == 1, true),
            "compare" if t.fold == Compare => (t.patches == 1, true),
            "lowered" if t.fold == Lowered => (true, false),
            "uniform" if t.fold == Uniform => (false, true),
            "sample" if (2001..=2016).contains(&t.id) => (true, true),
            "sample" if (2197..=2212).contains(&t.id) => (false, true),
            _ => continue,
        };
        if first || second {
            picked.push(Job {
                task: t,
                first,
                second,
            });
        }
    }
    if picked.is_empty() {
        return Err(io::Error::new(io::ErrorKind::InvalidInput, "unknown bank"));
    }
    Ok(picked)
}

fn valid<T>(r: Result<T, Error>) -> io::Result<T> {
    r.map_err(|e| io::Error::other(format!("{e:?}")))
}

pub(super) fn outcome(out: &mut Vec<u8>, p: &Problem, plan: &Plan, t: Outcome) -> io::Result<()> {
    write!(out, "\t{}", plan.first.map_or(0, |a| code(p, a)))?;
    for j in 0..4 {
        let next = plan
            .branches
            .get(j)
            .and_then(|b| b.second)
            .map_or(0, |a| code(p, a));
        write!(out, "\t{next}")?;
    }
    writeln!(
        out,
        "\t{}\t{}\t{}\t{}\t{}\t{}",
        t.declarations, t.passes, t.remaining, t.interactions, t.optional, t.probes
    )
}

fn tracks(out: &mut Vec<u8>, goal: u32, kind: u8, entry: u32, exec: &Execution) -> io::Result<()> {
    for (h, t) in &exec.trials {
        track(out, goal, kind, entry, *h, t)?;
    }
    Ok(())
}

pub(super) fn track(
    out: &mut Vec<u8>,
    goal: u32,
    kind: u8,
    entry: u32,
    h: Body,
    t: &Trial,
) -> io::Result<()> {
    write!(
        out,
        "{goal}\t{kind}\t{entry}\t{}\t{}",
        1 + h.bit().trailing_zeros(),
        t.steps
    )?;
    for slot in 0..2 {
        write!(
            out,
            "\t{}\t{}\t{}",
            t.codes[slot], t.readings[slot], t.masks[slot]
        )?;
    }
    writeln!(
        out,
        "\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
        t.mask,
        u8::from(t.declared),
        t.outcome().passes,
        t.score.remaining,
        t.score.lost,
        t.score.optional,
        t.probes
    )?;
    Ok(())
}

fn first_row(
    out: &mut Chunk,
    t: Task,
    p: &Problem,
    kind: u8,
    expected: Option<u32>,
    plan: &Plan,
) -> io::Result<()> {
    let job = t.id;
    let exec = valid(replay(p, Piece::First.job(job), 255, plan))?;
    let key = valid(exec.partition())?.number();
    if expected.is_some_and(|k| k != key) || (kind <= 1 && exec.total != plan.score) {
        return Err(io::Error::other("A plan did not replay"));
    }
    write!(&mut out[A], "{job}\t{kind}\t{key}")?;
    outcome(&mut out[A], p, plan, exec.total)?;
    tracks(&mut out[TRACKS], job, kind, key, &exec)
}

fn first(out: &mut Chunk, t: Task, p: &Problem) -> io::Result<()> {
    let id = t.id;
    let a = valid(cold(p, 255, Piece::First.job(id)))?;
    let cat = valid(Catalogue::new(&a))?;
    let menu = valid(cat.cold_menu())?;
    let mut seconds = 0u64;
    let mut count = 0;
    let mut options = 0;
    for opening in &menu.starts {
        count += opening.count;
        options += opening.values.len();
        seconds += u64::from(opening.legal_seconds);
        for (partition, d) in &opening.values {
            writeln!(
                &mut out[OPEN],
                "{id}\t{}\t{}\t{}\t{d}",
                opening.code,
                opening.count,
                partition.number()
            )?;
        }
    }
    if count != cat.admitted + 1 {
        return Err(io::Error::other("lost opening"));
    }
    writeln!(
        &mut out[EFFORT],
        "{id}\t1\t255\t{}\t{}\t{seconds}\t{}\t{}\t{options}",
        cat.admitted,
        cat.openings().len(),
        menu.starts.len(),
        menu.plans.len()
    )?;
    for (part, plan) in &menu.plans {
        first_row(out, t, p, 0, Some(part.number()), plan)?;
    }
    // Carry has no continuation price. Stop and requests are already in
    // canonical order inside the menu, but partitions need not be.
    let carry = menu
        .plans
        .iter()
        .map(|(_, plan)| plan)
        .min_by_key(|plan| {
            let mut order = [0; 5];
            order[0] = plan.first.map_or(0, |a| code(p, a));
            for (slot, b) in order[1..].iter_mut().zip(&plan.branches) {
                *slot = b.second.map_or(0, |a| code(p, a));
            }
            (std::cmp::Reverse(plan.score.key()), order)
        })
        .ok_or_else(|| io::Error::other("empty menu"))?;
    first_row(out, t, p, 1, None, carry)?;
    first_row(out, t, p, 2, None, &valid(diagnostic(p, 4))?)?;
    if t.fold != Fold::Lowered {
        first_row(out, t, p, 3, None, &valid(diagnostic(p, 5))?)?;
    }
    Ok(())
}

fn second(out: &mut Chunk, id: u32, p: &Problem) -> io::Result<()> {
    let job = Piece::Second.job(id);
    for mask in MASKS {
        let b = valid(cold(p, mask, job))?;
        let cat = valid(Catalogue::new(&b))?;
        let (plan, seconds) = valid(full(&cat))?;
        let exec = valid(replay(p, job, mask, &plan))?;
        if exec.total != plan.score {
            return Err(io::Error::other("B plan did not replay"));
        }
        write!(&mut out[B], "{id}\t{mask}")?;
        outcome(&mut out[B], p, &plan, exec.total)?;
        tracks(&mut out[TRACKS], id, SECOND, u32::from(mask), &exec)?;
        writeln!(
            &mut out[EFFORT],
            "{id}\t2\t{mask}\t{}\t{}\t{seconds}\t0\t0\t0",
            cat.admitted,
            cat.openings().len()
        )?;
    }
    Ok(())
}

fn solve(job: Job) -> io::Result<Chunk> {
    let mut out = Chunk::default();
    let p = valid(Problem::new(25, 9, job.task.grid().to_vec()))?;
    if job.first {
        first(&mut out, job.task, &p)?;
    }
    if job.second {
        second(&mut out, job.task.id, &p)?;
    }
    Ok(out)
}

fn workers() -> io::Result<usize> {
    match std::env::var("CAM_THREADS") {
        Ok(value) => value
            .parse::<usize>()
            .ok()
            .filter(|n| (1..=256).contains(n))
            .ok_or_else(|| {
                io::Error::new(
                    io::ErrorKind::InvalidInput,
                    "CAM_THREADS must be 1 through 256",
                )
            }),
        Err(std::env::VarError::NotPresent) => Ok(1),
        Err(e) => Err(io::Error::new(io::ErrorKind::InvalidInput, e)),
    }
}

pub fn write(name: &str, dest: &Path) -> io::Result<()> {
    write_jobs(&select(name)?, dest, |j| j.task.id, |j| solve(*j))
}

/// Read only original bands. A goal number identifies a job and never
/// selects a catalogue fixture. Validate the entire stream before writing.
#[cfg(not(target_os = "wasi"))]
pub fn drawn(dest: &Path) -> io::Result<()> {
    use crate::goals::{Grid, SITES};
    use cam_coprocessor::Band;
    use std::io::{BufRead, Read};

    let bad = |message| io::Error::new(io::ErrorKind::InvalidInput, message);
    let mut input = io::stdin().lock();
    let mut jobs: Vec<(u32, Grid)> = Vec::new();
    let mut previous = 0;
    let mut row = [0; 4 + 2 * SITES];
    while !input.fill_buf()?.is_empty() {
        if jobs.len() == 20_000 {
            return Err(bad("too many drawings"));
        }
        input.read_exact(&mut row).map_err(|e| match e.kind() {
            io::ErrorKind::UnexpectedEof => bad("incomplete drawing"),
            _ => e,
        })?;
        let id = u32::from_le_bytes(row[..4].try_into().unwrap());
        if id <= previous {
            return Err(bad("drawing IDs must be positive and increasing"));
        }
        let bands: Grid = std::array::from_fn(|i| Band {
            lo: row[4 + 2 * i],
            hi: row[5 + 2 * i],
        });
        if bands.iter().any(|b| b.lo > b.hi || b.hi > 16) || bands.iter().all(|b| b.lo == 0) {
            return Err(bad("invalid or empty drawing bands"));
        }
        jobs.push((id, bands));
        previous = id;
    }
    if jobs.is_empty() {
        return Err(bad("no drawings"));
    }
    write_jobs(
        &jobs,
        dest,
        |j| j.0,
        |(id, bands)| {
            let p = valid(Problem::new(25, 9, bands.to_vec()))?;
            let mut out = Chunk::default();
            second(&mut out, *id, &p)?;
            Ok(out)
        },
    )
}

fn write_jobs<T: Sync>(
    jobs: &[T],
    dest: &Path,
    goal: fn(&T) -> u32,
    run: fn(&T) -> io::Result<Chunk>,
) -> io::Result<()> {
    let n = workers()?;
    new_dir(dest)?;
    let mut files = Vec::new();
    for (path, header) in TABLES {
        let mut file = BufWriter::new(File::create_new(dest.join(path))?);
        writeln!(file, "{header}")?;
        files.push(file);
    }
    let start = Instant::now();
    for chunk in jobs.chunks(n) {
        std::thread::scope(|scope| -> io::Result<()> {
            let tasks = chunk
                .iter()
                .map(|job| scope.spawn(move || run(job)))
                .collect::<Vec<_>>();
            for (handle, job) in tasks.into_iter().zip(chunk) {
                let rows = handle
                    .join()
                    .map_err(|_| io::Error::other("bank worker failed"))?
                    .map_err(|e| io::Error::other(format!("goal {}. {e}", goal(job))))?;
                for (file, block) in files.iter_mut().zip(rows) {
                    file.write_all(&block)?;
                }
            }
            Ok(())
        })?;
    }
    for f in &mut files {
        f.flush()?;
    }
    eprintln!(
        "{} goals in {:.3} s using {n} workers",
        jobs.len(),
        start.elapsed().as_secs_f64()
    );
    Ok(())
}
