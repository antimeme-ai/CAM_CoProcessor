//! What can one piece teach the tool about the next? All actions here are
//! abstract operations in the finite simulator.
mod expiry;
mod pairs;
mod records;
mod study;
mod table;
#[cfg(test)]
mod tests;

use cam_coprocessor::fixtures::{Goal, Prefix};
use cam_coprocessor::life::{Contract, Trial, execute, observer, witness};
use cam_coprocessor::search::{Catalogue, Outcome};
use cam_coprocessor::{Body, Problem, SegmentId, Site};
use std::io::{self, Write};
use std::path::Path;
use std::process::ExitCode;

const HELP: &str = "cam-life demo
cam-life trace A B BODY
cam-life swap GOAL HISTORY OLD NEW
cam-life layout  (binary grid data on stdout)
cam-life small DIRECTORY
cam-life study DIRECTORY
Goals 1–1620. Bodies 1–8. Histories 0 blank, 1 dwell 5, 2 dwell 7.
Use a new directory. Set CAM_THREADS to change parallelism. Offline only.";

fn usage() -> io::Error {
    io::Error::new(io::ErrorKind::InvalidInput, HELP)
}

fn goal(s: &str) -> io::Result<Goal> {
    s.parse().ok().and_then(Goal::by_id).ok_or_else(usage)
}
fn body(s: &str) -> io::Result<Body> {
    s.parse::<usize>()
        .ok()
        .and_then(|i| i.checked_sub(1))
        .and_then(|i| Body::ALL.get(i).copied())
        .ok_or_else(usage)
}

fn describe(p: &Problem, code: u32) -> String {
    let w = p.dimensions().0;
    let xy = |Site(i): Site| format!("({},{})", i % w, i / w);
    if code == 0 {
        return "stop".to_string();
    }
    let id = code as usize - 1;
    if id < p.bands().len() {
        return format!("probe {}", xy(Site(id)));
    }
    let raw = id - p.bands().len();
    let n = p.segments().len();
    let (a, b) = p.segment(SegmentId(raw % n)).unwrap().ends();
    let d = 1 + raw / n;
    if a == b {
        format!("dwell {} at {d}", xy(a))
    } else {
        format!("sweep {} to {} at {d}", xy(a), xy(b))
    }
}

fn show(out: &mut impl Write, goal: Goal, prior: u8, t: Trial) -> io::Result<()> {
    let p = goal.problem();
    writeln!(out, "goal {}  prior {prior}", goal.number)?;
    for s in 0..usize::from(t.steps) {
        writeln!(
            out,
            "  {} -> {}  mask {}",
            describe(&p, t.codes[s]),
            t.readings[s],
            t.masks[s]
        )?;
    }
    writeln!(
        out,
        "  declared {}  survey {}  W {}  V {}  O {}  first loss {}  conflict {}",
        t.declared,
        t.outcome().passes == 1,
        t.score.remaining,
        t.score.lost,
        t.score.optional,
        t.first_loss,
        t.conflict
    )
}

fn demo(out: &mut impl Write) -> io::Result<()> {
    writeln!(
        out,
        "A\tB\tD_A\tP_A\tD_B\tP_B\tW\tI\tO\tprobes\topening on A"
    )?;
    for (a, b) in [(901, 902), (901, 912), (901, 1102), (1221, 901)] {
        let p = Goal::by_id(a).unwrap().problem();
        let q = Goal::by_id(b).unwrap().problem();
        let (first, second) = pairs::planned(&p, &q);
        let mut x = Outcome::default();
        let mut y = Outcome::default();
        for t in first {
            x.add(t.outcome());
        }
        for t in second {
            y.add(t.outcome());
        }
        writeln!(
            out,
            "{a}\t{b}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            x.declarations,
            x.passes,
            y.declarations,
            y.passes,
            x.remaining + y.remaining,
            x.interactions + y.interactions,
            x.optional + y.optional,
            x.probes + y.probes,
            describe(&p, first[0].codes[0])
        )?;
    }
    Ok(())
}

fn swap(out: &mut impl Write, g: Goal, h: u8, old: Body, current: Body) -> io::Result<()> {
    let prior_goal = Goal::by_id(1).unwrap();
    let diagnosis = witness(&prior_goal.problem(), 1, old, 5).unwrap();
    writeln!(out, "Previous piece")?;
    show(out, prior_goal, 255, diagnosis)?;
    let p = g.problem();
    let groups = Prefix::all(&p);
    for contract in Contract::ALL {
        let prior = contract.prior(diagnosis.mask);
        let t = execute(&p, 2, h, prior, current, |mask| {
            let start = groups
                .iter()
                .find(|r| r.history == h && r.mask & mask == mask)
                .unwrap();
            let tool = observer(&p, *start, mask, 2).unwrap();
            Catalogue::new(&tool).unwrap().best()
        })
        .unwrap();
        writeln!(out, "\n{contract:?}")?;
        show(out, g, prior, t)?;
    }
    Ok(())
}

/// Native fixture data for the offline viewer. See PAIR_VIEW_PLAN.md.
fn layout(out: &mut impl Write) -> io::Result<()> {
    let mut buffer = Vec::with_capacity(8 + 685 * 4 + 720 * 450);
    buffer.extend_from_slice(b"CAMGRID1");
    for number in 901..=1620 {
        let p = Goal::by_id(number).unwrap().problem();
        if number == 901 {
            for (_, segment) in p.segments() {
                let (a, b) = segment.ends();
                for site in [a, b] {
                    buffer.extend_from_slice(&(site.0 as u16).to_le_bytes());
                }
            }
        }
        buffer.extend(p.bands().iter().map(|b| b.lo));
        buffer.extend(p.bands().iter().map(|b| b.hi));
    }
    out.write_all(&buffer)
}

fn run() -> io::Result<()> {
    let raw: Vec<_> = std::env::args_os().skip(1).collect();
    if let [s, dir] = raw.as_slice()
        && (s == "small" || s == "study")
    {
        return study::run(Path::new(dir), s == "small");
    }
    let args = raw
        .into_iter()
        .map(|arg| arg.into_string().map_err(|_| usage()))
        .collect::<io::Result<Vec<_>>>()?;
    let out = &mut io::stdout().lock();
    match args.as_slice() {
        [s] if s == "--help" => writeln!(out, "{HELP}"),
        [s] if s == "demo" => demo(out),
        [s] if s == "layout" => layout(out),
        [s, a, b, c] if s == "trace" => {
            let (a, b, body) = (goal(a)?, goal(b)?, body(c)?);
            let (first, second) = pairs::planned(&a.problem(), &b.problem());
            let i = body.bit().trailing_zeros() as usize;
            show(out, a, 255, first[i])?;
            show(out, b, first[i].mask, second[i])
        }
        [s, g, h, a, b] if s == "swap" => {
            let history = h.parse::<u8>().ok().filter(|&v| v <= 2).ok_or_else(usage)?;
            swap(out, goal(g)?, history, body(a)?, body(b)?)
        }
        _ => Err(usage()),
    }
}

fn main() -> ExitCode {
    if let Err(e) = run() {
        eprintln!("{e}");
        ExitCode::FAILURE
    } else {
        ExitCode::SUCCESS
    }
}
