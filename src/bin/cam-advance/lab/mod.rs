//! One local request per process. See docs/WORKBENCH_WIRE.md.
mod hybrid;
mod patches;
mod trials;

use crate::goals::{Fold, Grid, Task};
use crate::live::valid;
use crate::student::Student;
use cam_coprocessor::{Band, Problem};
use std::io::{self, Read, Write};

const MAX: usize = 1176;
const MODEL: &[u8] = include_bytes!("../../../../docs/results/advance/311.bin");

fn invalid() -> io::Error {
    io::Error::new(
        io::ErrorKind::InvalidInput,
        "Invalid workbench request or inconsistent experiment",
    )
}

fn short(bytes: &[u8]) -> u16 {
    u16::from_le_bytes([bytes[0], bytes[1]])
}

fn task(bytes: &[u8]) -> io::Result<Task> {
    Task::new(u32::from(short(bytes))).ok_or_else(invalid)
}

fn future(bytes: &[u8]) -> io::Result<Grid> {
    let b = task(bytes)?;
    if !matches!(b.fold, Fold::Compare | Fold::Uniform) {
        return Err(invalid());
    }
    let mut grid = b.grid();
    let mut minimum = 0usize;
    for &[i, v] in bytes[2..].as_chunks::<2>().0 {
        if i == 255 && v == 0 {
            minimum = grid.len();
            continue;
        }
        let site = usize::from(i);
        let band = grid.get_mut(site).ok_or_else(invalid)?;
        if site < minimum || v < band.lo || v > 16 || v == band.hi {
            return Err(invalid());
        }
        band.hi = v;
        minimum = site + 1;
    }
    Ok(grid)
}

/// A label never selects a future job. Its original 225 bands are supplied in full.
fn supplied(input: &[u8], count: usize) -> io::Result<Vec<u8>> {
    if count != 1 || input.len() != 13 + 450 {
        return Err(invalid());
    }
    let a = task(&input[7..9])?;
    let id = u32::from_le_bytes(input[9..13].try_into().map_err(|_| invalid())?);
    if a.fold != Fold::Compare || a.patches != 1 || id == 0 {
        return Err(invalid());
    }
    let grid: Grid = std::array::from_fn(|i| Band {
        lo: input[13 + 2 * i],
        hi: input[14 + 2 * i],
    });
    let q = valid(Problem::new(25, 9, grid.to_vec()))?;
    let student = Student::decode(MODEL)?;
    let mut reply = input.to_vec();
    reply[1] = b'R';
    trials::solve(&mut reply, a, (id, &grid), &q, &student, &[])?;
    Ok(reply)
}

fn answer(input: &[u8]) -> io::Result<Vec<u8>> {
    if input.len() < 7 || &input[..4] != b"CW01" {
        return Err(invalid());
    }
    let count = usize::from(short(&input[5..]));
    let (a, requests) = match input[4] {
        5 => return supplied(input, count),
        1 | 3 if (1..=MAX).contains(&count) && input.len() == 7 + count * 6 => (None, &input[7..]),
        2 | 4 if count == 1 && input.len() == 15 => {
            let a = task(&input[7..9])?;
            if !matches!(a.fold, Fold::Compare | Fold::Lowered) || a.patches != 1 {
                return Err(invalid());
            }
            (Some(a), &input[9..])
        }
        _ => return Err(invalid()),
    };
    let mut bytes = input.to_vec();
    bytes[1] = b'R';
    let student = Student::decode(MODEL)?;
    let refs = hybrid::Reference::new(&student)?;
    let forecast = |grid: &Grid, p: &Problem, out: &mut Vec<u8>| -> io::Result<hybrid::Estimate> {
        out.push(student.message(grid)? as u8);
        let estimate = hybrid::predict(p, &refs, &student)?;
        estimate.emit(out);
        Ok(estimate)
    };
    for item in requests.as_chunks::<6>().0 {
        let grid = future(item)?;
        let p = valid(Problem::new(25, 9, grid.to_vec()))?;
        let mut predictions = vec![forecast(&grid, &p, &mut bytes)?];
        if matches!(input[4], 3 | 4) {
            let limits = p.effective_depths();
            let mut view = grid;
            for (band, &cap) in view.iter_mut().zip(&limits) {
                band.hi = band.lo.max(cap);
            }
            let reduced = valid(Problem::new(25, 9, view.to_vec()))?;
            predictions.push(forecast(&view, &reduced, &mut bytes)?);
            bytes.extend(limits);
            if a.is_some() {
                let original = valid(Problem::new(25, 9, task(item)?.grid().to_vec()))?;
                bytes.extend(original.effective_depths());
            }
        }
        if let Some(first) = a {
            let b = task(item)?;
            trials::solve(
                &mut bytes,
                first,
                (b.id, &b.grid()),
                &p,
                &student,
                &predictions,
            )?;
        }
    }
    Ok(bytes)
}

pub fn run() -> io::Result<()> {
    let mut input = Vec::new();
    io::stdin()
        .lock()
        .take((7 + 6 * MAX + 1) as u64)
        .read_to_end(&mut input)?;
    let out = answer(&input)?;
    let mut output = io::stdout().lock();
    output.write_all(&out)?;
    output.flush()
}
