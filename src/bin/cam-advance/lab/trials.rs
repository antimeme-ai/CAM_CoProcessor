//! Commit each message's decision before computing the privileged comparator.
use super::{hybrid::Estimate, invalid};
use crate::goals::{Grid, Task};
use crate::live::{alternatives, select, valid};
use crate::physical::{Execution, MASKS, Piece, cold, full, replay};
use crate::student::Student;
use cam_coprocessor::life::Trial;
use cam_coprocessor::search::{Catalogue, Outcome, Plan, code};
use cam_coprocessor::{Action, Body, Problem, Site};
use std::io;

fn short(out: &mut Vec<u8>, n: u32) -> io::Result<()> {
    out.extend(u16::try_from(n).map_err(|_| invalid())?.to_le_bytes());
    Ok(())
}

struct Tree {
    tag: u8,
    plan: Plan,
    actual: Execution,
}

impl Tree {
    fn run(tag: u8, p: &Problem, job: u64, prior: u8, plan: Plan) -> io::Result<Self> {
        let actual = valid(replay(p, job, prior, &plan))?;
        if actual.total != plan.score {
            return Err(invalid());
        }
        Ok(Self { tag, plan, actual })
    }

    fn emit(&self, p: &Problem, out: &mut Vec<u8>) -> io::Result<()> {
        let number = |a: Option<Action>| a.map_or(0, |action| code(p, action));
        out.push(self.tag);
        short(out, number(self.plan.first))?;
        out.push(self.plan.branches.len() as u8);
        for b in &self.plan.branches {
            out.extend([b.reading, b.mask]);
            short(out, number(b.second))?;
        }
        for (h, t) in &self.actual.trials {
            emit_trial(&self.plan, p, *h, t, out)?;
        }
        Ok(())
    }

    // Only the evaluator can inspect these per-body records. Join once for
    // each A trial, so a group with two survivors contributes two bodies.
    fn accepted(&self, next: &[Tree]) -> io::Result<i64> {
        let mut total = i64::from(self.actual.total.declarations);
        for (h, t) in &self.actual.trials {
            let last = next
                .iter()
                .find(|tree| tree.tag == t.mask)
                .ok_or_else(invalid)?;
            let (_, trial) = last
                .actual
                .trials
                .iter()
                .find(|(body, _)| body == h)
                .ok_or_else(invalid)?;
            total += i64::from(trial.declared);
        }
        Ok(total)
    }
}

/// Render only after the paid trial. Reconstruct the display surface with
/// the same physical law and verify every sampled value and final survey.
fn emit_trial(plan: &Plan, p: &Problem, h: Body, t: &Trial, out: &mut Vec<u8>) -> io::Result<()> {
    out.extend([
        h.bit().trailing_zeros() as u8 + 1,
        t.steps,
        t.mask,
        u8::from(t.declared),
    ]);
    short(out, t.score.remaining)?;
    short(out, t.score.lost)?;
    short(out, t.score.optional)?;
    let mut surface = p.blank();
    let mut action = plan.first;
    for i in 0..usize::from(t.steps) {
        let a = action.ok_or_else(invalid)?;
        let (start, end, depth, support) = match a {
            Action::Probe(s) => (s, s, 0, &[] as &[Site]),
            Action::Cut(id, d) => {
                let segment = p.segment(id).ok_or_else(invalid)?;
                let (s, e) = segment.ends();
                (s, e, d, segment.support(h))
            }
        };
        if code(p, a) != t.codes[i] || valid(p.apply(&mut surface, h, a))? != t.readings[i] {
            return Err(invalid());
        }
        short(out, t.codes[i])?;
        out.extend([
            start.0 as u8,
            end.0 as u8,
            depth,
            t.readings[i],
            t.masks[i],
            support.len() as u8,
        ]);
        out.extend(support.iter().map(|s| s.0 as u8));
        out.extend_from_slice(&surface);
        action = if i == 0 {
            plan.branches
                .iter()
                .find(|b| b.reading == t.readings[i] && b.mask == t.masks[i])
                .ok_or_else(invalid)?
                .second
        } else {
            None
        };
    }
    if action.is_some() || valid(p.score(&surface))? != t.score {
        return Err(invalid());
    }
    Ok(())
}

pub(super) fn solve(
    out: &mut Vec<u8>,
    a: Task,
    (label, original): (u32, &Grid),
    q: &Problem,
    student: &Student,
    forecasts: &[Estimate],
) -> io::Result<()> {
    let p = valid(Problem::new(25, 9, a.grid().to_vec()))?;
    let first = Piece::First.job(a.id);
    let frontier = alternatives(&p, first)?;
    let mut before = Vec::new();
    for (k, &row) in student.table.iter().enumerate().filter(|(_, r)| r.active()) {
        before.push(Tree::run(k as u8, &p, first, 255, select(&frontier, row))?);
    }

    let second = Piece::Second.job(label);
    let mut future = [Outcome::default(); 256];
    let mut after = Vec::new();
    for (i, mask) in MASKS.into_iter().enumerate() {
        let prior = valid(cold(q, mask, second))?;
        let catalogue = valid(Catalogue::new(&prior))?;
        let (plan, _) = valid(full(&catalogue))?;
        let tree = Tree::run(mask, q, second, mask, plan)?;
        let d = tree.actual.total.declarations;
        if forecasts
            .iter()
            .filter_map(|f| f.exact.as_ref())
            .any(|counts| d != u32::from(counts[i]))
        {
            return Err(io::Error::other(
                "Disconnected forecast and full simulation disagree",
            ));
        }
        future[usize::from(mask)].declarations = d;
        after.push(tree)
    }
    // Only declarations enter the future key. Break ties on A alone.
    let (plan, key) = frontier.select(&future, 1);
    let privileged = Tree::run(8, &p, first, 255, plan)?;
    if privileged.accepted(&after)? != key[0] {
        return Err(invalid());
    }
    for t in &before {
        if t.accepted(&after)? > key[0] {
            return Err(invalid());
        }
    }
    before.push(privileged);
    for job in [&p, q] {
        out.extend(job.bands().iter().flat_map(|band| [band.lo, band.hi]));
    }
    out.extend(original.iter().map(|band| band.hi));
    for tree in before {
        tree.emit(&p, out)?
    }
    for tree in after {
        tree.emit(q, out)?
    }
    Ok(())
}
