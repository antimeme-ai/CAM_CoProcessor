//! Exact finite feedback trees for one or two remaining interactions.
//! The ordering of candidate scores has no bearing on admission.

mod cross;
mod summary;
mod terminal;

use crate::policy::limit_and_min;
use crate::tool::World;
use crate::{Action, Error, Mode, Problem, Site, Tool};
pub use cross::{ColdMenu, ColdPartition, ColdStart, Frontier};
use std::collections::HashMap;
use summary::{Map, View};

/// Canonical positive code within a problem. Zero is reserved for stop.
pub fn code(p: &Problem, a: Action) -> u32 {
    if p.sample(a).is_err() {
        return 0;
    }
    match a {
        Action::Probe(s) => (s.0 + 1) as u32,
        Action::Cut(id, d) => {
            (1 + p.bands().len() + usize::from(d - 1) * p.segments().len() + id.0) as u32
        }
    }
}

/// Additive counts over surviving body and surface pairs. Optional removal
/// includes stock already removed at the start of the decision.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Outcome {
    pub declarations: u32,
    pub passes: u32,
    pub remaining: u32,
    pub interactions: u32,
    pub optional: u32,
    pub probes: u32,
}

impl Outcome {
    pub fn key(self) -> [i64; 5] {
        [
            self.declarations.into(),
            self.passes.into(),
            -i64::from(self.remaining),
            -i64::from(self.interactions),
            -i64::from(self.optional),
        ]
    }

    /// Add bounded counts component by component. Each sum must fit in
    /// `u32`. Widen before aggregating larger experiments or scaled values.
    pub fn add(&mut self, other: Self) {
        self.declarations += other.declarations;
        self.passes += other.passes;
        self.remaining += other.remaining;
        self.interactions += other.interactions;
        self.optional += other.optional;
        self.probes += other.probes;
    }
}

#[derive(Clone, Copy, Debug)]
pub struct Branch {
    pub reading: u8,
    pub mask: u8,
    pub x: [f64; 12],
}

#[derive(Debug)]
pub struct Opening {
    pub action: Action,
    pub code: u32,
    /// Total gain, minimum gain, separated pairs, worlds with ≤1 patch left.
    pub rank: [u32; 4],
    pub u: [f64; 9],
    pub branches: Vec<Branch>,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Continuation {
    pub reading: u8,
    pub mask: u8,
    pub second: Option<Action>,
}

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Plan {
    pub first: Option<Action>,
    pub branches: Vec<Continuation>,
    pub score: Outcome,
    /// All admitted raw second requests, including dominated aliases.
    pub legal_seconds: u32,
}

/// A catalogue borrows its observer. Committing a new action requires
/// releasing that borrow and rebuilding the openings for the next state.
pub struct Catalogue<'s, 'p> {
    tool: &'s Tool<'p>,
    pub x: [f64; 12],
    pub admitted: u32,
    proposals: Vec<Opening>,
    aliases: HashMap<u32, usize>,
    stop: Outcome,
}

fn after(p: &Problem, worlds: &[World], a: Action) -> Vec<World> {
    let mut next = worlds.to_vec();
    for world in &mut next {
        p.apply(&mut world.z, world.body, a)
            .expect("catalogue action");
    }
    next
}

/// Index by the actual set partition and sparse successor deltas, with
/// body identity retained. Numeric readings may differ among aliases.
#[derive(Hash, PartialEq, Eq)]
struct Signature {
    partition: [u8; 8],
    changes: Vec<u32>,
}

struct Build<'a> {
    map: Map,
    before: &'a [View],
    seen: HashMap<Signature, usize>,
}

impl<'s, 'p> Catalogue<'s, 'p> {
    pub fn new(tool: &'s Tool<'p>) -> Result<Self, Error> {
        if tool.mode != Mode::Dual
            || tool.pending.is_some()
            || tool.fault.is_some()
            || !tool.exact_history
            || !(1..=2).contains(&tool.remaining())
        {
            return Err(Error::OutOfSequence);
        }
        let p = tool.problem;
        let map = Map::new(p);
        let before = map.views(p, &tool.worlds);
        let x = summary::state(&before, tool.mask());
        let refs = tool.worlds.iter().collect::<Vec<_>>();
        let (_, stop, _) = terminal::solve(p, &refs, false);
        let mut cat = Self {
            tool,
            x,
            stop,
            admitted: 0,
            proposals: Vec::new(),
            aliases: HashMap::new(),
        };
        if stop.remaining == 0 {
            return Ok(cat);
        }
        let mut builder = Build {
            map,
            before: &before,
            seen: HashMap::new(),
        };
        cat.admitted = p.bands().len() as u32;
        for i in 0..p.bands().len() {
            cat.insert(&mut builder, Action::Probe(Site(i)), &tool.worlds);
        }

        // Generate in depth-major order. If no pair can change, the raw
        // cut is the endpoint probe. Retain the mapping if it distinguishes.
        let mut depths: [Vec<_>; 17] = Default::default();
        for (id, segment) in p.segments() {
            let (mut cap, mut first) = (16, 19);
            for w in &tool.worlds {
                let (limit, m) = limit_and_min(p, segment, w.body, &w.z);
                cap = cap.min(limit);
                if cap == 0 {
                    break;
                }
                first = first.min(w.body.request(m, m + 1));
            }
            cat.admitted += u32::from(cap);
            if cap == 0 {
                continue;
            }
            if first > 1
                && let Some(alias) = cat.index(Action::Probe(segment.ends().1))
            {
                for d in 1..first.min(cap + 1) {
                    cat.aliases.insert(code(p, Action::Cut(id, d)), alias);
                }
            }
            for d in first..=cap {
                depths[usize::from(d)].push(Action::Cut(id, d));
            }
        }
        for a in depths.into_iter().flatten() {
            let next = after(p, &tool.worlds, a);
            cat.insert(&mut builder, a, &next);
        }
        Ok(cat)
    }

    fn insert(&mut self, b: &mut Build<'_>, a: Action, next: &[World]) {
        let p = self.tool.problem;
        let site = p.sample(a).unwrap();
        let mut groups = [0u8; 17];
        for w in next {
            groups[w.z[site.0] as usize] |= w.body.bit();
        }
        if matches!(a, Action::Probe(_)) && groups.contains(&self.tool.mask()) {
            return;
        }
        let mut key = Signature {
            partition: [0; 8],
            changes: Vec::new(),
        };
        for (i, w) in next.iter().enumerate() {
            key.partition[i] = groups[w.z[site.0] as usize];
            if let Action::Cut(id, _) = a {
                let before = &self.tool.worlds[i].z;
                for &Site(j) in p.segment(id).unwrap().support(w.body) {
                    if before[j] != w.z[j] {
                        let slot = i * p.bands().len() + j;
                        key.changes.push((slot * 17 + usize::from(w.z[j])) as u32);
                    }
                }
            }
        }
        let idx = *b.seen.entry(key).or_insert_with(|| {
            let views = b.map.views(p, next);
            let row = summary::offer(p, a, b.before, &views, &groups);
            self.proposals.push(row);
            self.proposals.len() - 1
        });
        self.aliases.insert(code(p, a), idx);
    }

    pub fn openings(&self) -> &[Opening] {
        &self.proposals
    }
    /// None also covers dominated no-op requests and invalid commands.
    pub fn index(&self, action: Action) -> Option<usize> {
        self.aliases.get(&code(self.tool.problem, action)).copied()
    }
    pub fn stop(&self) -> Plan {
        Plan {
            first: None,
            branches: Vec::new(),
            score: self.stop,
            legal_seconds: 0,
        }
    }

    fn opening_cost(&self, action: Action) -> Outcome {
        let count = self.tool.worlds.len() as u32;
        Outcome {
            interactions: count,
            probes: if matches!(action, Action::Probe(_)) {
                count
            } else {
                0
            },
            ..Default::default()
        }
    }

    fn for_each_group(&self, row: &Opening, mut visit: impl FnMut(&Branch, &[&World])) {
        let next = after(self.tool.problem, &self.tool.worlds, row.action);
        let mut members = Vec::with_capacity(next.len());
        for b in &row.branches {
            members.clear();
            members.extend(next.iter().filter(|w| w.body.bit() & b.mask != 0));
            visit(b, &members);
        }
    }

    pub fn expand(&self, index: usize) -> Result<Plan, Error> {
        let row = self.proposals.get(index).ok_or(Error::InvalidAction)?;
        let mut score = self.opening_cost(row.action);
        let mut legal_seconds = 0;
        let mut branches = Vec::with_capacity(row.branches.len());
        self.for_each_group(row, |b, members| {
            let (second, value, work) =
                terminal::solve(self.tool.problem, members, self.tool.remaining() == 2);
            score.add(value);
            legal_seconds += work;
            branches.push(Continuation {
                reading: b.reading,
                mask: b.mask,
                second,
            });
        });
        Ok(Plan {
            first: Some(row.action),
            branches,
            score,
            legal_seconds,
        })
    }

    /// Exhaustive reference, using the same two-stage estimator as a shortlist.
    pub fn best(&self) -> Plan {
        let mut best = self.stop();
        for i in 0..self.proposals.len() {
            let other = self.expand(i).unwrap();
            if other.score.key() > best.score.key() {
                best = other;
            }
        }
        best
    }
}

impl Catalogue<'_, '_> {
    /// Promoted opening codes for Dual and the completion test, followed
    /// by the actual counts of progress scans for those two policies.
    pub fn challengers(&self) -> [u32; 4] {
        let baseline =
            |scans: &mut u32| match self.tool.choose_counted(scans).expect("idle observer") {
                crate::Decision::Take(a, _) => self.index(a).map_or(0, |i| self.proposals[i].code),
                _ => 0,
            };
        let mut d = 0;
        let dual = baseline(&mut d);
        let mut c = 0;
        if self.tool.remaining() == 2
            && self.stop.remaining > 0
            && self.tool.max_gain(self.tool.mask(), &mut c) < self.stop.remaining
        {
            let mut cache = [None; 256];
            for probe in self
                .proposals
                .iter()
                .take_while(|r| matches!(r.action, Action::Probe(_)))
            {
                let after = probe
                    .branches
                    .iter()
                    .map(|b| {
                        *cache[b.mask as usize]
                            .get_or_insert_with(|| self.tool.max_gain(b.mask, &mut c))
                    })
                    .sum::<u32>();
                if after == self.stop.remaining {
                    return [dual, probe.code, d, c];
                }
            }
        }
        let certificate = baseline(&mut c);
        [dual, certificate, d, c]
    }
}
