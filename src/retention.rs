//! Summed values of old evidence on a fresh piece. Each input row is
//! already weighted by its members. Only the observations and the question
//! decide which members reach a row.

use crate::Error;
use crate::search::Outcome;
use std::cmp::Reverse;

/// One nonempty subset of an unconditioned current reading group (base).
/// Both scores include prefix material and exclude prefix interactions.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Cell {
    pub history: u8,
    pub base: u8,
    pub mask: u8,
    pub full: Outcome,
    pub rule: Outcome,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Value {
    pub full: Outcome,
    pub rule: Outcome,
}

impl Value {
    /// Sum over disjoint trials, with the same bounds as Outcome::add.
    pub fn add(&mut self, other: Self) {
        self.full.add(other.full);
        self.rule.add(other.rule);
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Choice {
    pub history: u8,
    pub base: u8,
    pub question: u8,
    /// Sum over both answers to this question in this reading group.
    pub value: Value,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Summary {
    /// Property flags 4 radius, 2 gain, 1 loss, then history.
    pub properties: [[Value; 3]; 8],
    /// Fixed masks 1 through 127, then history. Slot zero is unused.
    pub questions: [[Value; 3]; 128],
    pub by_goal: u8,
    /// One choice per current group, ordered by history then reading.
    pub by_reading: Vec<Choice>,
    pub by_history: [u8; 3],
    pub cheap_radius: [Value; 3],
}

// (history, complete support before consulting memory, current endpoint).
// The blank has no observed endpoint and no prior material removal.
const GROUPS: [(u8, u8, u8); 8] = [
    (0, 255, 0),
    (1, 136, 2),
    (1, 68, 3),
    (1, 34, 4),
    (1, 17, 5),
    (2, 204, 4),
    (2, 34, 6),
    (2, 17, 7),
];

type Table = [[Value; 256]; 3];

fn valid(score: Outcome, n: u32, paid: u32) -> bool {
    if score.declarations > score.passes || score.passes > n {
        return false;
    }
    let unfinished = n - score.passes;
    (unfinished > 0 || score.declarations == n)
        && (unfinished..=unfinished * 225 * 16).contains(&score.remaining)
        && (paid..=n * 225 * 16).contains(&score.optional)
        && score.interactions <= 2 * n
        && score.probes <= score.interactions
        // Every start admits progress at depth 3 on untouched patch A.
        // After an opening probe each group still has a productive cut,
        // so every member spends at least one slot on a cut.
        && score.interactions - score.probes >= n
}

fn table(cells: &[Cell]) -> Result<Table, Error> {
    // All nonempty subsets of one eight-member group, six pairs and a
    // group of four. Distinct in-domain keys of this count imply coverage.
    if cells.len() != 255 + 6 * 3 + 15 {
        return Err(Error::InvalidTask);
    }
    let mut rows = [[Value::default(); 256]; 3];
    let mut seen = [[false; 256]; 3];
    for c in cells {
        let &(_, _, reading) = GROUPS
            .iter()
            .find(|&&(h, base, _)| (h, base) == (c.history, c.base))
            .ok_or(Error::InvalidTask)?;
        let h = usize::from(c.history);
        let m = usize::from(c.mask);
        if m == 0 || c.mask & !c.base != 0 || seen[h][m] {
            return Err(Error::InvalidTask);
        }
        let n = c.mask.count_ones();
        let paid = u32::from(reading) * (5 * n + 8 * (c.mask & 240).count_ones());
        if !valid(c.full, n, paid) || !valid(c.rule, n, paid) || c.full.key() < c.rule.key() {
            return Err(Error::InvalidTask);
        }
        rows[h][m] = Value {
            full: c.full,
            rule: c.rule,
        };
        seen[h][m] = true;
    }
    Ok(rows)
}

/// Partition the old trials by the answer alone. Each trial contributes
/// exactly one bit to one class. The current readings refine that partition.
fn values(rows: &Table, answers: [u8; 8]) -> [Value; 8] {
    let mut classes = [0u8; 8];
    for (i, answer) in answers.into_iter().enumerate() {
        classes[usize::from(answer)] |= 1 << i;
    }
    GROUPS.map(|(history, base, _)| {
        let mut v = Value::default();
        for class in classes {
            let mask = class & base;
            if mask != 0 {
                v.add(rows[usize::from(history)][usize::from(mask)]);
            }
        }
        v
    })
}

fn totals(groups: &[Value; 8]) -> [Value; 3] {
    let mut result = [Value::default(); 3];
    for ((history, _, _), v) in GROUPS.into_iter().zip(groups) {
        result[usize::from(history)].add(*v);
    }
    result
}

fn best(declarations: impl Fn(usize) -> u64) -> u8 {
    (1..=127u8)
        .max_by_key(|&q| (declarations(usize::from(q)), Reverse(q)))
        .unwrap()
}

/// Select one question for a goal or a fitting fold. Ignore slot zero.
pub fn fit(totals: &[[Value; 3]; 128]) -> u8 {
    best(|q| {
        totals[q]
            .iter()
            .map(|v| u64::from(v.full.declarations))
            .sum()
    })
}

/// Evaluate a single goal on all eight old trials in body order. The
/// depth-5 witness and ring resolve a singleton. The cheaper depth-3
/// comparison receives only the sign of its ring reading.
pub fn evaluate(cells: &[Cell], witness: &[u8; 8], ring: &[bool; 8]) -> Result<Summary, Error> {
    for i in 0..8 {
        if witness[i] != 1 << i || ring[i] != (i >= 4) {
            return Err(Error::InvalidPrior);
        }
    }
    let rows = table(cells)?;
    let cheap_radius = totals(&values(&rows, ring.map(u8::from)));
    let properties = std::array::from_fn(|flags| {
        let answers = witness.map(|mask| mask.trailing_zeros() as u8 & flags as u8);
        totals(&values(&rows, answers))
    });

    let mut questions = [[Value::default(); 3]; 128];
    let mut by_reading: Vec<_> = GROUPS
        .into_iter()
        .map(|(history, base, _)| Choice {
            history,
            base,
            question: 0,
            value: Value::default(),
        })
        .collect();
    for q in 1..=127u8 {
        let groups = values(&rows, witness.map(|mask| u8::from(mask & q != 0)));
        questions[usize::from(q)] = totals(&groups);
        // Keep the first maximizing ID. Both sides have already contributed,
        // so the question cannot depend on the old answer.
        for (c, v) in by_reading.iter_mut().zip(groups) {
            if q == 1 || v.full.declarations > c.value.full.declarations {
                c.question = q;
                c.value = v;
            }
        }
    }
    let by_goal = fit(&questions);
    let by_history =
        std::array::from_fn(|h| best(|q| u64::from(questions[q][h].full.declarations)));
    Ok(Summary {
        properties,
        questions,
        by_goal,
        by_reading,
        by_history,
        cheap_radius,
    })
}
