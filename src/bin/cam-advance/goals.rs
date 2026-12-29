//! Only job geometry and labelling. No body, outcome, decision or learning input.

use cam_coprocessor::{Band, fixtures};
use std::fs::{File, create_dir, create_dir_all};
use std::io::{self, BufWriter, Write};
use std::path::Path;

pub const SITES: usize = 225;
pub type Grid = [Band; SITES];
type Point = (i16, i16);
const O: Point = (0, 0);
const E: Point = (1, 0);
const N: Point = (0, -1);
const S: Point = (0, 1);
const W: Point = (-1, 0);
const NE: Point = (1, -1);
const NW: Point = (-1, -1);
const SEEDS: [&[Point]; 8] = [
    &[O, E],
    &[O, E, W],
    &[O, E, N],
    &[O, E, N, NE],
    &[O, E, W, N],
    &[O, E, N, NW],
    &[O, E, W, N, NE],
    &[O, E, W, N, S],
];
const TIPS: &[Point] = &[(0, -2), (0, 2)];
const MARKERS: [&[Point]; 4] = [
    TIPS,
    &[W, (1, 1)],
    &[(-2, 0), (2, 0)],
    &[(0, -2), (-2, 0), (1, 1)],
];
const DEMANDS: [u8; 6] = [3, 5, 7, 10, 12, 14];

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Fold {
    Earlier,
    Fit,
    Tune,
    Compare,
    Lowered,
    Uniform,
    Development,
}

#[derive(Clone, Copy, Debug)]
pub struct Task {
    pub id: u32,
    pub fold: Fold,
    pub family: u8,
    pub patches: u8,
    demand: u8,
    marker: u8,
    delta: u8,
    variant: u8,
    parent: u32,
    ordinary: u32,
}

pub fn tasks() -> impl Iterator<Item = Task> {
    (1..=1620)
        .chain(2001..=5072)
        .chain(6001..=6024)
        .chain(7001..=7096)
        .chain(8001..=8003)
        .map(|id| Task::new(id).unwrap())
}

fn site(center: i16, (dx, dy): Point) -> usize {
    ((4 + dy) * 25 + center + dx) as usize
}

fn permit(out: &mut Grid, center: i16, seeds: &[Point], ceiling: u8) {
    for &(x, y) in seeds {
        for dx in -2i16..=2 {
            let r = 2 - dx.abs();
            for dy in -r..=r {
                out[site(center, (x + dx, y + dy))].hi = ceiling;
            }
        }
    }
}

impl Task {
    pub fn new(id: u32) -> Option<Self> {
        use Fold::*;
        Some(match id {
            1..=1620 => {
                let g = fixtures::Goal::by_id(id)?;
                Self {
                    id,
                    fold: Earlier,
                    family: g.family,
                    patches: 1 + u8::from(g.b != 0),
                    demand: g.t,
                    marker: 0,
                    delta: 0,
                    variant: 0,
                    parent: 0,
                    ordinary: 0,
                }
            }
            2001..=5072 => {
                let i = id - 2001;
                let family = (i / 384 + 1) as u8;
                let variant = (i % 4) as u8;
                let fold = match id {
                    2193..=2196 => Development,
                    2001..=3536 => Fit,
                    3537..=3920 => Tune,
                    _ => Compare,
                };
                Self {
                    id,
                    fold,
                    family,
                    patches: (i / 192 % 2 + 1) as u8,
                    demand: DEMANDS[(i / 32 % 6) as usize],
                    marker: (i / 8 % 4 + 1) as u8,
                    delta: (i / 4 % 2) as u8,
                    variant,
                    parent: id - u32::from(variant),
                    ordinary: 0,
                }
            }
            6001..=6024 => {
                let i = id - 6001;
                Self {
                    id,
                    fold: Uniform,
                    family: (i / 8 + 6) as u8,
                    patches: 2,
                    demand: (15 + i % 2) as u8,
                    marker: (i / 2 % 4 + 1) as u8,
                    delta: 0,
                    variant: 0,
                    parent: id - i % 2,
                    ordinary: 0,
                }
            }
            7001..=7096 => {
                let i = id - 7001;
                let ordinary = 3921 + 384 * (i / 32) + i % 32;
                Self {
                    id,
                    fold: Lowered,
                    ordinary,
                    parent: id - i % 4,
                    ..Self::new(ordinary)?
                }
            }
            8001..=8003 => Self {
                id,
                fold: Development,
                family: 0,
                patches: 1 + u8::from(id == 8003),
                demand: if id == 8003 { 16 } else { 5 },
                marker: 0,
                delta: 0,
                variant: 0,
                parent: 0,
                ordinary: 0,
            },
            _ => return None,
        })
    }

    pub fn grid(self) -> Grid {
        if self.fold == Fold::Earlier {
            let p = fixtures::Goal::by_id(self.id).unwrap().problem();
            return p.bands().try_into().unwrap();
        }
        let mut out = [Band::default(); SITES];
        permit(
            &mut out,
            4,
            &[O],
            if self.fold == Fold::Lowered { 4 } else { 7 },
        );
        match self.id {
            8001 | 8002 => {
                let diagonal = &[O, (1, 1)];
                permit(&mut out, 12, diagonal, (self.id - 7996) as u8);
                for &q in diagonal {
                    out[site(12, q)].lo = 5;
                }
            }
            8003 => {
                for x in [12, 20] {
                    permit(&mut out, x, &[O], 16);
                    for &q in TIPS {
                        out[site(x, q)].lo = 16;
                    }
                }
            }
            _ => {
                let (primary, secondary): (&[Point], &[Point]) = match self.patches {
                    1 => (MARKERS[usize::from(self.marker - 1)], &[]),
                    _ => (
                        MARKERS[usize::from((self.marker - 1) / 2)],
                        if self.marker % 2 == 1 { TIPS } else { &[E] },
                    ),
                };
                self.work(&mut out, 12, primary, 2, self.demand);
                if self.patches == 2 {
                    self.work(&mut out, 20, secondary, 1, self.demand - self.delta);
                }
            }
        }
        debug_assert!(out.iter().all(|b| b.lo <= b.hi && b.hi <= 16));
        out
    }

    fn work(self, out: &mut Grid, center: i16, required: &[Point], bit: u8, target: u8) {
        let ceiling = if self.fold == Fold::Uniform {
            target
        } else {
            target + 1
        };
        permit(out, center, SEEDS[usize::from(self.family - 1)], ceiling);
        for &q in required {
            out[site(center, q)].lo = target;
        }
        if self.fold == Fold::Uniform {
            return;
        }
        let first = if self.variant & bit == 0 { O } else { (3, 0) };
        out[site(center, first)].hi = target;
        if self.patches == 1 {
            let second = if self.variant & 1 == 0 { NE } else { (1, 2) };
            out[site(center, second)].hi = target - self.delta;
        }
    }
}

pub fn new_dir(path: &Path) -> io::Result<()> {
    if let Some(parent) = path.parent() {
        create_dir_all(parent)?;
    }
    create_dir(path)
}

pub fn write(path: &Path) -> io::Result<()> {
    new_dir(path)?;
    let mut keys = BufWriter::new(File::create_new(path.join("goals.tsv"))?);
    let mut data = BufWriter::new(File::create_new(path.join("bands.bin"))?);
    writeln!(
        keys,
        "goal\tfold\tfamily\tpatches\tdemand\tmarker\tdelta\tvariant\tparent\tordinary"
    )?;
    for t in tasks() {
        writeln!(
            keys,
            "{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            t.id,
            t.fold as u8,
            t.family,
            t.patches,
            t.demand,
            t.marker,
            t.delta,
            t.variant,
            t.parent,
            t.ordinary
        )?;
        for Band { lo, hi } in t.grid() {
            data.write_all(&[lo, hi])?;
        }
    }
    data.flush()?;
    keys.flush()
}
