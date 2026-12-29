//! The last paid interaction. Compute its consequence without allocating
//! a full surface for every candidate.

use super::{Outcome, code};
use crate::policy::limit_and_min;
use crate::tool::World;
use crate::{Action, Problem, Site};

/// Number of pairs that would be certified, after grouping by reading.
/// A physically complete member of a mixed group is still uncertain.
fn declared(readings: &[u8; 8], done: u8, n: usize) -> u32 {
    if done == 0 {
        return 0;
    }
    let mut unfinished = 0u32;
    for (i, &y) in readings[..n].iter().enumerate() {
        if done & (1 << i) == 0 {
            unfinished |= 1 << y;
        }
    }
    readings[..n]
        .iter()
        .filter(|&&y| unfinished & (1 << y) == 0)
        .count() as u32
}

pub(super) fn solve(
    p: &Problem,
    group: &[&World],
    can_act: bool,
) -> (Option<Action>, Outcome, u32) {
    let mut winner = None;
    let mut best = Outcome::default();
    let count = visit::<false>(p, group, can_act, |action, now, _| {
        let replace = match action {
            None => true,
            Some(Action::Probe(_)) => now.declarations > best.declarations,
            Some(cut) => {
                now.key() > best.key()
                    || (now.key() == best.key()
                        && winner.is_some_and(|prev| code(p, cut) < code(p, prev)))
            }
        };
        if replace {
            winner = action;
            best = now;
        }
    });
    (winner, best, count)
}

/// Visit free stop, probes and material-changing cuts. Count every admitted
/// paid request including aliases. A constant reading encodes unsplit stop.
pub(super) fn visit<const FUTURE: bool>(
    p: &Problem,
    group: &[&World],
    can_act: bool,
    mut emit: impl FnMut(Option<Action>, Outcome, &[u8]),
) -> u32 {
    let n = group.len();
    let mut left = [0u32; 8];
    let mut initial = Outcome::default();
    let mut done = 0u8;
    for (i, w) in group.iter().enumerate() {
        let score = p.score(&w.z).unwrap();
        left[i] = score.remaining;
        initial.remaining += score.remaining;
        initial.optional += score.optional;
        if score.remaining == 0 {
            done |= 1 << i;
        }
    }
    initial.passes = done.count_ones();
    if initial.remaining == 0 {
        initial.declarations = n as u32;
    }
    let mut readings = [0u8; 8];
    emit(None, initial, &readings[..n]);
    if !can_act || initial.remaining == 0 {
        return 0;
    }

    // Without a future a probe can only distinguish pieces that already
    // conform. For a later blank the partition itself can be valuable.
    let mut count = p.bands().len() as u32;
    if FUTURE || done != 0 {
        for j in 0..p.bands().len() {
            for (i, w) in group.iter().enumerate() {
                readings[i] = w.z[j];
            }
            let now = Outcome {
                declarations: declared(&readings, done, n),
                interactions: n as u32,
                probes: n as u32,
                ..initial
            };
            emit(Some(Action::Probe(Site(j))), now, &readings[..n]);
        }
    }

    let mut floors = [0u8; 8];
    for (id, segment) in p.segments() {
        let mut cap = 16;
        let mut first = 19;
        for (i, w) in group.iter().enumerate() {
            let (limit, m) = limit_and_min(p, segment, w.body, &w.z);
            cap = cap.min(limit);
            if cap == 0 {
                break;
            }
            first = first.min(w.body.request(m, m + 1));
            floors[i] = m;
        }
        count += u32::from(cap);
        // Below the first possible change the endpoint is exactly a probe,
        // whose canonical code is lower, even if its reading is informative.
        for d in first..=cap {
            let mut now = Outcome {
                interactions: n as u32,
                ..initial
            };
            let mut complete = 0u8;
            let last = segment.ends().1.0;
            for (i, w) in group.iter().enumerate() {
                let t = w.body.result(floors[i], d);
                readings[i] = w.z[last].max(t);
                let mut gain = 0;
                let mut taken = 0;
                if t > floors[i] {
                    for &Site(j) in segment.support(w.body) {
                        let old = w.z[j];
                        taken += u32::from(t.saturating_sub(old));
                        gain += u32::from(t.min(p.bands()[j].lo).saturating_sub(old));
                    }
                }
                now.remaining -= gain;
                now.optional += taken - gain;
                if left[i] == gain {
                    complete |= 1 << i;
                }
            }
            now.passes = complete.count_ones();
            now.declarations = declared(&readings, complete, n);
            emit(Some(Action::Cut(id, d)), now, &readings[..n]);
        }
    }
    count
}
