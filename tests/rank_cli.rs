use std::process::Command;

#[test]
fn no_test_labels_in_the_teaching_protocol() {
    for args in [
        ["teach", "test"],
        ["audit", "unknown"],
        ["play", "small"],
        ["offer", "all"],
    ] {
        let run = Command::new(env!("CARGO_BIN_EXE_cam-rank"))
            .args(args)
            .output()
            .unwrap();
        assert!(!run.status.success());
        assert!(run.stdout.is_empty());
    }
}

#[test]
fn the_offer_contains_all_twenty_two_histories_and_only_public_effects() {
    let run = Command::new(env!("CARGO_BIN_EXE_cam-rank"))
        .args(["offer", "small"])
        .output()
        .unwrap();
    assert!(
        run.status.success(),
        "{}",
        String::from_utf8_lossy(&run.stderr)
    );
    let out = run.stdout;
    assert_eq!(&out[..8], b"CAMRANK1");
    let int = |i: usize| u32::from_le_bytes(out[i..i + 4].try_into().unwrap());
    assert_eq!((int(8), int(12), int(16)), (2, 1, 264));
    let mut at = 20;
    for goal in 1..=12 {
        let mut coverage = [0u32; 5];
        for _ in 0..22 {
            let history = int(at + 4) as usize;
            let mask = int(at + 8);
            let m = int(at + 12);
            assert_eq!(int(at), goal);
            assert!(mask != 0 && mask <= 255 && m > 0 && m <= 11185);
            assert_eq!(coverage[history] & mask, 0);
            coverage[history] |= mask;
            at += 16 + 12 * 8;
            let mut last = 0;
            for _ in 0..m {
                let code = int(at);
                assert!(last < code && code <= 11185);
                last = code;
                at += 5 * 4 + 9 * 8;
            }
        }
        assert_eq!(coverage, [255; 5]);
    }
    assert_eq!(at, out.len());
}
