//! Public features of the estimated state and the possible first effects.
//! No second action, realized body or final survey is available here.

use super::{Branch, Opening, code};
use crate::tool::World;
use crate::{Action, Problem};

pub(super) struct Map {
    labels: Vec<usize>,
    required: Vec<usize>,
    permitted: f64,
}

pub(super) struct View {
    bit: u8,
    x: [f64; 12],
    work: u32,
    span: usize,
}

impl Map {
    pub fn new(p: &Problem) -> Self {
        let w = p.dimensions().0;
        let mut labels = vec![0; p.bands().len()];
        let mut required = Vec::new();
        let mut label = 0;
        let mut allowed = 0;
        let mut stack = Vec::new();
        for (i, b) in p.bands().iter().enumerate() {
            if b.lo > 0 {
                required.push(i);
            }
            if b.hi == 0 {
                continue;
            }
            allowed += 1;
            if labels[i] != 0 {
                continue;
            }
            label += 1;
            labels[i] = label;
            stack.push(i);
            while let Some(k) = stack.pop() {
                let x = k % w;
                let neighbors = [
                    k.checked_sub(w),
                    (k + w < labels.len()).then_some(k + w),
                    (x != 0).then(|| k - 1),
                    (x + 1 < w).then_some(k + 1),
                ];
                for j in neighbors.into_iter().flatten() {
                    if labels[j] == 0 && p.bands()[j].hi > 0 {
                        labels[j] = label;
                        stack.push(j);
                    }
                }
            }
        }
        let permitted = allowed as f64 / labels.len() as f64;
        Self {
            labels,
            required,
            permitted,
        }
    }

    pub fn views(&self, p: &Problem, worlds: &[World]) -> Vec<View> {
        let (w, h) = p.dimensions();
        let mut active = Vec::new();
        worlds
            .iter()
            .map(|world| {
                active.clear();
                let (mut sites, mut work, mut largest, mut tight) = (0u32, 0u32, 0u8, 0u32);
                let (mut l, mut r, mut t, mut b) = (w, 0, h, 0);
                for &i in &self.required {
                    let band = p.bands()[i];
                    let need = band.lo.saturating_sub(world.z[i]);
                    if need == 0 {
                        continue;
                    }
                    let component = self.labels[i];
                    if !active.contains(&component) {
                        active.push(component);
                    }
                    sites += 1;
                    work += u32::from(need);
                    largest = largest.max(need);
                    tight += u32::from(band.lo == band.hi);
                    let (x, y) = (i % w, i / w);
                    l = l.min(x);
                    r = r.max(x);
                    t = t.min(y);
                    b = b.max(y);
                }
                let (dx, dy) = (r.saturating_sub(l), b.saturating_sub(t));
                let x = [
                    0.,
                    f64::from(world.body.radius() - 1),
                    f64::from(3 - world.body.gain()),
                    f64::from(world.body.loss()),
                    active.len() as f64 / 2.,
                    f64::from(sites) / 32.,
                    f64::from(work) / 512.,
                    f64::from(largest) / 16.,
                    dx as f64 / (w - 1) as f64,
                    dy as f64 / (h - 1) as f64,
                    f64::from(tight) / f64::from(sites.max(1)),
                    self.permitted,
                ];
                View {
                    bit: world.body.bit(),
                    x,
                    work,
                    span: dx + dy,
                }
            })
            .collect()
    }
}

pub(super) fn state(views: &[View], mask: u8) -> [f64; 12] {
    let mut x = [0.; 12];
    let n = f64::from(mask.count_ones());
    for v in views.iter().filter(|v| v.bit & mask != 0) {
        for (x, y) in x.iter_mut().zip(v.x) {
            *x += y;
        }
    }
    for value in &mut x {
        *value /= n;
    }
    x[0] = n / 8.;
    x
}

pub(super) fn offer(
    p: &Problem,
    a: Action,
    before: &[View],
    after: &[View],
    groups: &[u8; 17],
) -> Opening {
    let (w, h) = p.dimensions();
    let (probe, depth, length) = match a {
        Action::Probe(_) => (1., 0., 0.),
        Action::Cut(id, d) => {
            let (l, r) = p.segment(id).unwrap().ends();
            let steps = (r.0 % w - l.0 % w) + (r.0 / w - l.0 / w);
            (0., f64::from(d) / 16., steps as f64 / 4.)
        }
    };
    let n = before.len() as u32;
    let pairs = n * (n - 1) / 2;
    let mut split = pairs;
    let mut branches = Vec::new();
    for (reading, &mask) in groups.iter().enumerate() {
        if mask == 0 {
            continue;
        }
        let size = mask.count_ones();
        split -= size * (size - 1) / 2;
        branches.push(Branch {
            reading: reading as u8,
            mask,
            x: state(after, mask),
        });
    }
    let (mut gain, mut least, mut finished, mut span, mut connected) =
        (0u32, u32::MAX, 0u32, 0usize, 0u32);
    let (mut sum_fraction, mut min_fraction) = (0., 1.0_f64);
    for (old, new) in before.iter().zip(after) {
        let diff = old.work - new.work;
        gain += diff;
        least = least.min(diff);
        let part = f64::from(diff) / f64::from(old.work.max(1));
        sum_fraction += part;
        min_fraction = min_fraction.min(part);
        finished += u32::from(new.work == 0);
        connected += u32::from(new.x[4] <= 0.5);
        span += new.span;
    }
    let count = f64::from(n);
    let fraction = if before.iter().all(|v| v.work == before[0].work) {
        f64::from(gain) / (count * f64::from(before[0].work.max(1)))
    } else {
        sum_fraction / count
    };
    let u = [
        probe,
        depth,
        length,
        fraction,
        min_fraction,
        f64::from(finished) / count,
        f64::from(split) / f64::from(pairs.max(1)),
        span as f64 / ((w + h - 2) as f64 * count),
        f64::from(connected) / count,
    ];
    Opening {
        action: a,
        code: code(p, a),
        rank: [gain, least, split, connected],
        u,
        branches,
    }
}
