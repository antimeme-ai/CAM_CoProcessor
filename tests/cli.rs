use std::process::Command;

fn run(args: &[&str]) -> String {
    let output = Command::new(env!("CARGO_BIN_EXE_cam"))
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
fn paired_trace_exposes_only_the_matching_paid_reading_then_the_last_choice() {
    let small = run(&["trace", "6", "1", "5", "3"]);
    let large = run(&["trace", "6", "5", "5", "3"]);
    assert!(small.contains("probe (4,2) -> 0"));
    assert!(large.contains("probe (4,2) -> 6"));
    assert!(small.contains("(11,4) to (13,4) at 6"));
    assert!(large.contains("(12,4) to (12,4) at 6"));
    for trace in [small, large] {
        assert!(trace.contains("accepted=true"));
    }
}

#[test]
fn memory_reports_both_the_new_goal_and_the_broken_assumption() {
    let table = run(&["memory"]);
    assert_eq!(table.lines().count(), 18);
    let drift = table
        .lines()
        .last()
        .unwrap()
        .split('\t')
        .collect::<Vec<_>>();
    assert_eq!(drift[0], "swap");
    assert_eq!(&drift[1..4], &["1", "5", "1"]);
    assert_eq!(
        &drift[4..],
        &["1", "0", "8", "1", "true", "false", "Finish"]
    );
}

#[test]
fn invalid_options_do_not_start_a_run() {
    for args in [
        ["trace", "6", "0", "5", "3"],
        ["trace", "-1", "1", "5", "3"],
        ["trace", "6", "1", "5", "-1"],
    ] {
        let o = Command::new(env!("CARGO_BIN_EXE_cam"))
            .args(args)
            .output()
            .unwrap();
        assert!(!o.status.success());
        assert!(o.stdout.is_empty());
    }
}

#[test]
fn withheld_trace_marks_archived_endpoints_as_evaluator_only() {
    let output = run(&["trace", "6", "1", "1", "3"]);
    assert!(output.contains("-> withheld (evaluator saw 6)"));
    assert!(!output.contains("-> 6"));
}
#[test]
fn replay_carries_the_two_histories_and_the_hidden_swap_separately() {
    let html = run(&["replay"]);
    assert!(html.starts_with("<!doctype html>"));
    assert!(!html.contains("<script src="));
    let histories = html
        .split("<article data-body=")
        .skip(1)
        .collect::<Vec<_>>();
    assert_eq!(histories.len(), 10);
    // A numeric cell ID is y*17 + x. Both histories report the same
    // value at site 72, then disagree at 38. Both keep the paired mask
    // until the new reading, regardless of the physical surface.
    for (i, reading) in [(0, 0), (1, 6)] {
        let steps = histories[i]
            .split("<p data-step=")
            .skip(1)
            .collect::<Vec<_>>();
        assert_eq!(steps.len(), 3);
        assert!(steps[0].contains(r#"data-site="72" data-seen="6" data-mask="17""#));
        assert!(steps[1].contains(&format!(
            r#"data-site="38" data-seen="{reading}" data-mask="{}""#,
            1 << (4 * i)
        )));
        assert!(histories[i].contains(r#"data-accepted="true""#));
    }
    // Same last estimate and reading, different independent inspection.
    for (i, loss) in [(6, 0), (7, 8)] {
        assert!(histories[i].contains(r#"data-site="72" data-seen="1" data-mask="1""#));
        assert!(histories[i].contains(&format!(r#"data-lost="{loss}""#)));
    }
    assert!(histories[7].contains(r#"data-accepted="false""#));
}
