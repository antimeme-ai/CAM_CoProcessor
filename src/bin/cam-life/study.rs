//! Run the fitting goals before any comparison goals. Ordering is by numeric
//! goal ID throughout, including when several workers finish out of order.
use crate::pairs::{self, Scan};
use crate::table::{self, Table};
use crate::{expiry, records};
use cam_coprocessor::fixtures::Goal;
use cam_coprocessor::retention::fit;
use std::io;
use std::path::Path;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;
use std::time::Instant;

fn map<T: Send>(workers: usize, n: usize, f: impl Fn(usize) -> T + Sync) -> Vec<T> {
    let next = AtomicUsize::new(0);
    let mut results = (0..n).map(|_| None).collect::<Vec<_>>();
    thread::scope(|s| {
        let work = || {
            let mut rows = Vec::new();
            loop {
                let i = next.fetch_add(1, Ordering::Relaxed);
                if i >= n {
                    break;
                }
                rows.push((i, f(i)));
            }
            rows
        };
        let pool = (0..workers.min(n))
            .map(|_| s.spawn(work))
            .collect::<Vec<_>>();
        for handle in pool {
            for (i, t) in handle.join().unwrap() {
                results[i] = Some(t);
            }
        }
    });
    results.into_iter().map(Option::unwrap).collect()
}

fn seconds(label: &str, start: Instant) {
    eprintln!("{label}  {:.3} s", start.elapsed().as_secs_f64());
}

pub fn run(dir: &Path, small: bool) -> io::Result<()> {
    let workers = match std::env::var("CAM_THREADS") {
        Ok(v) => v
            .parse::<usize>()
            .ok()
            .filter(|n| (1..=64).contains(n))
            .ok_or_else(|| {
                io::Error::new(
                    io::ErrorKind::InvalidInput,
                    "CAM_THREADS must be between 1 and 64",
                )
            })?,
        Err(std::env::VarError::NotPresent) => thread::available_parallelism()
            .map_or(1, usize::from)
            .min(16),
        Err(e) => return Err(io::Error::new(io::ErrorKind::InvalidInput, e)),
    };
    if let Some(parent) = dir.parent() {
        std::fs::create_dir_all(parent)?;
    }
    std::fs::create_dir(dir)?;
    let start = Instant::now();
    let g = Goal::by_id(1).unwrap().problem();
    let witness = table::diagnose(&g, 5);
    let cheap = table::diagnose(&g, 3);
    records::diagnose(dir, &witness, &cheap)?;
    let observed = witness.map(|t| t.mask);
    let signs = cheap.map(|t| t.readings[1] > 0);
    let (a, b): (Vec<u32>, Vec<u32>) = if small {
        (
            vec![1, 182, 367, 556, 782],
            vec![901, 902, 911, 912, 1082, 1102, 1121, 1130, 1221, 1442],
        )
    } else {
        ((1..=900).collect(), (901..=1620).collect())
    };
    eprintln!(
        "{} fitting goals, {} comparison goals, {workers} workers",
        a.len(),
        b.len()
    );
    let solve = |ids: &[u32]| {
        let start = Instant::now();
        let data = map(workers, ids.len(), |i| {
            table::generate(Goal::by_id(ids[i]).unwrap(), &observed, &signs)
        });
        seconds("Local search, replay and question scoring", start);
        data
    };
    let mut log = records::Folds::new(dir)?;
    let (fit_values, question) = {
        let training = solve(&a);
        let t = Instant::now();
        let summary = records::summarize(&training);
        let question = fit(&summary.fixed);
        let fit_values = table::prices(&training);
        seconds("Fit one question and 255 expectations", t);
        let t = Instant::now();
        log.write(1, &training, &summary, question, &fit_values)?;
        seconds("Fitting records", t);
        (fit_values, question)
    };
    eprintln!("Using fitted question {question}");
    let test: Vec<Table> = solve(&b);
    let t = Instant::now();
    let mix = table::prices(&test);
    let summary = records::summarize(&test);
    seconds("Comparison expectations and totals", t);
    let t = Instant::now();
    log.write(2, &test, &summary, question, &mix)?;
    drop(log);
    seconds("Comparison records", t);
    let t = Instant::now();
    let swaps = map(workers, test.len(), |i| expiry::cross(&test[i], &witness));
    seconds("Transfers across possible changes", t);
    expiry::write(dir, &test, &swaps)?;
    drop(swaps);
    let t = Instant::now();
    let scans: Vec<Scan> = map(workers, test.len(), |i| {
        pairs::scan(&test[i], &test, &fit_values, a.len() as u32, &mix)
    });
    seconds("Lookahead, first-piece execution and paired evaluation", t);
    records::pairs(dir, &test, &scans)?;
    seconds("Complete", start);
    Ok(())
}
