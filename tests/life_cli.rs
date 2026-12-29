//! Prices here come from the hand cases in the experience reviews.
//! They include both sets of paid actions on each of eight possible bodies.
use std::process::Command;

fn run(args: &[&str]) -> String {
    let output = Command::new(env!("CARGO_BIN_EXE_cam-life"))
        .args(args)
        .output()
        .unwrap();
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    String::from_utf8(output.stdout).unwrap()
}

#[test]
fn the_next_tolerance_alone_can_reverse_the_opening() {
    let output = run(&["demo"]);
    let rows = output
        .lines()
        .skip(1)
        .map(|row| {
            let fields = row.split('\t').collect::<Vec<_>>();
            let numbers = fields[..10]
                .iter()
                .map(|s| s.parse::<u32>().unwrap())
                .collect::<Vec<_>>();
            (numbers, fields[10])
        })
        .collect::<Vec<_>>();
    // A, B, D1, P1, D2, P2, W, I, O, probes
    assert_eq!(
        rows,
        vec![
            (
                vec![901, 902, 0, 0, 8, 8, 56, 32, 676, 8],
                "dwell (4,4) at 5"
            ),
            (
                vec![901, 912, 1, 1, 8, 8, 32, 32, 562, 8],
                "dwell (12,4) at 3"
            ),
            (
                vec![901, 1102, 1, 2, 8, 8, 28, 32, 874, 2],
                "dwell (12,4) at 3"
            ),
            (
                vec![1221, 901, 4, 4, 6, 6, 34, 26, 920, 8],
                "dwell (12,4) at 14"
            ),
        ]
    );
}

#[test]
fn the_second_choice_depends_on_which_property_will_matter() {
    let need_radius = run(&["trace", "901", "912", "2"]);
    let need_response = run(&["trace", "901", "1102", "2"]);
    let common = "dwell (12,4) at 3 -> 2  mask 102";
    for trace in [&need_radius, &need_response] {
        assert!(trace.contains(common), "{trace}");
        assert_eq!(trace.matches("survey").count(), 2);
    }
    assert!(need_radius.contains("probe (12,2) -> 0  mask 6"));
    assert!(need_radius.contains("goal 912  prior 6"));
    assert!(need_response.contains("dwell (4,4) at 4 -> 3  mask 34"));
    assert!(need_response.contains("goal 1102  prior 34"));
    let early = run(&["trace", "1221", "901", "1"]);
    assert!(early.contains("goal 901  prior 17"));
    assert_eq!(early.lines().filter(|l| l.contains(" -> ")).count(), 3);
}

#[test]
fn hidden_damage_is_charged_despite_identical_readings() {
    let valid = run(&["swap", "1082", "0", "1", "1"]);
    let stale = run(&["swap", "1082", "0", "1", "5"]);
    for response in [
        "dwell (20,3) at 3 -> 3  mask 1",
        "dwell (11,4) at 3 -> 3  mask 1",
    ] {
        assert!(valid.contains(response));
        assert!(stale.contains(response));
    }
    assert!(valid.contains("declared true  survey true  W 0  V 0  O 23"));
    assert!(
        stale.contains("declared true  survey false  W 0  V 30  O 41  first loss 1  conflict 0")
    );
    let contradiction = run(&["swap", "901", "1", "4", "1"]);
    assert!(
        contradiction
            .contains("declared false  survey false  W 7  V 0  O 25  first loss 0  conflict 1")
    );
}

#[test]
fn invalid_inputs_and_existing_output_directories_fail() {
    for args in [
        &["trace", "0", "901", "1"][..],
        &["trace", "1", "1621", "1"],
        &["trace", "901", "902", "0"],
        &["swap", "1", "3", "1", "1"],
        &["swap", "1", "0", "1", "9"],
        &["small", "."],
        &["unknown"],
    ] {
        let out = Command::new(env!("CARGO_BIN_EXE_cam-life"))
            .args(args)
            .output()
            .unwrap();
        assert!(!out.status.success(), "{args:?}");
        assert!(!out.stderr.is_empty());
    }
}

#[cfg(unix)]
#[test]
fn malformed_body_id_is_a_usage_error_even_for_non_utf8_bytes() {
    use std::{ffi::OsStr, os::unix::ffi::OsStrExt};
    let out = Command::new(env!("CARGO_BIN_EXE_cam-life"))
        .args(["trace", "901", "901"])
        .arg(OsStr::from_bytes(&[255]))
        .output()
        .unwrap();
    let message = String::from_utf8_lossy(&out.stderr);
    assert_eq!(out.status.code(), Some(1), "{message}");
    assert!(
        message
            .lines()
            .any(|line| line == "cam-life trace A B BODY")
    );
}
