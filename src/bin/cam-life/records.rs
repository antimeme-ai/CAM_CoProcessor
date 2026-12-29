//! Numeric experiment output. Costs within a row use the arithmetic of
//! Outcome. Calibration is recorded separately from search effort.
use crate::pairs::{ALL, Costs, N, Policy, Scan, Totals};
use crate::table::{Prices, Runs, Table};
use cam_coprocessor::life::Trial;
use cam_coprocessor::retention::{Value, fit};
use cam_coprocessor::search::Outcome;
use std::collections::BTreeMap;
use std::fs::File;
use std::io::{self, BufWriter, Write};
use std::path::Path;

pub type FileOut = BufWriter<File>;

pub fn file(dir: &Path, name: &str, header: &str) -> io::Result<FileOut> {
    let mut out = BufWriter::with_capacity(256 * 1024, File::create_new(dir.join(name))?);
    writeln!(out, "{header}")?;
    Ok(out)
}

const VALUE: &str = "D\tP\tW\tI\tO\tprobes";
const BOTH: &str = "D\tP\tW\tI\tO\tprobes\trule_D\trule_P\trule_W\trule_I\trule_O\trule_probes";
pub const TRIAL: &str = "n\tcal\tcode1\ty1\tmask1\tcode2\ty2\tmask2\tcode3\ty3\tmask3\tmask\tD\tP\tW\tV\tO\tprobes\tfirst_loss\tconflict";

pub fn trial(out: &mut FileOut, t: Trial) -> io::Result<()> {
    write!(out, "\t{}\t{}", t.steps, t.calibration)?;
    for s in 0..3 {
        write!(out, "\t{}\t{}\t{}", t.codes[s], t.readings[s], t.masks[s])?;
    }
    writeln!(
        out,
        "\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
        t.mask,
        u8::from(t.declared),
        t.outcome().passes,
        t.score.remaining,
        t.score.lost,
        t.score.optional,
        t.probes,
        t.first_loss,
        t.conflict
    )
}

pub fn diagnose(dir: &Path, witness: &Runs, cheap: &Runs) -> io::Result<()> {
    let mut out = file(dir, "witness.tsv", &format!("depth\tbody\t{TRIAL}"))?;
    for (depth, runs) in [(3, cheap), (5, witness)] {
        for (i, t) in runs.iter().enumerate() {
            write!(out, "{depth}\t{}", i + 1)?;
            trial(&mut out, *t)?;
        }
    }
    out.flush()
}

fn value(out: &mut FileOut, v: Outcome) -> io::Result<()> {
    write!(
        out,
        "\t{}\t{}\t{}\t{}\t{}\t{}",
        v.declarations, v.passes, v.remaining, v.interactions, v.optional, v.probes
    )
}

fn both(out: &mut FileOut, v: Value) -> io::Result<()> {
    value(out, v.full)?;
    value(out, v.rule)?;
    writeln!(out)
}

pub struct Fold {
    properties: [[Value; 3]; 8],
    pub fixed: [[Value; 3]; 128],
    cheap: [Value; 3],
    goal: [Value; 3],
    history: [Value; 3],
    late: [Value; 3],
}

fn add(dst: &mut [Value; 3], src: &[Value; 3]) {
    for (a, &b) in dst.iter_mut().zip(src) {
        a.add(b);
    }
}

pub fn summarize(tables: &[Table]) -> Fold {
    let mut result = Fold {
        properties: Default::default(),
        fixed: [[Value::default(); 3]; 128],
        cheap: Default::default(),
        goal: Default::default(),
        history: Default::default(),
        late: Default::default(),
    };
    for table in tables {
        let s = &table.summary;
        for (a, b) in result.properties.iter_mut().zip(&s.properties) {
            add(a, b);
        }
        for (a, b) in result.fixed.iter_mut().zip(&s.questions) {
            add(a, b);
        }
        add(&mut result.cheap, &s.cheap_radius);
        add(&mut result.goal, &s.questions[s.by_goal as usize]);
        for (h, &q) in s.by_history.iter().enumerate() {
            result.history[h].add(s.questions[q as usize][h]);
        }
        for c in &s.by_reading {
            result.late[usize::from(c.history)].add(c.value);
        }
    }
    result
}

pub struct Folds {
    weighted: FileOut,
    questions: FileOut,
    prices: FileOut,
    cells: FileOut,
    runs: FileOut,
}

impl Folds {
    pub fn new(dir: &Path) -> io::Result<Self> {
        Ok(Self {
            weighted: file(
                dir,
                "retention.tsv",
                &format!("fold\tkind\tid\thistory\ttrials\tcal_I\tcal_O\t{BOTH}"),
            )?,
            questions: file(
                dir,
                "queries.tsv",
                &format!("goal\thistory\tbase\tby_goal\tby_history\tby_reading\t{BOTH}"),
            )?,
            prices: file(dir, "future.tsv", &format!("fold\tgoals\tmask\t{VALUE}"))?,
            cells: file(
                dir,
                "cells.tsv",
                &format!("goal\thistory\tbase\tmask\topenings\tproposal1\tproposal2\t{BOTH}"),
            )?,
            runs: file(
                dir,
                "runs.tsv",
                &format!("goal\thistory\tmask_in\tpolicy\tbody\t{TRIAL}"),
            )?,
        })
    }

    pub fn write(
        &mut self,
        fold: u8,
        tables: &[Table],
        s: &Fold,
        selected: u8,
        prices: &Prices,
    ) -> io::Result<()> {
        let n = tables.len();
        let best = fit(&s.fixed);
        let mut line = |kind: u8, id: usize, values: &[Value; 3]| -> io::Result<()> {
            for (h, &v) in values.iter().enumerate() {
                write!(
                    self.weighted,
                    "{fold}\t{kind}\t{id}\t{h}\t{}\t{}\t{}",
                    8 * n,
                    if h == 0 { 0 } else { 8 * n },
                    [0, 252, 378][h] * n
                )?;
                both(&mut self.weighted, v)?;
            }
            Ok(())
        };
        for (id, v) in s.properties.iter().enumerate() {
            line(1, id, v)?;
        }
        for (id, v) in s.fixed.iter().enumerate().skip(1) {
            line(2, id, v)?;
        }
        for (kind, v) in [(3, &s.cheap), (4, &s.goal), (5, &s.history), (6, &s.late)] {
            line(kind, 0, v)?;
        }
        line(7, selected as usize, &s.fixed[selected as usize])?;
        line(8, best as usize, &s.fixed[best as usize])?;
        self.weighted.flush()?;
        for (mask, &v) in prices.iter().enumerate().skip(1) {
            write!(self.prices, "{fold}\t{n}\t{mask}")?;
            value(&mut self.prices, v)?;
            writeln!(self.prices)?;
        }
        self.prices.flush()?;

        for table in tables {
            let goal = table.goal.number;
            let s = &table.summary;
            for c in &s.by_reading {
                write!(
                    self.questions,
                    "{goal}\t{}\t{}\t{}\t{}\t{}",
                    c.history, c.base, s.by_goal, s.by_history[c.history as usize], c.question
                )?;
                both(&mut self.questions, c.value)?;
            }
            for row in &table.rows {
                let c = row.cell;
                write!(
                    self.cells,
                    "{goal}\t{}\t{}\t{}\t{}\t{}\t{}",
                    c.history, c.base, c.mask, row.count, row.choices[0], row.choices[1]
                )?;
                both(
                    &mut self.cells,
                    Value {
                        full: c.full,
                        rule: c.rule,
                    },
                )?;
                for (id, runs) in [(1, &row.full), (2, &row.rule)] {
                    for (i, t) in runs
                        .iter()
                        .enumerate()
                        .filter(|(i, _)| c.mask & (1 << i) != 0)
                    {
                        write!(
                            self.runs,
                            "{goal}\t{}\t{}\t{id}\t{}",
                            c.history,
                            c.mask,
                            i + 1
                        )?;
                        trial(&mut self.runs, *t)?;
                    }
                }
            }
        }
        self.questions.flush()?;
        self.cells.flush()?;
        self.runs.flush()
    }
}

fn costs(out: &mut FileOut, c: Costs) -> io::Result<()> {
    write!(
        out,
        "\t{}\t{}\t{}\t{}\t{}\t{}",
        c.d, c.p, c.w, c.i, c.o, c.probes
    )
}

const TOTALS: &str = "policy\ttrials\taccepted\tboth\tneither\tdifferent_first\tdifferent_second\tD_A\tP_A\tW_A\tI_A\tO_A\tprobes_A\tD_B\tP_B\tW_B\tI_B\tO_B\tprobes_B";

fn totals(out: &mut FileOut, p: Policy, s: &Totals) -> io::Result<()> {
    let n: u64 = s.changes.iter().flatten().sum();
    let both: u64 = s.changes[3].iter().sum();
    let neither: u64 = s.changes[0].iter().sum();
    write!(
        out,
        "{}\t{n}\t{}\t{both}\t{neither}\t{}\t{}",
        p.id(),
        s.count(),
        s.different_first,
        s.different_second
    )?;
    costs(out, s.a)?;
    costs(out, s.b)?;
    writeln!(out)
}

pub fn pairs(dir: &Path, goals: &[Table], scans: &[Scan]) -> io::Result<()> {
    let mut trees = file(dir, "trees.tsv", &format!("A\ttree\tbody\t{TRIAL}"))?;
    let mut columns = String::from("A\tB");
    for p in ALL {
        let j = p.id();
        columns.push_str(&format!("\ttree{j}\tA{j}\tB{j}\tboth{j}"));
    }
    let mut rows = file(dir, "pairs.tsv", &columns)?;
    let mut by_a = file(dir, "first.tsv", &format!("A\t{TOTALS}"))?;
    let mut families = BTreeMap::<(u8, u8), [Totals; N]>::new();
    let mut overall = [Totals::default(); N];
    let mut masks = [[0u64; 256]; N];
    for (a, scan) in goals.iter().zip(scans) {
        let number = a.goal.number;
        for (tree, runs) in scan.trees.iter().enumerate() {
            for (i, &t) in runs.iter().enumerate() {
                write!(trees, "{number}\t{tree}\t{}", i + 1)?;
                trial(&mut trees, t)?;
            }
        }
        for (b, entries) in goals.iter().zip(&scan.pairs) {
            write!(rows, "{number}\t{}", b.goal.number)?;
            for e in entries {
                write!(
                    rows,
                    "\t{}\t{}\t{}\t{}",
                    e.tree, e.a.declarations, e.b.declarations, e.both
                )?;
            }
            writeln!(rows)?;
        }
        for (&f, summary) in &scan.families {
            let collection = families.entry((a.goal.family, f)).or_default();
            for (dst, s) in collection.iter_mut().zip(summary) {
                dst.add(s);
            }
        }
        for p in ALL {
            let j = p as usize;
            overall[j].add(&scan.totals[j]);
            write!(by_a, "{number}\t")?;
            totals(&mut by_a, p, &scan.totals[j])?;
            for (dst, &v) in masks[j].iter_mut().zip(&scan.observed[j]) {
                *dst += v;
            }
        }
    }
    rows.flush()?;
    trees.flush()?;
    by_a.flush()?;
    let mut summary = file(dir, "policies.tsv", TOTALS)?;
    let mut detail = file(
        dir,
        "families.tsv",
        &format!("family_A\tfamily_B\t{TOTALS}"),
    )?;
    let mut transfers = file(dir, "masks.tsv", "policy\tobserved\tdelivered\ttrials")?;
    let mut changes = file(dir, "trades.tsv", "policy\tcurrent\tplan_both\ttrials")?;
    for p in ALL {
        let j = p as usize;
        let s = &overall[j];
        totals(&mut summary, p, s)?;
        for (old, row) in s.changes.iter().enumerate() {
            for (new, value) in row.iter().enumerate() {
                writeln!(changes, "{}\t{old}\t{new}\t{value}", p.id())?;
            }
        }
        for m in 1..=255u8 {
            writeln!(
                transfers,
                "{}\t{m}\t{}\t{}",
                p.id(),
                p.prior(m),
                masks[j][m as usize]
            )?;
        }
        eprintln!("{p:?}  {} + {} = {} accepted", s.a.d, s.b.d, s.count());
    }
    for ((a, b), group) in families {
        for p in ALL {
            write!(detail, "{a}\t{b}\t")?;
            totals(&mut detail, p, &group[p as usize])?;
        }
    }
    summary.flush()?;
    detail.flush()?;
    transfers.flush()?;
    changes.flush()
}
