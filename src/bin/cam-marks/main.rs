//! Small-menu and geometric planning from anonymous paid measurements.
//! Compiles by itself. No link to a simulator or an observation service.

mod choice;
mod full;
mod menu;

use std::io::{self, Read, Write};
use std::process::ExitCode;

fn invalid(detail: &str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, detail)
}

fn number(bytes: &[u8]) -> usize {
    u32::from_le_bytes(bytes.try_into().expect("four bytes")) as usize
}

fn read_exact(size: usize) -> io::Result<Vec<u8>> {
    let mut buffer = Vec::new();
    io::stdin()
        .lock()
        .take(size as u64 + 1)
        .read_to_end(&mut buffer)?;
    if buffer.len() != size {
        return Err(invalid("input length"));
    }
    Ok(buffer)
}

fn collect<const N: usize>(
    n: usize,
    workers: usize,
    work: impl Fn(usize) -> [u8; N] + Sync,
) -> io::Result<()> {
    let mut result = vec![[0u8; N]; n];
    if workers == 1 {
        // Also the path for the offline WASI worker, which has no threads.
        for (i, dest) in result.iter_mut().enumerate() {
            *dest = work(i);
        }
    } else {
        let size = n.div_ceil(workers);
        let work = &work;
        std::thread::scope(|scope| {
            for (block, output) in result.chunks_mut(size).enumerate() {
                scope.spawn(move || {
                    for (i, dest) in output.iter_mut().enumerate() {
                        *dest = work(block * size + i);
                    }
                });
            }
        });
    }
    let mut out = io::stdout().lock();
    out.write_all(result.as_flattened())?;
    out.flush()
}

fn run() -> io::Result<()> {
    let mut header = [0u8; 12];
    io::stdin().read_exact(&mut header)?;
    let op = number(&header[..4]);
    let m = number(&header[4..8]);
    let n = number(&header[8..]);
    let workers = std::env::var("CAM_THREADS")
        .unwrap_or_else(|_| "1".into())
        .parse::<usize>()
        .map_err(|_| invalid("worker count"))?;
    if !(1..=256).contains(&workers) || !(1..=200_000).contains(&n) {
        return Err(invalid("worker or job count"));
    }
    match op {
        3 | 4 if m == 0 => full::run(n, workers, op == 4),
        1 | 2 | 5 | 6 if (1..=512).contains(&m) => menu::run(m, n, workers, op & 2 != 0, op > 4),
        _ => Err(invalid("operation or matrix count")),
    }
}

fn main() -> ExitCode {
    if let Err(e) = run() {
        eprintln!("{e}");
        return ExitCode::FAILURE;
    }
    ExitCode::SUCCESS
}
