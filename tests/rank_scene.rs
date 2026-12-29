//! Read a scene without calling the production geometry or replay code.
use std::collections::BTreeMap;
use std::process::Command;

type Grid = [u8; 225];
type Scenes = BTreeMap<u32, [u32; 16]>;

fn next<const N: usize>(data: &mut &[u8]) -> [u8; N] {
    let (prefix, rest) = data.split_first_chunk().unwrap();
    *data = rest;
    *prefix
}

fn word(data: &mut &[u8]) -> u32 {
    u32::from_le_bytes(next(data))
}

fn distance(a: usize, b: usize) -> usize {
    (a % 25).abs_diff(b % 25) + (a / 25).abs_diff(b / 25)
}

// The two lattice discs are exactly Manhattan balls. Union them over the
// centers of the stroke instead of projecting each site onto the segment.
fn step(z: &mut Grid, segments: &[(usize, usize)], i: usize, code: u32) -> u32 {
    if code == 0 {
        return 0;
    }
    let site = if code <= 225 {
        code as usize - 1
    } else {
        let q = code as usize - 226;
        let (a, b) = segments[q % 685];
        let stride = if a / 25 == b / 25 { 1 } else { 25 };
        let inside = |j| (a..=b).step_by(stride).any(|k| distance(j, k) <= 1 + i / 4);
        let m = (0..225)
            .filter(|&j| inside(j))
            .map(|j| z[j] as usize)
            .min()
            .unwrap();
        let delta = (q / 685 + 1).saturating_sub(m + i % 2);
        let floor = m + delta * (3 - (i / 2) % 2) / 3;
        for (j, site) in z.iter_mut().enumerate() {
            if inside(j) {
                *site = (*site).max(floor as u8);
            }
        }
        b
    };
    1 + u32::from(z[site])
}

fn scene(goal: u32, history: u32, mask: u32, m: u32) -> Scenes {
    let output = Command::new(env!("CARGO_BIN_EXE_cam-rank"))
        .arg("scene")
        .args([goal, history, mask].map(|v| v.to_string()))
        .output()
        .unwrap();
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    let n = mask.count_ones() as usize;
    let bytes = output.stdout.len();
    assert_eq!(
        bytes,
        24 + 685 * 8 + 225 * (2 + n) + (1 + m as usize) * (68 + 450 * n)
    );
    let data = &mut output.stdout.as_slice();
    assert_eq!(&next::<8>(data), b"CAMVIEW1");
    assert_eq!(
        std::array::from_fn(|_| word(data)),
        [goal, history, mask, m]
    );
    let center = |i: &usize| (2..=22).contains(&(i % 25)) && (2..=6).contains(&(i / 25));
    let mut segments = Vec::new();
    for a in (0..225).filter(center) {
        for b in (a..225).filter(center) {
            if (a % 25 == b % 25 || a / 25 == b / 25) && distance(a, b) <= 4 {
                assert_eq!((word(data) as usize, word(data) as usize), (a, b));
                segments.push((a, b));
            }
        }
    }
    assert_eq!(segments.len(), 685);
    let lo: Grid = next(data);
    let hi: Grid = next(data);
    if goal == 941 {
        for j in 0..225 {
            assert_eq!(
                lo[j],
                match j {
                    110 | 114 => 6,
                    112 => 1,
                    _ => 0,
                }
            );
            assert_eq!(
                hi[j],
                if distance(j, 104) <= 2 {
                    7
                } else if distance(j, 112) <= 2 {
                    6
                } else {
                    0
                }
            );
        }
    }
    let live: Vec<_> = (0..8).filter(|&i| mask & (1 << i) != 0).collect();
    let mut initial = Vec::new();
    for &i in &live {
        let grid: Grid = next(data);
        // All calibrated examples below read 5 on the witness.
        assert_eq!(
            grid,
            std::array::from_fn(|j| if history != 0 && distance(j, 104) <= 1 + i / 4 {
                5
            } else {
                0
            })
        );
        initial.push(grid);
    }
    let mut records = Scenes::new();
    for k in 0..=m {
        let first = word(data);
        assert_eq!(first == 0, k == 0);
        assert!(records.keys().next_back().is_none_or(|&prev| prev < first));
        let row = std::array::from_fn(|_| word(data));
        let (mut passes, mut work, mut extra) = (0, 0, 0);
        for (&i, &grid) in live.iter().zip(&initial) {
            let mut z = grid;
            let packed = row[8 + i];
            let second = (packed >> 5) & 16383;
            assert_eq!(step(&mut z, &segments, i, first), packed & 31);
            assert_eq!(z, next(data));
            assert_eq!(step(&mut z, &segments, i, second), (packed >> 19) & 31);
            assert_eq!(z, next(data));
            passes += u32::from(z.iter().zip(lo).all(|(&x, l)| x >= l));
            for j in 0..225 {
                assert!(z[j] <= hi[j]);
                work += u32::from(lo[j].saturating_sub(z[j]));
                extra += u32::from(z[j].saturating_sub(lo[j]));
            }
        }
        assert_eq!([row[1], row[2], row[4]], [passes, work, extra]);
        records.insert(first, row);
    }
    assert!(data.is_empty());
    records
}

#[test]
fn ring_probe_chooses_between_a_narrow_sweep_and_wide_dwell() {
    let s = scene(941, 1, 17, 9);
    assert_eq!(
        s.keys().copied().collect::<Vec<_>>(),
        [0, 55, 633, 1318, 2003, 2688, 3373, 4002, 4058, 4687]
    );
    assert_eq!(s[&0], [0, 0, 26, 0, 90, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
    let r = s[&55];
    assert_eq!(r[..8], [2, 2, 0, 4, 208, 2, 2, 606]);
    assert_eq!(r[8], 1 | (4053 << 5) | (7 << 19) | (1 << 24));
    assert_eq!(r[12], 6 | (4058 << 5) | (7 << 19) | (1 << 24));
}

#[test]
fn equal_readings_leave_a_physical_success_unconfirmed() {
    let r = scene(942, 1, 17, 15)[&4058];
    assert_eq!(r[..8], [0, 1, 12, 4, 280, 0, 1, 244]);
    assert_eq!(r[8], r[12]);
    assert_eq!(r[8], 7 | (4113 << 5) | (7 << 19));
}

#[test]
fn repeated_reading_four_has_different_support_and_early_stop_keeps_its_stock() {
    let s = scene(1146, 0, 255, 49);
    for (first, mask) in [(4058, 68), (4743, 204)] {
        let r = s[&first];
        let support = (0..8)
            .filter(|i| r[8 + i] & 31 == 5)
            .map(|i| 1 << i)
            .sum::<u32>();
        assert_eq!(support, mask);
    }
    assert_eq!(s[&4743][8], 8 | (1 << 24));
    assert_eq!(s[&4743][..6], [6, 6, 2, 14, 424, 0]);
    assert_eq!(s[&4058][..6], [8, 8, 0, 16, 440, 0]);
}

#[test]
fn separating_the_weak_responses_costs_fifty_four_optional_units() {
    let s = scene(1164, 0, 255, 23);
    assert_eq!(s[&2743][..7], [8, 8, 0, 16, 694, 0, 3]);
    assert_eq!(s[&3428][..7], [8, 8, 0, 16, 748, 0, 4]);
}

#[test]
fn intersecting_cuts_preserve_deeper_sites_including_the_endpoint() {
    let r = scene(1461, 3, 1, 107)[&3225];
    assert_eq!(r[..8], [1, 1, 0, 2, 50, 0, 1, 357]);
    assert_eq!(r[8], 6 | (3380 << 5) | (6 << 19) | (1 << 24));
    let s = scene(916, 0, 255, 31);
    // The later depth-three sweep reads four. The alternative probe also
    // reads four on this body but supports a declaration.
    assert_eq!(s[&2695][12], 5 | (2005 << 5) | (5 << 19));
    assert_eq!(s[&2690][12], 5 | (63 << 5) | (5 << 19) | (1 << 24));
}

#[test]
fn the_cli_requires_one_actual_history_group() {
    let run = |args: &str| {
        Command::new(env!("CARGO_BIN_EXE_cam-rank"))
            .arg("scene")
            .args(args.split_whitespace())
            .output()
            .unwrap()
    };
    assert!(run("1 0 255").status.success());
    for bad in [
        "",
        "941 1",
        "941 1 17 2",
        "0 1 17",
        "1621 0 255",
        "941 1 1",
        "941 5 17",
        "941 1 0",
        "941 1 273",
        "A 1 17",
    ] {
        let output = run(bad);
        assert!(!output.status.success(), "{bad}");
        assert!(output.stdout.is_empty());
    }
}
