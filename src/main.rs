mod replay;

use std::io::{self, Write};

use cam_coprocessor::{Action, Body, Case, Episode, Mode, Problem, Purpose, Site, run};

const HELP: &str = "cam [demo | bench | memory | replay | trace TASK BODY POLICY BUDGET]

All experiments use abstract grid units. No machine connection.
  demo     two identical starts, then a change of body
  bench    all tasks × bodies × policies × four budgets, as TSV
  memory   transfer across fresh blanks, including a silent swap, as TSV
  replay   write a self-contained HTML replay to standard output
  trace    print a specific episode, e.g. cam trace 6 1 5 3

Tasks   1 Channel   2 Elbow   3 Step   4 Island   5 Mixed
        6 Twin      7 Witness 8 Tight  9 Trap
Bodies  1–4 radius one, 5–8 radius two. Within each set, (gain,loss)
        = (3,0), (3,1), (2,0), (2,1) with denominator three.
Policy  1 Withheld  2 Repeat  3 Passive  4 Rate  5 Dual
        6 Known     7 Prepared
Budget  Number of interventions. One final survey is counted separately.";

fn outcome(e: &Episode) -> String {
    e.stop
        .map_or_else(|| "Finish".to_owned(), |s| format!("{s:?}"))
}

fn describe(p: &Problem, a: Action) -> String {
    let w = p.dimensions().0;
    let xy = |Site(i): Site| format!("({},{})", i % w, i / w);
    match a {
        Action::Probe(s) => format!("probe {}", xy(s)),
        Action::Cut(id, d) => {
            let (a, b) = p.segment(id).unwrap().ends();
            format!("cut {} to {} at {d}", xy(a), xy(b))
        }
    }
}

fn print_trace(out: &mut impl Write, p: &Problem, e: &Episode) -> io::Result<()> {
    for s in &e.steps {
        let request = s.request;
        writeln!(
            out,
            "  {}  {:10} {} -> {}    {} possible bodies",
            request.step,
            format!("{:?}", s.purpose),
            describe(p, request.action),
            if e.mode == Mode::Withheld {
                format!("withheld (evaluator saw {})", s.value)
            } else {
                s.value.to_string()
            },
            s.mask.count_ones()
        )?;
    }
    writeln!(
        out,
        "  {}. Survey  remaining={}  lost={}  worst={}  accepted={}",
        outcome(e),
        e.survey.remaining,
        e.survey.lost,
        e.survey.worst,
        e.accepted()
    )
}

fn bench(out: &mut impl Write) -> io::Result<()> {
    writeln!(
        out,
        "task\tcase\tbody\tradius\tgain\tloss\tfeasible\tpolicy\tmode\tbudget\tcuts\tprobes\tdiagnostic\tpreparation\tno_effect\tlive\tstop\tremaining\tlost\tworst\tworst_site\toptional\tsurvey\tconforming\taccepted"
    )?;
    let mut job = 0;
    for (task, case) in Case::ALL.into_iter().enumerate() {
        let p = case.problem();
        for (index, h) in Body::ALL.into_iter().enumerate() {
            let feasible = p.reachable(&p.blank(), h).unwrap();
            for (policy, m) in Mode::ALL.into_iter().enumerate() {
                let mask = if m.privileged() { h.bit() } else { 255 };
                for k in [3, 8, 16, 32] {
                    job += 1;
                    let e = run(&p, job, h, mask, k, m).expect("in-model episode");
                    let s = e.survey;
                    let n = |kind| e.steps.iter().filter(|x| x.purpose == kind).count();
                    writeln!(
                        out,
                        concat!(
                            "{}\t{:?}\t{}\t{}\t{}\t{}\t{}\t{}\t{:?}\t{}",
                            "\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t1\t{}\t{}"
                        ),
                        task + 1,
                        case,
                        index + 1,
                        h.radius(),
                        h.gain(),
                        h.loss(),
                        feasible,
                        policy + 1,
                        m,
                        k,
                        e.cuts(),
                        e.probes(),
                        n(Purpose::Diagnostic),
                        n(Purpose::Prepare),
                        e.no_effect_cuts(),
                        e.mask.count_ones(),
                        outcome(&e),
                        s.remaining,
                        s.lost,
                        s.worst,
                        s.at.map_or(-1, |v| v.0 as i32),
                        s.optional,
                        e.conforming(),
                        e.accepted()
                    )?;
                }
            }
        }
    }
    Ok(())
}

fn memory(out: &mut impl Write) -> io::Result<()> {
    let source = Case::Witness.problem();
    let target = Case::Tight.problem();
    writeln!(
        out,
        "condition\tsource_body\ttarget_body\tprior_mask\tsteps\tremaining\tlost\tworst\trequested\taccepted\tstop"
    )?;
    let mut job = 0;
    for index in 0..=8 {
        let (source_idx, target_idx) = if index == 8 { (0, 4) } else { (index, index) };
        job += 1;
        let old = run(&source, job, Body::ALL[source_idx], 255, 3, Mode::Dual).unwrap();
        for (condition, mask) in [("fresh", 255), ("carry", old.mask)] {
            if index == 8 && mask == 255 {
                continue;
            }
            let label = if index == 8 { "swap" } else { condition };
            job += 1;
            let e = run(&target, job, Body::ALL[target_idx], mask, 3, Mode::Dual).unwrap();
            writeln!(
                out,
                "{label}\t{}\t{}\t{mask}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
                source_idx + 1,
                target_idx + 1,
                e.steps.len(),
                e.survey.remaining,
                e.survey.lost,
                e.survey.worst,
                e.requested_finish(),
                e.accepted(),
                outcome(&e)
            )?;
        }
    }
    Ok(())
}

fn demo(out: &mut impl Write) -> io::Result<()> {
    writeln!(
        out,
        "Two hidden bodies, the same material goal. Three interactions each."
    )?;
    let p = Case::Twin.problem();
    for (job, h) in [(1, Body::ALL[0]), (2, Body::ALL[4])] {
        let e = run(&p, job, h, 255, 3, Mode::Dual).unwrap();
        writeln!(out, "\nTrial {job}")?;
        print_trace(out, &p, &e)?;
    }
    let old = run(
        &Case::Witness.problem(),
        3,
        Body::ALL[0],
        255,
        3,
        Mode::Dual,
    )
    .unwrap();
    let p = Case::Tight.problem();
    let e = run(&p, 4, Body::ALL[4], old.mask, 3, Mode::Dual).unwrap();
    writeln!(
        out,
        "\nAfter learning a narrow footprint on separate stock, the body silently widens."
    )?;
    print_trace(out, &p, &e)?;
    writeln!(
        out,
        "\nDepths are abstract. The final survey checks every site after decisions end."
    )
}

fn trace(out: &mut impl Write, args: &[String]) -> io::Result<()> {
    let invalid = || {
        io::Error::new(
            io::ErrorKind::InvalidInput,
            "expected valid task, body, policy and budget. See cam --help",
        )
    };
    let index = |arg: &str| {
        arg.parse::<usize>()
            .ok()
            .and_then(|v| v.checked_sub(1))
            .ok_or_else(invalid)
    };
    let case = *Case::ALL.get(index(&args[0])?).ok_or_else(invalid)?;
    let body = *Body::ALL.get(index(&args[1])?).ok_or_else(invalid)?;
    let mode = *Mode::ALL.get(index(&args[2])?).ok_or_else(invalid)?;
    let budget = args[3].parse::<u16>().map_err(|_| invalid())?;
    let prior = if mode.privileged() { body.bit() } else { 255 };
    let p = case.problem();
    let e = run(&p, 1, body, prior, budget, mode).unwrap();
    writeln!(out, "{case:?}  {mode:?}  budget={budget}")?;
    print_trace(out, &p, &e)
}

fn main() -> io::Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let mut out = io::BufWriter::new(io::stdout().lock());
    match args.first().map(String::as_str).unwrap_or("demo") {
        "demo" if args.len() <= 1 => demo(&mut out)?,
        "bench" if args.len() == 1 => bench(&mut out)?,
        "memory" if args.len() == 1 => memory(&mut out)?,
        "replay" if args.len() == 1 => replay::render(&mut out)?,
        "trace" if args.len() == 5 => trace(&mut out, &args[1..])?,
        "help" | "--help" | "-h" => writeln!(out, "{HELP}")?,
        _ => return Err(io::Error::new(io::ErrorKind::InvalidInput, HELP)),
    }
    out.flush()
}
