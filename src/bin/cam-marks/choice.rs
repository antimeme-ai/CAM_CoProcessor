//! Optimize declarations from member predictions. Equal readings within
//! the same prefix must get a common action and a common declaration.
pub const PRIORS: [u8; 21] = [
    1, 2, 4, 6, 8, 12, 16, 17, 32, 34, 64, 68, 96, 102, 128, 136, 192, 196, 204, 238, 255,
];

#[derive(Default, Clone, Copy)]
pub struct Reply {
    pub admitted: u8,
    pub pass: u8,
    pub y: [u8; 8],
}

#[inline]
fn members(mut mask: u8, mut visit: impl FnMut(usize)) {
    while mask != 0 {
        visit(mask.trailing_zeros() as usize);
        mask &= mask - 1;
    }
}

impl Reply {
    #[inline]
    pub fn set(&mut self, h: usize, allowed: bool, pass: bool, reading: u8) {
        self.admitted |= (allowed as u8) << h;
        self.pass |= (pass as u8) << h;
        self.y[h] = reading;
    }

    /// Remove any passes sharing their final reading with a failure.
    #[inline]
    fn earn(&self, group: u8) -> u8 {
        if group & !self.admitted != 0 {
            return 0;
        }
        let mut good = group & self.pass;
        let bad = group & !self.pass;
        if good != 0 && bad != 0 {
            let mut failed = 0u32;
            members(bad, |h| failed |= 1 << self.y[h]);
            members(good, |h| {
                if (failed >> self.y[h]) & 1 != 0 {
                    good &= !(1 << h);
                }
            });
        }
        good.count_ones() as u8
    }
}

#[derive(Default, Clone, Copy, PartialEq, Eq, Debug)]
pub struct Plan {
    pub count: u8,
    pub first: u16,
    pub next: [u16; 8],
}

#[derive(Default)]
pub struct Search {
    pub best: [Plan; 21],
    options: Vec<(u16, Reply)>,
}

fn finish(options: &[(u16, Reply)], group: u8, pass: u8) -> (u8, u16) {
    let n = group.count_ones() as u8;
    if group & !pass == 0 {
        return (n, 0);
    }
    let mut best = (0, 0);
    for &(id, ref step) in options {
        let d = step.earn(group);
        if d > best.0 {
            best = (d, id);
            if d == n {
                break;
            }
        }
    }
    best
}

impl Search {
    /// The score is primary. Options arrive in tie order. Cache per
    /// opening across the many priors leading to the same reply subset.
    pub fn offer(&mut self, id: u16, first: Reply, fill: impl FnOnce(&mut Vec<(u16, Reply)>)) {
        if first.admitted == 0 {
            return;
        }
        let mut groups = [0u8; 17];
        members(first.admitted, |h| groups[first.y[h] as usize] |= 1 << h);
        let mut cache = [(255, 0); 256];
        let mut fill = Some(fill);
        for (best, prior) in self.best.iter_mut().zip(PRIORS) {
            if prior & !first.admitted != 0 || best.count as u32 == prior.count_ones() {
                continue;
            }
            let mut candidate = Plan {
                first: id,
                ..Default::default()
            };
            let mut left = prior;
            while left != 0 {
                let h = left.trailing_zeros() as usize;
                let group = prior & groups[first.y[h] as usize];
                left &= !group;
                let answer = &mut cache[group as usize];
                if answer.0 == 255 {
                    if group & !first.pass != 0
                        && let Some(make) = fill.take()
                    {
                        self.options.clear();
                        make(&mut self.options);
                    }
                    *answer = finish(&self.options, group, first.pass);
                }
                candidate.count += answer.0;
                members(group, |h| candidate.next[h] = answer.1);
            }
            if candidate.count > best.count {
                *best = candidate
            }
        }
    }
}
