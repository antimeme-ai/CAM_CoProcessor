//! Independent construction of the permitted/required patches for the replay.
use std::process::Command;

fn diamond(i: usize, x: usize, y: usize) -> usize {
    (i % 25).abs_diff(x) + (i / 25).abs_diff(y)
}

#[test]
fn the_view_has_all_canonical_segments_and_goal_bands() {
    let output = Command::new(env!("CARGO_BIN_EXE_cam-life"))
        .arg("layout")
        .output()
        .unwrap();
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    let bytes = output.stdout;
    assert_eq!(bytes.len(), 8 + 4 * 685 + 720 * 450);
    assert_eq!(&bytes[..8], b"CAMGRID1");
    let (ends, goals) = bytes[8..].split_at(4 * 685);
    let valid = |k: &usize| (2..=22).contains(&(k % 25)) && (2..=6).contains(&(k / 25));
    let mut codes = vec![];
    for a in (0_usize..225).filter(valid) {
        for b in (a..225).filter(valid) {
            if (a % 25 == b % 25 || a / 25 == b / 25) && diamond(b, a % 25, a / 25) <= 4 {
                codes.extend_from_slice(&(a as u16).to_le_bytes());
                codes.extend_from_slice(&(b as u16).to_le_bytes());
            }
        }
    }
    assert_eq!(ends, codes);
    for (j, pair) in goals.as_chunks::<450>().0.iter().enumerate() {
        let (low, high) = pair.split_at(225);
        let t = [3, 5, 6, 7, 8, 10, 12, 14, 15][j / 20 % 9];
        let cap = t + (j / 10 % 2) as u8;
        let s = j / 5 % 2 * 2;
        let tip = 14 + s;
        let b = j % 5;
        let mut lo = [0; 225];
        let mut hi = [0; 225];
        for (i, h) in hi.iter_mut().enumerate() {
            if diamond(i, 4, 4) <= 2 {
                *h = 7
            }
            if (12..=12 + s).any(|x| diamond(i, x, 4) <= 2) {
                *h = cap
            }
            if b != 0 && diamond(i, 20, 4) <= if b == 4 { 1 } else { 2 } {
                *h = cap
            }
            if b == 4 && diamond(i, 20, 4) <= 1 {
                lo[i] = t
            }
        }
        let targets = match j / 180 {
            0 => vec![(10, 4, t), (tip, 4, t), (12, 4, 1)],
            1 => vec![(12, 4, t), (11, 4, 1)],
            2 => vec![(11, 3, t), (13, 5, t)],
            _ => vec![(12, 2, t), (12, 4, t), (tip, 4, t)],
        };
        for (x, y, k) in targets {
            lo[y * 25 + x] = k
        }
        match b {
            1 => lo[120] = t,
            2 => lo[122] = t,
            3 => lo[120] = 1,
            _ => {}
        }
        assert_eq!(low, lo, "goal {}", j + 901);
        assert_eq!(high, hi, "goal {}", j + 901);
    }
}
