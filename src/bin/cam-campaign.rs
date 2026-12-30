//! Native bridge for paid four-piece experiments. No machine interfaces.
use std::{
    env, fs,
    io::{self, BufWriter, Read, Write},
    path::Path,
    process::ExitCode,
};

use cam_coprocessor::campaign::{Engine, POLICY_LEN, Policy, Price, Rule, Schedule};

const USAGE: &str = "cam-campaign trace PRICE POLICY P0 P1 P2 P3
cam-campaign show  PRICE RULE   P0 P1 P2 P3
cam-campaign log   PRICE RULE NEW-AUDIT < profiles > receipts
cam-campaign audit PRICE < policies > surveys
PRICE is 13 or 14 half units. Profiles are 0..24. Collection rules are
0 direct, 1 full, 2 productive, 3 three high, 4 sparse, 5 intermediate.";

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

fn price(value: &str) -> Result<Price> {
    Price::try_from(value.parse::<u8>()?).map_err(|_| "price must be 13 or 14".into())
}

fn schedule(value: &str) -> Result<Schedule> {
    Schedule::try_from(value.parse::<u8>()?).map_err(|_| "unknown collection rule".into())
}

fn records(width: usize) -> Result<Vec<u8>> {
    let mut bytes = Vec::new();
    io::stdin().lock().read_to_end(&mut bytes)?;
    if bytes.is_empty() || bytes.len() % width != 0 {
        return Err("empty or incomplete batch".into());
    }
    Ok(bytes)
}

fn log(engine: &Engine, p: Price, s: Schedule, path: &Path) -> Result<()> {
    let profiles = records(4)?;
    if profiles.iter().any(|&v| v >= 25) {
        return Err("invalid profile".into());
    }
    let mut audit = BufWriter::new(fs::File::create_new(path)?);
    let mut receipts = BufWriter::new(io::stdout().lock());
    for &row in profiles.as_chunks::<4>().0 {
        let run = engine
            .run(Rule::Collect(s, p), row, |_| {})
            .map_err(|e| format!("acquisition {e:?}"))?;
        audit.write_all(&run.row())?;
        receipts.write_all(&run.work.log())?;
    }
    audit.flush()?;
    receipts.flush()?;
    Ok(())
}

fn decode(bytes: &[u8]) -> Result<Policy> {
    Policy::decode(bytes).map_err(|_| "policy must contain 285 valid action bytes".into())
}

fn audit(engine: &Engine, p: Price) -> Result<()> {
    let bytes = records(POLICY_LEN)?;
    let strategies = bytes
        .as_chunks::<POLICY_LEN>()
        .0
        .iter()
        .map(|b| decode(b))
        .collect::<Result<Vec<_>>>()?;
    let mut out = BufWriter::new(io::stdout().lock());
    // West 1 uses north 1. The scorer restores its expected removal.
    // The remaining choices are in (west, north) order with piece 3 fastest.
    const REPRESENTATIVE: [u8; 7] = [0, 10, 12, 14, 20, 22, 24];
    let cases: Vec<[u8; 4]> = (0..2401)
        .map(|k| [343, 49, 7, 1].map(|stride| REPRESENTATIVE[k / stride % 7]))
        .collect();
    for policy in &strategies {
        for &case in &cases {
            let run = engine
                .run(Rule::Learned(policy), case, |_| {})
                .map_err(|e| format!("execution {e:?}"))?;
            let row = run.row();
            let saved = 4 + row[3] - row[0];
            let billing = 88 * i16::from(row[3]) - 96 + 24 * i16::from(saved)
                - i16::from(p as u8) * i16::from(row[1]);
            if run.work.net(p) != billing {
                return Err("charge mismatch".into());
            }
            out.write_all(&row)?;
        }
    }
    out.flush()?;
    Ok(())
}

fn trace(engine: &Engine, p: Price, rule: Rule<'_>, codes: &[String]) -> Result<()> {
    let profiles = codes
        .iter()
        .map(|x| x.parse::<u8>())
        .collect::<std::result::Result<Vec<_>, _>>()?;
    let mut events = Vec::with_capacity(16);
    let run = engine
        .run(rule, profiles[..].try_into()?, |s| events.push(s))
        .map_err(|e| format!("trace {e:?}"))?;
    println!("serial piece operation depth intent possible certified");
    for s in events {
        println!(
            "{} {} {:?} {} {:?} {} {}",
            s.ticket.serial,
            s.ticket.piece,
            s.ticket.port,
            s.depth,
            s.intent,
            s.survivors.count_ones(),
            u8::from(s.certified)
        );
    }
    println!("paid {:?}", run.work.log());
    println!("survey");
    for (i, s) in run.survey.iter().enumerate() {
        println!(
            "{} removed={} remaining={} lost={}",
            i, s.removed, s.remaining, s.lost
        );
    }
    let [strokes, points, declarations, passes, _, _] = run.row();
    println!(
        "strokes={strokes} points={points} declarations={declarations} passes={passes} net={:.1}",
        f64::from(run.work.net(p)) / 2.
    );
    Ok(())
}

fn command() -> Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    let engine = Engine::new();
    match &args[..] {
        [op, p] if op == "audit" => audit(&engine, price(p)?),
        [op, p, id, path] if op == "log" => log(&engine, price(p)?, schedule(id)?, path.as_ref()),
        [op, p, id, codes @ ..] if op == "show" && codes.len() == 4 => {
            let p = price(p)?;
            trace(&engine, p, Rule::Collect(schedule(id)?, p), codes)
        }
        [op, p, file, codes @ ..] if op == "trace" && codes.len() == 4 => {
            let policy = decode(&fs::read(file)?)?;
            trace(&engine, price(p)?, Rule::Learned(&policy), codes)
        }
        [op] if op == "--help" => {
            println!("{USAGE}");
            Ok(())
        }
        _ => Err(USAGE.into()),
    }
}

fn main() -> ExitCode {
    match command() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("cam-campaign {e}");
            ExitCode::FAILURE
        }
    }
}
