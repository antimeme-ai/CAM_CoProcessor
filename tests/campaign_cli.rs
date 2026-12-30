use std::{
    fs,
    io::Write,
    process::{Command, Output, Stdio},
};

fn run(args: &[&str], bytes: &[u8]) -> Output {
    let mut child = Command::new(env!("CARGO_BIN_EXE_cam-campaign"))
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    child.stdin.take().unwrap().write_all(bytes).unwrap();
    child.wait_with_output().unwrap()
}

#[test]
fn log_bytes_expose_no_unpurchased_answers_or_uncharged_material_survey() {
    let root = std::env::temp_dir().join(format!("cam-log-{}", std::process::id()));
    fs::create_dir(&root).unwrap();
    let path = root.join("audit");
    let file = path.to_str().unwrap();
    let args = &["log", "13", "0", file];
    for wrong in [
        &[][..],
        &[10, 12, 10][..],
        &[0, 1, 2, 3, 4][..],
        &[0, 1, 2, 3, 4, 5, 6, 25][..],
    ] {
        let o = run(args, wrong);
        assert!(!o.status.success());
        assert!(o.stdout.is_empty() && !path.exists());
    }
    let bytes = [10, 10, 10, 10, 12, 12, 12, 12];
    let out = run(args, &bytes);
    assert!(out.status.success());
    assert_eq!(out.stdout, [2, 0].repeat(8));
    let expected = [8, 4, 4, 4, 68, 0, 8, 4, 4, 4, 72, 0];
    assert_eq!(fs::read(&path).unwrap(), expected);
    assert!(!run(args, &bytes).status.success());
    assert_eq!(fs::read(&path).unwrap(), expected);
    fs::remove_file(path).unwrap();
    fs::remove_dir(root).unwrap();
}

#[test]
fn audit_records_use_the_announced_order_and_have_one_row_for_every_delivery() {
    for args in [
        vec!["audit", "7"],
        vec!["audit", "13", "13"],
        vec!["audit"],
        vec!["other"],
    ] {
        assert!(!run(&args, &[0; 285]).status.success());
    }
    for n in [0, 284, 286, 569, 571] {
        let o = run(&["audit", "14"], &vec![0; n]);
        assert!(!o.status.success());
        assert!(o.stdout.is_empty());
    }
    let mut bytes = [0; 570];
    bytes[569] = 1;
    let o = run(&["audit", "13"], &bytes);
    assert!(!o.status.success() && o.stdout.is_empty());
    bytes[569] = 0;
    // Last of two policies buys one type 3 if it is the sole high.
    bytes[285] = 3;
    let out = run(&["audit", "13"], &bytes);
    assert!(out.status.success());
    assert_eq!(out.stdout.len(), 2 * 2401 * 6);
    let at = |row| &out.stdout[row * 6..row * 6 + 6];
    assert_eq!(at(0usize), [4, 4, 0, 0, 32, 0]);
    assert_eq!(at(1), [5, 4, 1, 1, 41, 0]);
    assert_eq!(at(6), [5, 4, 1, 1, 46, 0]);
    assert_eq!(at(2400), [8, 4, 4, 4, 88, 0]);
    assert_eq!(at(2401 + 6), [4, 5, 1, 1, 36, 3]);
    assert_eq!(at(2401 + 4 * 49), [5, 5, 1, 1, 43, 1]);
}

#[test]
fn trace_records_the_actual_interleaving_and_the_private_survey_at_the_end() {
    let o = run(&["show", "13", "4", "22", "12", "14", "10"], &[]);
    assert!(o.status.success());
    let t = String::from_utf8(o.stdout).unwrap();
    assert!(t.contains("11 3 T 2 Required"));
    assert!(t.contains("12 0 North 2 Collect"));
    assert!(t.contains("strokes=5 points=8 declarations=4 passes=4 net=112.0"));
    assert!(t.find("survey").unwrap() > t.find("12 0 North").unwrap());
    assert!(
        !run(&["show", "13", "4", "22", "12", "14", "25"], &[])
            .status
            .success()
    );
}
