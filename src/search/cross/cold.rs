//! Enumerate the different partitions a fresh job can leave after two decisions.
//! A future payoff can value a partition differently on the very next job.
use super::{First, Group, last_choices};
use crate::search::{Catalogue, Continuation, Plan, code};
use crate::{Action, Error, Site};
use std::collections::BTreeMap;

/// Lowest member index in bits [3i,3i+3) for body i. Valid only for
/// blank stock, the full eight-body prior and two exact observations.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct ColdPartition(u32);

impl ColdPartition {
    /// The 43 complete partitions allowed by the observation law.
    /// A particular goal may exclude some of them.
    pub fn new(number: u32) -> Option<Self> {
        if number >= 1 << 24 {
            return None;
        }
        let result = Self(number);
        let masks = result.masks();
        // Nonempty slots must be owned by their first member.
        for (i, &m) in masks.iter().enumerate() {
            if m != 0
                && (m.trailing_zeros() as usize != i
                    || !(m.is_power_of_two()
                        || matches!(
                            m,
                            6 | 12 | 17 | 34 | 68 | 96 | 102 | 136 | 192 | 196 | 204 | 238 | 255
                        )))
            {
                return None;
            }
        }
        // A radius split on 102 always gives both pairs. Keeping the two
        // narrow weak members together as 12 forces 192 on the wide side.
        if masks.contains(&6) != masks.contains(&96)
            || (masks.contains(&12) && !masks.contains(&192))
        {
            return None;
        }
        Some(result)
    }

    pub fn number(self) -> u32 {
        self.0
    }

    /// A group's bit set is stored in its owner's slot. Other slots are zero.
    pub fn masks(self) -> [u8; 8] {
        let mut out = [0; 8];
        for i in 0..8 {
            out[((self.0 >> (3 * i)) & 7) as usize] |= 1 << i;
        }
        out
    }
}

fn pack(leaves: &[u8; 8]) -> u32 {
    let mut result = 0;
    for &m in leaves.iter().take_while(|&&m| m != 0) {
        let first = m.trailing_zeros();
        let mut rest = m;
        while rest != 0 {
            result |= first << (3 * rest.trailing_zeros());
            rest &= rest - 1;
        }
    }
    result
}

/// All possible optimal declaration counts by final partition at a fixed
/// opening. Some different openings induce the same conditional values.
pub struct ColdStart {
    /// Zero for free stop. Otherwise the earliest equivalent physical command.
    pub code: u32,
    pub count: u32,
    pub values: Vec<(ColdPartition, u32)>,
    pub legal_seconds: u32,
}

pub struct ColdMenu {
    pub starts: Vec<ColdStart>,
    /// Full secondary tie order within each partition. Rows are in key order.
    pub plans: Vec<(ColdPartition, Plan)>,
}

struct Gather {
    winners: BTreeMap<ColdPartition, Plan>,
    starts: Vec<ColdStart>,
}

impl Gather {
    fn new(stop: Plan) -> Self {
        let together = ColdPartition(0);
        let start = ColdStart {
            code: 0,
            count: 1,
            values: vec![(together, stop.score.declarations)],
            legal_seconds: 0,
        };
        Self {
            winners: BTreeMap::from([(together, stop)]),
            starts: vec![start],
        }
    }

    fn add(&mut self, first: &First, command: u32, count: u32) -> Result<(), Error> {
        let mut values = BTreeMap::new();
        let mut plan = Plan {
            first: Some(first.action),
            branches: Vec::with_capacity(first.groups.len()),
            score: first.cost,
            legal_seconds: first.legal_seconds,
        };
        // Mixed-radix iteration in ascending command order, last reading
        // varying fastest. The first occurrence wins a complete tie.
        let products = first
            .groups
            .iter()
            .map(|g| g.choices.len())
            .product::<usize>();
        if !(1..=20).contains(&products) {
            return Err(Error::InvalidPrior);
        }
        for ordinal in 0..products {
            let mut stride = products;
            let mut number = 0;
            plan.score = first.cost;
            plan.branches.clear();
            for group in &first.groups {
                stride /= group.choices.len();
                let last = &group.choices[(ordinal / stride) % group.choices.len()];
                plan.score.add(last.score);
                number |= pack(&last.leaves);
                plan.branches.push(Continuation {
                    reading: group.reading,
                    mask: group.mask,
                    second: last.action,
                });
            }
            let partition = ColdPartition::new(number).ok_or(Error::InvalidPrior)?;
            let d = values.entry(partition).or_insert(0);
            *d = plan.score.declarations.max(*d);
            match self.winners.get_mut(&partition) {
                Some(current) if plan.score.key() > current.score.key() => {
                    current.clone_from(&plan)
                }
                None => {
                    self.winners.insert(partition, plan.clone());
                }
                _ => {}
            }
        }
        self.starts.push(ColdStart {
            code: command,
            count,
            values: values.into_iter().collect(),
            legal_seconds: first.legal_seconds,
        });
        Ok(())
    }
}

impl Catalogue<'_, '_> {
    /// Only a fresh, unfinished goal with two slots and every body possible.
    /// Include the dominated class of probes on blank stock to preserve
    /// opening identities for tests where later information is revealed.
    pub fn cold_menu(&self) -> Result<ColdMenu, Error> {
        if self.tool.spent() != 0
            || self.tool.mask() != 255
            || self.tool.remaining() != 2
            || self.stop.remaining == 0
            || self.tool.worlds.iter().any(|w| w.z.iter().any(|&v| v != 0))
        {
            return Err(Error::InvalidPrior);
        }
        let p = self.tool.problem;
        let mut all = Gather::new(self.stop());
        let probe = Action::Probe(Site(0));
        let members = self.tool.worlds.iter().collect::<Vec<_>>();
        let (choices, legal_seconds) = last_choices(p, &members, true);
        let blank = First {
            action: probe,
            cost: self.opening_cost(probe),
            legal_seconds,
            groups: vec![Group {
                reading: 0,
                mask: 255,
                choices,
            }],
        };
        all.add(&blank, code(p, probe), p.bands().len() as u32)?;
        let mut counts = vec![0; self.proposals.len()];
        for &idx in self.aliases.values() {
            counts[idx] += 1;
        }
        for (first, n) in self.frontier().openings.iter().zip(counts) {
            all.add(first, code(p, first.action), n)?;
        }
        Ok(ColdMenu {
            plans: all.winners.into_iter().collect(),
            starts: all.starts,
        })
    }
}
