//! The 112 cuts and three probes. Use all decoded depths, including
//! contradictory ones, exactly as received. Only an all-255 U is missing.
use crate::choice::{Reply, Search};
use crate::{collect, invalid, number, read_exact};
use std::io;

const CUTS: usize = 112;
const T: usize = 8 * CUTS * 17;
const U: usize = 8 * CUTS * CUTS * 4;

struct Job<'a> {
    t: &'a [u8],
    u: &'a [u8],
    caps: &'a [u8],
    needs: &'a [u8],
    central: bool,
}

impl Job<'_> {
    fn active(&self, action: usize) -> bool {
        !self.central || action >= CUTS || matches!(action / 16, 2 | 5)
    }

    fn blank_reply(&self, action: usize) -> Reply {
        if action >= CUTS {
            return Reply {
                admitted: 255,
                ..Default::default()
            };
        }
        let j = action / 16;
        let mut step = Reply::default();
        for h in 0..8 {
            let at = (h * CUTS + action) * 17;
            let t = &self.t[at..at + 17];
            step.set(
                h,
                t[10 + j] <= self.caps[h / 4 * 7 + j],
                t[0] >= self.needs[0] && t[1] >= self.needs[1],
                t[3 + j],
            );
        }
        step
    }

    fn following(&self, first: usize, options: &mut Vec<(u16, Reply)>) {
        for action in 0..CUTS {
            if !self.active(action) {
                continue;
            }
            let mut step = Reply::default();
            for h in 0..8 {
                let at = ((h * CUTS + first) * CUTS + action) * 4;
                let mark = &self.u[at..at + 4];
                step.set(
                    h,
                    mark[2] <= self.caps[h / 4 * 7 + action / 16],
                    mark[0] >= self.needs[0] && mark[1] >= self.needs[1],
                    mark[3],
                );
            }
            options.push((action as u16 + 1, step));
        }
        for probe in 0..3 {
            let mut step = Reply::default();
            for h in 0..8 {
                let at = (h * CUTS + first) * 17;
                let t = &self.t[at..at + 17];
                step.set(
                    h,
                    true,
                    t[0] >= self.needs[0] && t[1] >= self.needs[1],
                    t[probe],
                );
            }
            options.push(((CUTS + probe + 1) as u16, step));
        }
    }

    fn solve(&self) -> [u8; 210] {
        let mut search = Search::default();
        let initial: Vec<_> = (0..CUTS + 3)
            .filter(|&i| self.active(i))
            .map(|i| (1 + i as u16, self.blank_reply(i)))
            .collect();
        for &(id, step) in &initial {
            let action = id as usize - 1;
            search.offer(id, step, |seconds| {
                if action < CUTS {
                    self.following(action, seconds)
                } else {
                    seconds.extend_from_slice(&initial)
                }
            });
        }
        let mut result = [0; 210];
        for (row, best) in result.as_chunks_mut::<10>().0.iter_mut().zip(search.best) {
            row[0] = best.count;
            row[1] = best.first as u8;
            for (dest, act) in row[2..].iter_mut().zip(best.next) {
                *dest = act as u8
            }
        }
        result
    }
}

pub fn run(m: usize, n: usize, workers: usize, central: bool, missing: bool) -> io::Result<()> {
    let raw = read_exact(m * (T + U) + n * 20)?;
    let (t, rest) = raw.split_at(m * T);
    let (u, rest) = rest.split_at(m * U);
    let (index, rest) = rest.split_at(n * 4);
    let (caps, needs) = rest.split_at(n * 14);
    if t.iter().chain(caps).any(|&v| v > 16)
        || u.as_chunks::<4>()
            .0
            .iter()
            .any(|z| (!missing || *z != [255; 4]) && z.iter().any(|&v| v > 16))
        || index.as_chunks::<4>().0.iter().any(|r| number(r) >= m)
        || needs
            .as_chunks::<2>()
            .0
            .iter()
            .any(|r| r[0] > 16 || r[0] <= r[1] || r[1] == 0)
    {
        return Err(invalid("invalid mark, limits or matrix index"));
    }
    collect(n, workers, |i| {
        let j = number(&index[i * 4..(i + 1) * 4]);
        Job {
            t: &t[j * T..(j + 1) * T],
            u: &u[j * U..(j + 1) * U],
            caps: &caps[i * 14..(i + 1) * 14],
            needs: &needs[i * 2..i * 2 + 2],
            central,
        }
        .solve()
    })
}
