//! Reuse a first piece's admissible choices across different future goals.

mod cold;
pub use cold::{ColdMenu, ColdPartition, ColdStart};

use super::{Catalogue, Continuation, Outcome, Plan, code, terminal};
use crate::tool::World;
use crate::{Action, Problem};

type Key = [i64; 5];

/// Owned alternatives for this exact observer state. The winning plan still
/// needs to go through the ordinary proposal and commitment checks.
pub struct Frontier {
    root: u8,
    stop: Plan,
    openings: Vec<First>,
}

struct First {
    action: Action,
    cost: Outcome,
    groups: Vec<Group>,
    legal_seconds: u32,
}

struct Group {
    reading: u8,
    mask: u8,
    choices: Vec<Last>,
}

struct Last {
    action: Option<Action>,
    score: Outcome,
    leaves: [u8; 8],
}

// Name each class by its first occurrence in body order. Relabeling the
// readings therefore preserves this key. Unused slots contain zero.
fn partition(group: &[&World], readings: &[u8]) -> [u8; 8] {
    let mut indices = [8u8; 17];
    let mut masks = [0; 8];
    let mut size = 0;
    for (world, &y) in group.iter().zip(readings) {
        let i = &mut indices[usize::from(y)];
        if *i == 8 {
            *i = size;
            size += 1;
        }
        masks[usize::from(*i)] |= world.body.bit();
    }
    masks
}

fn last_choices(p: &Problem, group: &[&World], can_act: bool) -> (Vec<Last>, u32) {
    let mut choices: Vec<Last> = Vec::new();
    let order = |a: Option<Action>| a.map_or(0, |a| code(p, a));
    let count = terminal::visit::<true>(p, group, can_act, |action, score, readings| {
        let leaves = partition(group, readings);
        // Same identifier partition means the very same future term.
        let candidate = Last {
            action,
            score,
            leaves,
        };
        if let Some(old) = choices.iter_mut().find(|x| x.leaves == leaves) {
            if score.key() > old.score.key()
                || (score.key() == old.score.key() && order(action) < order(old.action))
            {
                *old = candidate;
            }
        } else {
            choices.push(candidate);
        }
    });
    // The local winner for a partition may have replaced an earlier code.
    choices.sort_unstable_by_key(|x| order(x.action));
    (choices, count)
}

impl Catalogue<'_, '_> {
    /// Precompute exact options for one or two remaining interactions.
    pub fn frontier(&self) -> Frontier {
        let mut openings = Vec::with_capacity(self.proposals.len());
        for row in &self.proposals {
            let mut first = First {
                action: row.action,
                cost: self.opening_cost(row.action),
                groups: Vec::with_capacity(row.branches.len()),
                legal_seconds: 0,
            };
            self.for_each_group(row, |b, members| {
                let (choices, count) =
                    last_choices(self.tool.problem, members, self.tool.remaining() == 2);
                first.legal_seconds += count;
                first.groups.push(Group {
                    reading: b.reading,
                    mask: b.mask,
                    choices,
                });
            });
            openings.push(first);
        }
        Frontier {
            root: self.tool.mask(),
            stop: self.stop(),
            openings,
        }
    }
}

fn add(key: &mut Key, rhs: Key) {
    for (x, y) in key.iter_mut().zip(rhs) {
        *x += y;
    }
}

fn price(now: Outcome, scale: u32, leaves: &[u8], future: &[Outcome; 256]) -> Key {
    let mut key = now.key().map(|x| x * i64::from(scale));
    for &mask in leaves {
        if mask == 0 {
            break;
        }
        add(&mut key, future[usize::from(mask)].key());
    }
    key
}

impl Frontier {
    /// Sorted unique nonempty supports at which the next blank can start.
    /// This includes the root support for free stop.
    pub fn masks(&self) -> Vec<u8> {
        let mut used = [false; 256];
        used[usize::from(self.root)] = true;
        for first in &self.openings {
            for group in &first.groups {
                for choice in &group.choices {
                    for mask in choice.leaves.into_iter().take_while(|&m| m != 0) {
                        used[usize::from(mask)] = true;
                    }
                }
            }
        }
        (1..=u8::MAX).filter(|&m| used[usize::from(m)]).collect()
    }

    /// Return the local plan and the combined signed key. Each future entry
    /// already sums the outcomes over its bodies and all `scale` future goals.
    /// Unreachable entries, including zero, are ignored.
    ///
    /// Every positive u32 scale is safe. Local terms are at most
    /// 8 × 255² × 16. At most eight disjoint leaves add one u32 each.
    ///
    /// # Panics
    /// Panics if `scale` is zero.
    pub fn select(&self, future: &[Outcome; 256], scale: u32) -> (Plan, [i64; 5]) {
        assert!(scale > 0, "scale must be positive");
        let mut best = self.stop.clone();
        let mut key = price(best.score, scale, &[self.root], future);
        let mut branches = Vec::with_capacity(8);
        // Stop and requests are in canonical order at both levels.
        for first in &self.openings {
            let mut score = first.cost;
            let mut total = price(score, scale, &[], future);
            branches.clear();
            for group in &first.groups {
                let mut winner = &group.choices[0];
                let mut value = price(winner.score, scale, &winner.leaves, future);
                for other in &group.choices[1..] {
                    let v = price(other.score, scale, &other.leaves, future);
                    if v > value {
                        winner = other;
                        value = v;
                    }
                }
                add(&mut total, value);
                score.add(winner.score);
                branches.push(Continuation {
                    reading: group.reading,
                    mask: group.mask,
                    second: winner.action,
                });
            }
            if total > key {
                key = total;
                best.first = Some(first.action);
                best.score = score;
                best.legal_seconds = first.legal_seconds;
                best.branches.clone_from(&branches);
            }
        }
        (best, key)
    }
}
