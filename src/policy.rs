//! Ranking, intervention choice and explicitly bounded exploration.

use crate::geometry::minimum;
use crate::{Action, Body, Error, Mode, Problem, Segment, SegmentId, Site, Stop, Tool};
use std::cmp::Reverse;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Purpose {
    Work,
    Repeat,
    Sense,
    Diagnostic,
    Prepare,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Decision {
    Take(Action, Purpose),
    Finish,
    Stop(Stop),
}

#[derive(PartialEq, Eq, PartialOrd, Ord)]
struct Rank {
    sum: u32,
    least: u32,
    depth: Reverse<u8>,
    segment: Reverse<SegmentId>,
}

/// Largest request that could be admitted by this individual hypothesis.
/// floor(g*(D-m-loss)/3) <= headroom iff g*(D-m-loss) <= 3*headroom+2.
pub(crate) fn limit_and_min(p: &Problem, seg: &Segment, h: Body, z: &[u8]) -> (u8, u8) {
    let sites = seg.support(h);
    let mut m = 16;
    let mut max_floor = 16;
    for s in sites {
        m = m.min(z[s.0]);
        max_floor = max_floor.min(p.bands()[s.0].hi);
    }
    (
        (m + h.loss() + (3 * (max_floor - m) + 2) / h.gain()).min(16),
        m,
    )
}

fn limit(p: &Problem, seg: &Segment, h: Body, z: &[u8]) -> u8 {
    limit_and_min(p, seg, h, z).0
}

/// Sum useful progress and find the smallest request that makes all of it.
/// All contributions are monotone in depth, including on nonuniform stock.
fn progress(p: &Problem, seg: &Segment, h: Body, z: &[u8], d: u8) -> (u32, u8) {
    let sites = seg.support(h);
    let m = minimum(sites, z);
    let t = h.result(m, d);
    let mut gain = 0;
    let mut need = 1;
    for &Site(i) in sites {
        let target = t.min(p.bands()[i].lo);
        if target > z[i] {
            gain += u32::from(target - z[i]);
            need = need.max(h.request(m, target));
        }
    }
    (gain, need)
}

fn separate(groups: &[u8], n: u32) -> u32 {
    (n * n - groups.iter().map(|g| g.count_ones().pow(2)).sum::<u32>()) / 2
}

impl Tool<'_> {
    /// Rank using only the supplied subset of the current explanation set.
    /// The repeat baseline has the same guard but its own nominal ranker.
    fn best(&self, mask: u8, scans: &mut u32) -> Option<Rank> {
        *scans += 1;
        let mut winner = None;
        for (id, seg) in self.problem.segments() {
            let matching = || self.worlds.iter().filter(|w| w.body.bit() & mask != 0);
            let d = matching()
                .map(|w| limit(self.problem, seg, w.body, &w.z))
                .min()?;
            if d == 0 {
                continue;
            }
            let (mut sum, mut least, mut depth) = (0, u32::MAX, 1);
            if let Some(nominal) = &self.nominal {
                (sum, depth) = progress(self.problem, seg, Body::ALL[0], &nominal.z, d);
                least = sum;
            } else {
                for w in matching() {
                    let (gain, needed) = progress(self.problem, seg, w.body, &w.z, d);
                    sum += gain;
                    least = least.min(gain);
                    depth = depth.max(needed);
                }
            }
            let rank = Rank {
                sum,
                least,
                depth: Reverse(depth),
                segment: Reverse(id),
            };
            if sum > 0 && winner.as_ref().is_none_or(|old| &rank > old) {
                winner = Some(rank)
            }
        }
        winner
    }

    pub(crate) fn max_gain(&self, mask: u8, scans: &mut u32) -> u32 {
        self.best(mask, scans).map_or(0, |r| r.sum)
    }

    fn probe(&self, gain: u32, scans: &mut u32) -> Option<Site> {
        let mask = self.mask();
        let n = mask.count_ones();
        let last = self.remaining() == 1;
        if n < 2 || (last && gain > 0) {
            return None;
        }
        let mut cache = [None; 256];
        let complete = self
            .worlds
            .iter()
            .filter(|w| w.complete(self.problem))
            .fold(0u8, |mask, w| mask | w.body.bit());
        let mut best = None;
        for i in 0..self.problem.bands().len() {
            let mut groups = [0u8; 17];
            for w in &self.worlds {
                groups[w.z[i] as usize] |= w.body.bit();
            }
            if groups.contains(&mask) {
                continue;
            }
            let split = separate(&groups, n);
            let nonempty = groups.into_iter().filter(|&g| g != 0);
            let score = if last {
                // With no further cut, only distinguishing completed branches helps.
                let done: u32 = nonempty
                    .filter(|&g| g & !complete == 0)
                    .map(u8::count_ones)
                    .sum();
                if done == 0 {
                    continue;
                }
                done
            } else {
                let after: u32 = nonempty
                    .map(|g| *cache[g as usize].get_or_insert_with(|| self.max_gain(g, scans)))
                    .sum();
                if gain > 0 && (after < 2 * gain || (after == 2 * gain && self.mode == Mode::Rate))
                {
                    continue;
                }
                after
            };
            let rank = (score, split, Reverse(Site(i)));
            if best.is_none_or(|old| rank > old) {
                best = Some(rank)
            }
        }
        best.map(|(_, _, Reverse(site))| site)
    }

    /// The reachability witness permits a sequence of positive increases of
    /// the minimum. Pick the largest attainable increment up to the requirement.
    fn prepare(&self) -> Option<Action> {
        let w = self.worlds.first()?;
        let i = self
            .problem
            .bands()
            .iter()
            .zip(&w.z)
            .position(|(b, &v)| b.lo > v)?;
        let id = self.problem.witness(Site(i), w.body)?;
        let sites = self.problem.segment(id)?.support(w.body);
        let m = minimum(sites, &w.z);
        let t = self.problem.bands()[i].lo.min(w.body.result(m, 16));
        Some(Action::Cut(id, w.body.request(m, t)))
    }

    /// No probe separates current stocks here. Prefer an informative endpoint,
    /// then differing successor stocks, then the least optional material loss.
    fn diagnostic(&self) -> Option<Action> {
        if self.remaining() < 2 || self.worlds.len() < 2 {
            return None;
        }
        let mut winner = None;
        for (id, seg) in self.problem.segments().filter(|(_, s)| s.is_dwell()) {
            let dmax = self
                .worlds
                .iter()
                .map(|w| limit(self.problem, seg, w.body, &w.z))
                .min()?;
            'candidate: for d in 1..=dmax {
                let mut readings = [0u8; 17];
                let mut outcomes = Vec::new();
                let mut removed = 0u32;
                let mut distinct = 0u32;
                for w in &self.worlds {
                    let sites = seg.support(w.body);
                    let t = w.body.result(minimum(sites, &w.z), d);
                    let mut changes = Vec::new();
                    for &s in sites {
                        if t > w.z[s.0] {
                            if self.problem.bands()[s.0].lo != 0 {
                                continue 'candidate;
                            }
                            removed += u32::from(t - w.z[s.0]);
                            changes.push((s, t));
                        }
                    }
                    let endpoint = w.z[seg.ends().1.0].max(t);
                    readings[endpoint as usize] |= w.body.bit();
                    distinct += outcomes.iter().filter(|&old| *old != changes).count() as u32;
                    outcomes.push(changes);
                }
                let immediate = separate(&readings, self.worlds.len() as u32);
                if distinct == 0 || (immediate == 0 && self.remaining() < 3) {
                    continue;
                }
                let rank = (
                    immediate,
                    distinct,
                    Reverse(removed),
                    Reverse(d),
                    Reverse(id),
                );
                if winner.is_none_or(|old| rank > old) {
                    winner = Some(rank)
                }
            }
        }
        winner.map(|(_, _, _, Reverse(d), Reverse(id))| Action::Cut(id, d))
    }

    pub fn choose(&self) -> Result<Decision, Error> {
        self.choose_counted(&mut 0)
    }

    /// Count calls to the maximum over eligible cuts, including probe lookahead.
    pub(crate) fn choose_counted(&self, scans: &mut u32) -> Result<Decision, Error> {
        if self.pending.is_some() {
            return Err(Error::OutOfSequence);
        }
        if let Some(f) = self.fault {
            return Ok(Decision::Stop(f));
        }
        if self.complete() {
            return Ok(Decision::Finish);
        }
        if self.remaining() == 0 {
            return Ok(Decision::Stop(Stop::Budget));
        }
        if let Some(action) = self.nominal.as_ref().and_then(|n| n.short)
            && self.admitted(action)
        {
            return Ok(Decision::Take(action, Purpose::Repeat));
        }
        let best = self.best(self.mask(), scans);
        if matches!(self.mode, Mode::Rate | Mode::Dual)
            && let Some(site) = self.probe(best.as_ref().map_or(0, |r| r.sum), scans)
        {
            return Ok(Decision::Take(Action::Probe(site), Purpose::Sense));
        }
        if let Some(rank) = best {
            let action = Action::Cut(rank.segment.0, rank.depth.0);
            return Ok(Decision::Take(action, Purpose::Work));
        }
        if matches!(self.mode, Mode::Dual | Mode::Prepared) {
            let mut possible = false;
            for w in &self.worlds {
                if self.problem.reachable(&w.z, w.body)? {
                    possible = true;
                    break;
                }
            }
            if !possible {
                return Ok(Decision::Stop(Stop::Infeasible));
            }
            if self.worlds.len() == 1 {
                if let Some(action) = self.prepare() {
                    return Ok(Decision::Take(action, Purpose::Prepare));
                }
            } else if let Some(action) = self.diagnostic() {
                return Ok(Decision::Take(action, Purpose::Diagnostic));
            }
        }
        Ok(Decision::Stop(Stop::Stalled))
    }
}
