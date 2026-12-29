//! Solve a public starting state once and execute the selected commands for
//! each compatible body. A price table and a table of realizations serve
//! different purposes. Only the former is available to the first planner.
use cam_coprocessor::fixtures::{Goal, Prefix};
use cam_coprocessor::life::{Trial, execute, observer, witness};
use cam_coprocessor::retention::{self, Cell, Summary};
use cam_coprocessor::search::{Catalogue, Outcome, Plan};
use cam_coprocessor::{Action, Body, Mode, Problem, Tool};
use std::cmp::Reverse;

pub type Runs = [Trial; 8];
pub type Prices = [Outcome; 256];

pub fn blank(p: &Problem, mask: u8) -> Plan {
    let tool = Tool::new(p, 2, &p.blank(), mask, 2, Mode::Dual).unwrap();
    Catalogue::new(&tool).unwrap().best()
}

pub fn replay(p: &Problem, job: u64, history: u8, mask: u8, plan: &Plan) -> Runs {
    let mut total = Outcome::default();
    let mut runs = Runs::default();
    for (i, body) in Body::ALL.into_iter().enumerate() {
        if mask & body.bit() == 0 {
            continue;
        }
        let t = execute(p, job, history, mask, body, |observed| {
            assert_eq!(observed, mask);
            plan.clone()
        })
        .unwrap();
        assert_eq!(t.conflict, 0);
        assert_eq!(t.first_loss, 0);
        assert_ne!(t.mask & body.bit(), 0);
        assert_eq!(t.calibration, u8::from(history != 0));
        total.add(t.outcome());
        runs[i] = t;
    }
    assert_eq!(total, plan.score, "history {history} support {mask}");
    runs
}

pub fn diagnose(p: &Problem, depth: u8) -> Runs {
    Body::ALL.map(|b| witness(p, 1, b, depth).unwrap())
}

/// The two-opening rule used by scripts/interventions/metrics.py. The
/// information candidate depends only on the current estimates and openings.
pub fn shortlist(cat: &Catalogue<'_, '_>) -> ([u32; 2], Plan) {
    let rows = cat.openings();
    let progress = |&i: &usize| {
        let v = &rows[i];
        (v.rank[0], v.rank[1], Reverse(v.code))
    };
    let Some(first) = (0..rows.len()).max_by_key(progress) else {
        return ([0, 0], cat.stop());
    };
    let components = cat.x[4] * 2.;
    assert!(matches!(components, 1.0 | 2.0));
    let others = (0..rows.len()).filter(|&i| i != first);
    let probe = (0..rows.len())
        .filter(|&i| {
            components == 1. && matches!(rows[i].action, Action::Probe(_)) && rows[i].rank[2] > 0
        })
        .max_by_key(|&i| (rows[i].rank[2], Reverse(rows[i].code)));
    let second = match probe {
        Some(i) if i == first => others.max_by_key(progress),
        Some(_) => probe,
        None => others.max_by_key(|&i| {
            let v = &rows[i];
            (
                if components == 2. { v.rank[3] } else { 0 },
                v.rank[2],
                v.rank[0],
                Reverse(v.code),
            )
        }),
    };
    let mut best = cat.stop();
    let mut best_id = 0;
    for i in [Some(first), second].into_iter().flatten() {
        let option = cat.expand(i).unwrap();
        let id = rows[i].code;
        if (option.score.key(), Reverse(id)) > (best.score.key(), Reverse(best_id)) {
            best = option;
            best_id = id;
        }
    }
    ([rows[first].code, second.map_or(0, |i| rows[i].code)], best)
}

/// The second job is always a new blank. A policy which widens its support
/// must consult its individual transcript, even if the group plan is shared.
pub struct Book {
    pub future: Prices,
    runs: Vec<Runs>,
}

impl Book {
    fn empty() -> Self {
        Self {
            future: [Outcome::default(); 256],
            runs: vec![Runs::default(); 256],
        }
    }

    fn set(&mut self, mask: u8, total: Outcome, runs: Runs) {
        self.future[mask as usize] = total;
        self.runs[mask as usize] = runs;
    }

    pub fn solve(p: &Problem, masks: &[u8]) -> Self {
        let mut book = Self::empty();
        for &mask in masks {
            let plan = blank(p, mask);
            book.set(mask, plan.score, replay(p, 2, 0, mask, &plan));
        }
        book
    }

    pub fn get(&self, mask: u8, i: usize) -> Trial {
        let t = self.runs[mask as usize][i];
        assert_ne!(
            t.mask & (1 << i),
            0,
            "body {} missing from prior {mask}",
            i + 1
        );
        t
    }
}

pub struct Row {
    pub cell: Cell,
    pub count: usize,
    pub choices: [u32; 2],
    pub plan: Plan,
    pub full: Runs,
    pub rule: Runs,
}

pub struct Table {
    pub goal: Goal,
    pub book: Book,
    pub rows: Vec<Row>,
    index: [[u16; 256]; 3],
    pub summary: Summary,
}

impl Table {
    pub fn plan(&self, history: u8, mask: u8) -> &Plan {
        let row = &self.rows[self.index[history as usize][mask as usize] as usize];
        assert_eq!((row.cell.history, row.cell.mask), (history, mask));
        &row.plan
    }
}

pub fn generate(goal: Goal, previous: &[u8; 8], signs: &[bool; 8]) -> Table {
    let p = goal.problem();
    let mut rows = Vec::with_capacity(288);
    let mut index = [[u16::MAX; 256]; 3];
    let mut book = Book::empty();
    for start in Prefix::all(&p).into_iter().filter(|r| r.history < 3) {
        let history = start.history;
        for mask in (1..=start.mask).filter(|m| m & start.mask == *m) {
            let tool = observer(&p, start, mask, 2).unwrap();
            let cat = Catalogue::new(&tool).unwrap();
            let plan = cat.best();
            let (choices, alt) = shortlist(&cat);
            let full = replay(&p, 2, history, mask, &plan);
            let rule = if alt == plan {
                full
            } else {
                replay(&p, 2, history, mask, &alt)
            };
            if history == 0 {
                book.set(mask, plan.score, full);
            }
            let cell = Cell {
                history,
                base: start.mask,
                mask,
                full: plan.score,
                rule: alt.score,
            };
            let slot = &mut index[history as usize][mask as usize];
            assert_eq!(*slot, u16::MAX);
            *slot = rows.len() as u16;
            rows.push(Row {
                cell,
                count: cat.openings().len(),
                choices,
                plan,
                full,
                rule,
            });
        }
    }
    let cells = rows.iter().map(|r| r.cell).collect::<Vec<_>>();
    let summary = retention::evaluate(&cells, previous, signs).unwrap();
    Table {
        goal,
        book,
        rows,
        index,
        summary,
    }
}

pub fn prices(tables: &[Table]) -> Prices {
    assert!((1..=900).contains(&tables.len()));
    let mut totals = [Outcome::default(); 256];
    for table in tables {
        for (total, &v) in totals.iter_mut().zip(&table.book.future) {
            total.add(v);
        }
    }
    totals
}
