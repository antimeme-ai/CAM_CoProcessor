//! Full-library planning from a measured table. See study 32 for the
//! coverage predicate and the limits on using dominance and probe substitution.
use crate::choice::{Reply, Search};
use crate::{collect, invalid, read_exact};
use std::collections::BTreeSet;
use std::io;

const PATHS: usize = 685;
const SIZE: usize = 225;
const TABLE: usize = 8 * 17 * 16;
const OUT: usize = 4 * 4 + 21 * 10 * 2;

#[derive(Clone, Copy, Default, PartialEq, Eq)]
struct Sites([u64; 4]);

impl Sites {
    fn mark(&mut self, site: usize) {
        self.0[site / 64] |= 1 << (site % 64)
    }
    fn has(self, site: usize) -> bool {
        (self.0[site / 64] >> (site % 64)) & 1 != 0
    }
    fn covers(self, other: Self, needed: Self) -> bool {
        (0..4).all(|k| needed.0[k] & !(self.0[k] | other.0[k]) == 0)
    }
}

struct Path {
    a: usize,
    b: usize,
    area: [Sites; 2],
    cells: [Vec<usize>; 2],
    ring: usize,
}

fn inside(s: usize, a: usize, b: usize) -> bool {
    s >= a && s <= b && s % 25 >= a % 25 && s % 25 <= b % 25
}

impl Path {
    fn new(a: usize, b: usize) -> Self {
        let mut area = [Sites::default(); 2];
        let mut cells: [Vec<usize>; 2] = Default::default();
        for s in 0..SIZE {
            let x = s % 25;
            let y = s / 25;
            let distance =
                x.abs_diff(x.clamp(a % 25, b % 25)) + y.abs_diff(y.clamp(a / 25, b / 25));
            for r in 0..2 {
                if distance <= r + 1 {
                    area[r].mark(s);
                    cells[r].push(s);
                }
            }
        }
        let ring = cells[1].iter().copied().find(|&s| !area[0].has(s)).unwrap();
        Self {
            a,
            b,
            area,
            cells,
            ring,
        }
    }

    fn relation(&self, g: &Self) -> u8 {
        if inside(g.a, self.a, self.b) && inside(g.b, self.a, self.b) {
            3
        } else {
            self.area[0].has(g.b) as u8 + self.area[1].has(g.b) as u8
        }
    }
}

struct Lattice {
    paths: Vec<Path>,
}

impl Lattice {
    fn new() -> Self {
        let mut paths = Vec::new();
        for y in 2..7 {
            for x in 2..23 {
                let a = 25 * y + x;
                for u in x..=(x + 4).min(22) {
                    paths.push(Path::new(a, y * 25 + u))
                }
                for v in y + 1..=(y + 4).min(6) {
                    paths.push(Path::new(a, v * 25 + x))
                }
            }
        }
        assert_eq!(paths.len(), PATHS);
        Self { paths }
    }
}

#[derive(Clone, Copy)]
struct Response<'a>(&'a [u8]);

impl Response<'_> {
    fn q(&self, h: usize, m: u8, d: usize) -> u8 {
        self.0[(17 * h + m as usize) * 16 + d - 1]
    }

    fn validate(self) -> io::Result<()> {
        for h in 0..8 {
            for d in 1..=16 {
                let y = self.q(h, 0, d);
                if y > 16 {
                    return Err(invalid("missing fresh measurement"));
                }
                for r in 1..=16 {
                    if !(y..=16).contains(&self.q(h, y, r)) {
                        return Err(invalid("missing or receding continuation"));
                    }
                }
            }
        }
        Ok(())
    }
}

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
struct Limits {
    cap: [u8; 2],
    missed: [u8; 2],
}

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
struct Pair {
    second: Limits,
    covers: [bool; 2],
    relation: u8,
}

impl Pair {
    fn dominates(&self, other: &Self) -> bool {
        self.relation == other.relation
            && (0..2).all(|r| {
                self.second.cap[r] >= other.second.cap[r]
                    && self.second.missed[r] <= other.second.missed[r]
                    && self.covers[r] >= other.covers[r]
            })
    }
}

/// Each retained entry keeps an actual path for replay. An equal entry
/// has already been covered by the first dominance check.
fn insert(options: &mut Vec<(Pair, usize)>, new: Pair, j: usize) {
    if !options.iter().any(|(old, _)| old.dominates(&new)) {
        options.retain(|(old, _)| !new.dominates(old));
        options.push((new, j));
    }
}

struct Job<'a> {
    table: Response<'a>,
    lattice: &'a Lattice,
    band: &'a [[u8; 2]],
    demand: Vec<usize>,
    required: Sites,
    peak: u8,
}

fn code(path: usize, d: usize) -> u16 {
    (226 + (d - 1) * PATHS + path) as u16
}
fn decode(code: usize) -> (usize, usize) {
    ((code - 226) % PATHS, (code - 226) / PATHS + 1)
}

impl<'a> Job<'a> {
    fn new(table: Response<'a>, lattice: &'a Lattice, band: &'a [u8]) -> Self {
        let band = band.as_chunks::<2>().0;
        let mut required = Sites::default();
        let mut peak = 0;
        let mut demand = Vec::new();
        for (i, &[lo, _]) in band.iter().enumerate() {
            if lo > 0 {
                required.mark(i);
                peak = peak.max(lo);
                demand.push(i);
            }
        }
        Self {
            table,
            lattice,
            band,
            demand,
            required,
            peak,
        }
    }

    fn limits(&self, i: usize) -> Limits {
        let f = &self.lattice.paths[i];
        let mut cap = [16; 2];
        let mut missed = [0; 2];
        for r in 0..2 {
            for &s in &f.cells[r] {
                cap[r] = cap[r].min(self.band[s][1])
            }
            for &s in &self.demand {
                if !f.area[r].has(s) {
                    missed[r] = missed[r].max(self.band[s][0])
                }
            }
        }
        Limits { cap, missed }
    }

    fn pair(&self, i: usize, j: usize, second: Limits) -> Pair {
        let f = &self.lattice.paths[i];
        let g = &self.lattice.paths[j];
        Pair {
            second,
            relation: f.relation(g),
            covers: std::array::from_fn(|r| f.area[r].covers(g.area[r], self.required)),
        }
    }

    fn opening(&self, f: Limits, d: usize) -> Reply {
        let mut first = Reply::default();
        for h in 0..8 {
            let y = self.table.q(h, 0, d);
            first.set(
                h,
                y <= f.cap[h / 4],
                f.missed[h / 4] == 0 && y >= self.peak,
                y,
            );
        }
        first
    }

    fn probe(&self, first: &Reply, i: usize, site: Option<usize>) -> Reply {
        let mut next = Reply {
            admitted: 255,
            pass: first.pass,
            ..Default::default()
        };
        if let Some(s) = site {
            for h in 0..8 {
                if self.lattice.paths[i].area[h / 4].has(s) {
                    next.y[h] = first.y[h]
                }
            }
        }
        next
    }

    fn cut(&self, first: &Reply, f: Limits, g: Pair, d: usize) -> Reply {
        let mut next = Reply::default();
        for h in 0..8 {
            let r = h / 4;
            let y = first.y[h];
            let m = if g.relation == 3 { y } else { 0 };
            let q = self.table.q(h, m, d);
            let pass =
                g.covers[r] && y >= g.second.missed[r] && q >= f.missed[r] && y.max(q) >= self.peak;
            let reading = if g.relation >= 2 - r as u8 {
                y.max(q)
            } else {
                q
            };
            next.set(h, q <= g.second.cap[r], pass, reading);
        }
        next
    }

    /// Literal pair of codes, with a cut first. Keep hypothetical answers
    /// even if the actual first action would fail admission or finish early.
    fn named(&self, a: usize, b: usize) -> [u8; 64] {
        let (i, d) = decode(a);
        let f = self.limits(i);
        let first = self.opening(f, d);
        let mut raw = [[0; 8]; 8];
        let last = if b <= SIZE {
            self.probe(&first, i, b.checked_sub(1))
        } else {
            let (j, t) = decode(b);
            let pair = self.pair(i, j, self.limits(j));
            for (h, row) in raw.iter_mut().enumerate() {
                let m = if pair.relation == 3 { first.y[h] } else { 0 };
                row[6] = m;
                row[7] = self.table.q(h, m, t);
            }
            self.cut(&first, f, pair, t)
        };
        for (h, row) in raw.iter_mut().enumerate() {
            for (offset, answer) in [(0, first), (3, last)] {
                row[offset] = (answer.admitted >> h) & 1;
                row[offset + 1] = (answer.pass >> h) & 1;
                row[offset + 2] = answer.y[h];
            }
        }
        raw.as_flattened().try_into().unwrap()
    }

    fn solve(&self) -> [u8; OUT] {
        let all: Vec<_> = (0..PATHS).map(|i| self.limits(i)).collect();
        let paths: Vec<_> = (0..PATHS).filter(|&i| all[i].cap[0] > 0).collect();
        let mut classes = BTreeSet::new();
        let mut records = 0u32;
        let mut search = Search::default();
        for &i in &paths {
            let mut seconds = Vec::new();
            for &j in &paths {
                insert(&mut seconds, self.pair(i, j, all[j]), j);
            }
            seconds.sort_unstable();
            let key = (all[i], seconds.iter().map(|(z, _)| *z).collect::<Vec<_>>());
            if !classes.insert(key) {
                continue;
            }
            records += seconds.len() as u32;
            let f = all[i];
            let ring = self.lattice.paths[i].ring;
            for d in 1..=16 {
                let first = self.opening(f, d);
                search.offer(code(i, d), first, |answers| {
                    answers.push(((ring + 1) as u16, self.probe(&first, i, Some(ring))));
                    for &(pair, j) in &seconds {
                        for t in 1..=16 {
                            answers.push((code(j, t), self.cut(&first, f, pair, t)));
                        }
                    }
                });
            }
        }
        let mut out = [0; OUT];
        let count = paths.len() as u32;
        for (i, k) in [count, classes.len() as u32, records, count * count]
            .into_iter()
            .enumerate()
        {
            out[4 * i..4 * i + 4].copy_from_slice(&k.to_le_bytes());
        }
        for (dest, plan) in out[16..]
            .as_chunks_mut::<20>()
            .0
            .iter_mut()
            .zip(search.best)
        {
            let fields = [plan.count as u16, plan.first].into_iter().chain(plan.next);
            for (slot, v) in dest.as_chunks_mut::<2>().0.iter_mut().zip(fields) {
                *slot = v.to_le_bytes();
            }
        }
        out
    }
}

pub fn run(n: usize, workers: usize, named: bool) -> io::Result<()> {
    let raw = read_exact(TABLE + 450 * n + if named { 4 * n } else { 0 })?;
    let (r, data) = raw.split_at(TABLE);
    let response = Response(r);
    response.validate()?;
    let (drawings, codes) = data.split_at(450 * n);
    let grids = drawings.as_chunks::<450>().0;
    for grid in grids {
        if grid
            .as_chunks::<2>()
            .0
            .iter()
            .any(|&[a, b]| a > b || b > 16)
            || !grid.as_chunks::<2>().0.iter().any(|&[a, _]| a > 0)
        {
            return Err(invalid("invalid or empty drawing"));
        }
    }
    let lattice = Lattice::new();
    let job = |i: usize| Job::new(response, &lattice, &grids[i]);
    if named {
        let pairs = codes
            .as_chunks::<4>()
            .0
            .iter()
            .map(|&[a, b, c, d]| {
                (
                    u16::from_le_bytes([a, b]) as usize,
                    u16::from_le_bytes([c, d]) as usize,
                )
            })
            .collect::<Vec<_>>();
        let last = SIZE + PATHS * 16;
        if pairs
            .iter()
            .any(|&(first, second)| first <= SIZE || first > last || second > last)
        {
            return Err(invalid("first must be a cut and second a known command"));
        }
        collect(n, workers, |i| job(i).named(pairs[i].0, pairs[i].1))
    } else {
        collect(n, workers, |i| job(i).solve())
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn both_radii_have_the_same_containments() {
        let lattice = Lattice::new();
        let mut count = [0; 4];
        for f in &lattice.paths {
            assert!(f.area[1].has(f.ring));
            assert!(!f.area[0].has(f.ring));
            for g in &lattice.paths {
                let relation = f.relation(g);
                count[relation as usize] += 1;
                for r in 0..2 {
                    assert_eq!(
                        relation == 3,
                        (0..225).all(|s| !g.area[r].has(s) || f.area[r].has(s))
                    );
                    assert_eq!(relation >= 2 - r as u8, f.area[r].has(g.b));
                }
            }
        }
        assert_eq!(count, [387731, 37900, 39079, 4515]);
    }
}
