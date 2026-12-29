//! Predictions on untouched stock. Only positive legal contacts can do work.
//! Their entire footprint lies within one four-connected positive region.
use crate::goals::SITES;
use crate::live::valid;
use crate::physical::MASKS;
use cam_coprocessor::{Action, Body, Problem, SegmentId, Site};
use std::io;

struct Path {
    ceilings: [u8; 2],
    covered: [Vec<u8>; 2],
}

#[derive(Default)]
pub(super) struct Patch {
    needs: Vec<u8>,
    paths: Vec<Path>,
}

pub(super) fn work(p: &Problem) -> Vec<Patch> {
    let bands = p.bands();
    let mut label = [0; SITES];
    let mut regions = Vec::new();
    // Seeding at required sites excludes detached islands with no work.
    for (start, band) in bands.iter().enumerate() {
        if band.lo == 0 || label[start] != 0 {
            continue;
        }
        let id = regions.len() + 1;
        let mut patch = Patch::default();
        let mut stack = vec![start];
        label[start] = id;
        while let Some(i) = stack.pop() {
            if bands[i].lo != 0 {
                patch.needs.push(bands[i].lo);
            }
            let west = if i % 25 > 0 { i - 1 } else { i };
            let east = if i % 25 < 24 { i + 1 } else { i };
            for j in [i.wrapping_sub(25), i + 25, west, east] {
                if j >= SITES || label[j] != 0 || bands[j].hi == 0 {
                    continue;
                }
                label[j] = id;
                stack.push(j);
            }
        }
        regions.push(patch);
    }
    if regions.len() > 2 {
        return regions;
    }
    for (_, segment) in p.segments() {
        let start = segment.ends().0;
        let id = label[start.0];
        if id == 0 {
            continue;
        }
        let feet = [Body::ALL[0], Body::ALL[4]].map(|h| segment.support(h));
        let ceilings = feet.map(|foot| {
            foot.iter()
                .map(|&Site(i)| bands[i].hi)
                .min()
                .expect("nonempty path")
        });
        if ceilings == [0, 0] {
            continue;
        }
        // When the ceiling is zero, nothing here can contribute useful depth.
        let covered = feet.map(|foot| {
            foot.iter()
                .filter_map(|&Site(i)| (label[i] == id && bands[i].lo > 0).then_some(bands[i].lo))
                .collect()
        });
        regions[id - 1].paths.push(Path { ceilings, covered });
    }
    regions
}

impl Patch {
    pub(super) fn descriptor(&self) -> [u16; 98] {
        let mut x = [0u16; 98];
        x[96] = self.needs.iter().map(|&d| u16::from(d)).sum();
        for path in &self.paths {
            for depth in 1..=path.ceilings[0] {
                let [narrow, wide] = [0, 1].map(|r| {
                    if path.ceilings[r] < depth {
                        return 0;
                    }
                    path.covered[r]
                        .iter()
                        .map(|&d| u16::from(d.min(depth)))
                        .sum::<u16>()
                });
                let pos = 3 * usize::from(depth - 1);
                for (j, gain) in [narrow, wide, narrow.min(wide)].into_iter().enumerate() {
                    x[pos + j] = x[pos + j].max(gain);
                }
            }
        }
        x
    }

    fn actions(&self, responses: &[Fresh]) -> Vec<Contact> {
        let mut signatures = self
            .paths
            .iter()
            .map(|path| {
                let hits = [0, 1].map(|r| path.covered[r].len() == self.needs.len());
                (path.ceilings, hits)
            })
            .collect::<Vec<_>>();
        signatures.sort_unstable();
        signatures.dedup();
        let target = *self.needs.iter().max().expect("required patch");
        let mut actions = Vec::new();
        for (caps, hits) in signatures {
            for response in responses {
                let mut allowed = 0;
                let mut done = 0;
                for (body, y) in Body::ALL.into_iter().zip(response.readings) {
                    let r = usize::from(body.radius() - 1);
                    if y <= caps[r] {
                        allowed |= body.bit();
                        if hits[r] && y >= target {
                            done |= body.bit()
                        }
                    }
                }
                if done != 0 {
                    actions.push(Contact {
                        allowed,
                        done,
                        groups: response.groups,
                    });
                }
            }
        }
        actions
    }
}

struct Fresh {
    readings: [u8; 8],
    groups: [u8; 4],
}

// Before contact every valid segment gives the same endpoint response.
// Apply on blank stock. Admission is checked separately for each footprint.
fn fresh(p: &Problem) -> io::Result<Vec<Fresh>> {
    let mut out = Vec::new();
    for depth in 1..=16 {
        let mut readings = [0; 8];
        let mut by_value = [0u8; 17];
        for (body, v) in Body::ALL.into_iter().zip(&mut readings) {
            *v = valid(p.apply(&mut p.blank(), body, Action::Cut(SegmentId(0), depth)))?;
            by_value[usize::from(*v)] |= body.bit();
        }
        let mut groups = [0; 4];
        for (i, g) in by_value.into_iter().filter(|&m| m != 0).enumerate() {
            *groups.get_mut(i).ok_or_else(super::invalid)? = g;
        }
        out.push(Fresh { readings, groups });
    }
    Ok(out)
}

struct Contact {
    allowed: u8,
    done: u8,
    groups: [u8; 4],
}

fn last(mask: u8, success: u8, actions: &[Contact]) -> u8 {
    if success == 0 {
        return 0;
    }
    let mut best = 0;
    for a in actions {
        if mask & !a.allowed != 0 {
            continue;
        }
        let both = success & a.done;
        let mut accepted = 0;
        for g in a.groups {
            let leaf = g & mask;
            if leaf & !both == 0 {
                accepted |= leaf
            }
        }
        best = best.max(accepted.count_ones() as u8);
        if best == success.count_ones() as u8 {
            break;
        }
    }
    best
}

fn ordered(mask: u8, first: &[Contact], second: &[Contact]) -> u8 {
    let mut best = 0;
    for a in first {
        if mask & !a.allowed != 0 || (mask & a.done).count_ones() <= u32::from(best) {
            continue;
        }
        // A failed contact in the same reading group stays in the prior.
        let score = a
            .groups
            .into_iter()
            .map(|g| last(mask & g, mask & g & a.done, second))
            .sum();
        best = best.max(score);
    }
    best
}

pub(super) fn disconnected(p: &Problem, a: &Patch, b: &Patch) -> io::Result<[u8; 21]> {
    let responses = fresh(p)?;
    let left = a.actions(&responses);
    let right = b.actions(&responses);
    Ok(MASKS.map(|m| ordered(m, &left, &right).max(ordered(m, &right, &left))))
}
