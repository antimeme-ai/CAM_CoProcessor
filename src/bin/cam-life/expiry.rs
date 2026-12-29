//! Cross the hidden change with a boundary rule. Only the rule and old
//! evidence initialize the observer. The evaluator assigns strata afterwards.
use crate::records::{TRIAL, file, trial};
use crate::table::{Runs, Table};
use cam_coprocessor::Body;
use cam_coprocessor::life::{Contract, Trial, execute};
use std::collections::BTreeMap;
use std::io::{self, Write};
use std::path::Path;

pub struct Swap {
    old: usize,
    current: usize,
    rule: Contract,
    history: u8,
    prior: u8,
    run: Trial,
}

pub fn cross(table: &Table, witness: &Runs) -> Vec<Swap> {
    let p = table.goal.problem();
    let mut runs = Vec::with_capacity(3 * 4 * 64);
    for history in 0..3 {
        for rule in Contract::ALL {
            for (old, t) in witness.iter().enumerate() {
                let prior = rule.prior(t.mask);
                for (current, body) in Body::ALL.into_iter().enumerate() {
                    let run = execute(&p, 2, history, prior, body, |mask| {
                        table.plan(history, mask).clone()
                    })
                    .unwrap();
                    runs.push(Swap {
                        old,
                        current,
                        rule,
                        history,
                        prior,
                        run,
                    });
                }
            }
        }
    }
    runs
}

#[derive(Default)]
struct Group {
    n: u64,
    d: u64,
    p: u64,
    c: u64,
    damaged: u64,
    silent: u64,
    w: u64,
    v: u64,
    o: u64,
    steps: u64,
    probes: u64,
    prefix: u64,
    work: u64,
    events: [[u64; 4]; 4],
}

impl Group {
    fn record(&mut self, t: Trial, valid: bool) {
        let pass = t.outcome().passes == 1;
        if valid {
            assert!(t.conflict == 0 && t.score.lost == 0 && (!t.declared || pass));
        }
        let damaged = t.score.lost > 0;
        assert_eq!(damaged, t.first_loss != 0);
        self.n += 1;
        self.d += u64::from(t.declared);
        self.p += u64::from(pass);
        self.c += u64::from(t.declared && pass);
        self.damaged += u64::from(damaged);
        self.silent += u64::from(damaged && t.conflict == 0);
        self.w += u64::from(t.score.remaining);
        self.v += u64::from(t.score.lost);
        self.o += u64::from(t.score.optional);
        self.steps += u64::from(t.steps);
        self.probes += u64::from(t.probes);
        self.prefix += u64::from(t.conflict != 0 && t.conflict <= t.calibration);
        self.work += u64::from(t.conflict > t.calibration);
        self.events[t.first_loss as usize][t.conflict as usize] += 1;
    }
}

pub fn write(dir: &Path, tables: &[Table], runs: &[Vec<Swap>]) -> io::Result<()> {
    let mut groups = BTreeMap::<(u8, u8, u8, u8), Group>::new();
    let mut out = file(
        dir,
        "swaps.tsv",
        &format!("goal\tcontract\thistory\told\tnew\tprior\t{TRIAL}"),
    )?;
    for (g, items) in tables.iter().zip(runs) {
        for v in items {
            let response = v.old % 4 != v.current % 4;
            let radius = v.old / 4 != v.current / 4;
            let change = u8::from(response) + 2 * u8::from(radius);
            let valid = match v.rule {
                Contract::Fixed => !response && !radius,
                Contract::Radius => !radius,
                Contract::Response => !response,
                Contract::Any => true,
            };
            assert_eq!(valid, v.prior & (1 << v.current) != 0);
            let id = v.rule as u8 + 1;
            let group = groups
                .entry((id, v.history, change, u8::from(valid)))
                .or_default();
            group.record(v.run, valid);
            write!(
                out,
                "{}\t{id}\t{}\t{}\t{}\t{}",
                g.goal.number,
                v.history,
                v.old + 1,
                v.current + 1,
                v.prior
            )?;
            trial(&mut out, v.run)?;
        }
    }
    out.flush()?;
    let mut summary = file(
        dir,
        "expiry.tsv",
        "contract\thistory\tchange\tvalid\ttrials\tD\tP\tC\tfalse\tmissed\tdamaged\tsilent\tV\tW\tO\tI\tprobes\tprefix_conflict\tlater_conflict",
    )?;
    let mut events = file(
        dir,
        "events.tsv",
        "contract\thistory\tchange\tvalid\tfirst_loss\tconflict\ttrials",
    )?;
    for ((id, h, change, valid), s) in groups {
        writeln!(
            summary,
            "{id}\t{h}\t{change}\t{valid}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            s.n,
            s.d,
            s.p,
            s.c,
            s.d - s.c,
            s.p - s.c,
            s.damaged,
            s.silent,
            s.v,
            s.w,
            s.o,
            s.steps,
            s.probes,
            s.prefix,
            s.work
        )?;
        for (i, row) in s.events.iter().enumerate() {
            for (j, &count) in row.iter().enumerate().filter(|&(_, &n)| n > 0) {
                writeln!(events, "{id}\t{h}\t{change}\t{valid}\t{i}\t{j}\t{count}")?;
            }
        }
    }
    summary.flush()?;
    events.flush()
}
