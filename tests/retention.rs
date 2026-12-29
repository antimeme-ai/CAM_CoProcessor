use cam_coprocessor::Error;
use cam_coprocessor::retention::{Cell, Summary, Value, evaluate, fit};
use cam_coprocessor::search::Outcome;

const WITNESS: [u8; 8] = [1, 2, 4, 8, 16, 32, 64, 128];
const RING: [bool; 8] = [false, false, false, false, true, true, true, true];

fn reading(history: u8, body: usize) -> u32 {
    [[0; 4], [5, 4, 3, 2], [7, 6, 4, 4]][history as usize][body % 4]
}

// Synthetic scores label subset rows. Each field is already a sum over
// members. The prefix material follows the real witness law.
fn score(c: &mut Cell, d: u32, p: u32) {
    let n = c.mask.count_ones();
    let paid: u32 = (0..8)
        .filter(|i| c.mask & (1 << i) != 0)
        .map(|i| reading(c.history, i) * if i < 4 { 5 } else { 13 })
        .sum();
    c.full = Outcome {
        declarations: d,
        passes: p,
        remaining: 3 * (n - p),
        interactions: 2 * n,
        optional: paid + u32::from(c.mask),
        probes: n - d,
    };
    c.rule = Outcome {
        declarations: d.saturating_sub(1),
        passes: p.saturating_sub(1),
        remaining: 4 * (n - p.saturating_sub(1)),
        optional: c.full.optional + 1,
        probes: n,
        ..c.full
    };
}

fn rows() -> Vec<Cell> {
    let mut result = Vec::new();
    for history in 0..3 {
        for mask in 1..=u8::MAX {
            let y = reading(history, mask.trailing_zeros() as usize);
            let base = (0..8)
                .filter(|&i| reading(history, i) == y)
                .fold(0, |bits, i| bits | 1 << i);
            if mask & base == mask {
                let mut c = Cell {
                    history,
                    base,
                    mask,
                    ..Cell::default()
                };
                let p = (u32::from(mask) + u32::from(history)) % (mask.count_ones() + 1);
                score(&mut c, p, p);
                result.push(c);
            }
        }
    }
    assert_eq!(result.len(), 288);
    result
}

fn result(cells: &[Cell]) -> Summary {
    evaluate(cells, &WITNESS, &RING).unwrap()
}

fn fields(v: Value) -> [u32; 12] {
    let mut f = [0; 12];
    for (out, k) in [(v.full, 0), (v.rule, 6)] {
        f[k..k + 6].copy_from_slice(&[
            out.declarations,
            out.passes,
            out.remaining,
            out.interactions,
            out.optional,
            out.probes,
        ]);
    }
    f
}

// Filter the original cells by inverse image of the supplied partition.
// This checks all fields independently of the evaluator's table lookup.
fn check(cells: &[Cell], partition: &[u8], actual: [Value; 3]) {
    for (h, v) in actual.into_iter().enumerate() {
        let mut expected = [0; 12];
        let mut covered = 0;
        for c in cells.iter().filter(|c| c.history as usize == h) {
            if partition.iter().any(|side| c.base & side == c.mask) {
                assert_eq!(covered & c.mask, 0);
                covered |= c.mask;
                for (sum, x) in expected.iter_mut().zip(fields(Value {
                    full: c.full,
                    rule: c.rule,
                })) {
                    *sum += x;
                }
            }
        }
        assert_eq!(covered, 255);
        assert_eq!(fields(v), expected, "history {h}, partition {partition:?}");
    }
}

#[test]
fn old_facts_and_every_fixed_question_recover_the_correct_current_rows() {
    let mut cells = rows();
    let summary = result(&cells);
    let properties: [&[u8]; 8] = [
        &[255],
        &[85, 170],
        &[51, 204],
        &[17, 34, 68, 136],
        &[15, 240],
        &[5, 10, 80, 160],
        &[3, 12, 48, 192],
        &WITNESS,
    ];
    for (sides, actual) in properties.into_iter().zip(summary.properties) {
        check(&cells, sides, actual);
    }
    assert_eq!(summary.cheap_radius, summary.properties[4]);
    assert_eq!(summary.questions[0], [Value::default(); 3]);
    for q in 1..=127u8 {
        check(&cells, &[q, !q], summary.questions[q as usize]);
    }
    cells.reverse();
    assert_eq!(result(&cells), summary);
}

#[test]
fn complementary_questions_visit_every_proper_mask_once() {
    let cells = rows();
    let summary = result(&cells);
    let mut consumed = 0;
    for (h, count) in [254, 764, 621].into_iter().enumerate() {
        let mut expected = [0; 12];
        let mut intersections = 0;
        for c in cells.iter().filter(|c| c.history as usize == h) {
            consumed += c.mask.count_ones();
            let copies = (1u32 << (8 - c.base.count_ones())) - u32::from(c.mask == c.base);
            intersections += copies;
            for (sum, x) in expected.iter_mut().zip(fields(Value {
                full: c.full,
                rule: c.rule,
            })) {
                *sum += copies * x;
            }
        }
        assert_eq!(intersections, count);
        let mut total = [0; 12];
        for q in &summary.questions[1..] {
            for (sum, x) in total.iter_mut().zip(fields(q[h])) {
                *sum += x;
            }
        }
        assert_eq!(total, expected);
    }
    assert_eq!(consumed, 1080);
}

#[test]
fn selecting_before_or_after_the_current_reading_has_distinct_question_ids() {
    // A small score model with the timing reversal of goal 1130.
    let mut cells = rows();
    for c in &mut cells {
        let d = if c.mask & 240 != 0 {
            0
        } else if c.history == 0 && c.mask & 3 != 0 {
            1
        } else {
            c.mask.count_ones()
        };
        score(c, d, d);
    }
    let s = result(&cells);
    assert_eq!(s.by_goal, 15);
    assert_eq!(s.questions[15].map(|v| v.full.declarations), [1, 4, 4]);
    assert_eq!(s.by_history, [12, 15, 15]);
    let choices: Vec<_> = s
        .by_reading
        .iter()
        .map(|c| (c.history, c.base, c.question, c.value.full.declarations))
        .collect();
    assert_eq!(
        choices,
        [
            (0, 255, 12, 2),
            (1, 136, 8, 1),
            (1, 68, 4, 1),
            (1, 34, 2, 1),
            (1, 17, 1, 1),
            (2, 204, 12, 2),
            (2, 34, 2, 1),
            (2, 17, 1, 1)
        ]
    );
    for (h, &q) in s.by_history.iter().enumerate() {
        let late: u32 = s
            .by_reading
            .iter()
            .filter(|c| c.history as usize == h)
            .map(|c| c.value.full.declarations)
            .sum();
        assert_eq!(late, s.questions[q as usize][h].full.declarations);
    }
}

#[test]
fn unequal_sides_compete_by_summed_declarations_then_smallest_id() {
    let mut cells = rows();
    // Goal 1442's Full (declarations, physical passes) for all subsets of 204.
    for c in &mut cells {
        let (d, p) = if c.history == 2 && c.base == 204 {
            match c.mask {
                64 | 72 | 128 | 192 | 200 => (1, 1),
                68 | 76 | 136 | 196 | 204 => (0, 1),
                _ => (0, 0),
            }
        } else {
            (0, 0)
        };
        score(c, d, p);
    }
    let s = result(&cells);
    for (q, p) in [(4, 1), (64, 1), (76, 2)] {
        let v = s.questions[q][2].full;
        assert_eq!((v.declarations, v.passes), (1, p));
    }
    let c = &s.by_reading[5];
    assert_eq!((c.history, c.base, c.question), (2, 204, 4));
    assert_eq!((c.value.full.declarations, c.value.full.passes), (1, 1));
    assert_eq!(c.value.rule.declarations, 0);
    // A tie on every question includes questions constant on this group.
    for row in &mut cells {
        score(row, row.mask.count_ones(), row.mask.count_ones());
    }
    let s = result(&cells);
    let c = &s.by_reading[5];
    assert_eq!((c.question, c.value.full.declarations), (1, 4));
    assert_eq!(
        c.value.full,
        cells
            .iter()
            .find(|r| r.history == 2 && r.mask == 204)
            .unwrap()
            .full
    );
}

#[test]
fn fit_sums_only_full_declarations_and_widens_before_adding() {
    let mut totals = [[Value::default(); 3]; 128];
    totals[0][0].full.declarations = u32::MAX;
    assert_eq!(fit(&totals), 1);
    totals[1][0].full.declarations = u32::MAX;
    totals[7][0].full.declarations = u32::MAX;
    totals[7][2].full.declarations = 1;
    totals[13] = totals[7];
    totals[13][1].full.passes = 100;
    totals[13][1].rule.declarations = 100;
    assert_eq!(fit(&totals), 7);
}

#[test]
fn diagnoses_must_be_truthful_for_each_old_trial() {
    let cells = rows();
    for i in 0..8 {
        let mut ring = RING;
        ring[i] = !ring[i];
        assert_eq!(evaluate(&cells, &WITNESS, &ring), Err(Error::InvalidPrior));
        let mut w = WITNESS;
        w.swap(i, (i + 1) % 8);
        assert_eq!(evaluate(&cells, &w, &RING), Err(Error::InvalidPrior));
        for wrong in [0, 255, WITNESS[i] | WITNESS[(i + 1) % 8]] {
            let mut w = WITNESS;
            w[i] = wrong;
            assert_eq!(evaluate(&cells, &w, &RING), Err(Error::InvalidPrior));
        }
    }
}

#[test]
fn invalid_or_duplicate_subset_rows_and_impossible_scores_are_rejected() {
    let mut cells = rows();
    let invalid =
        |rows: &[Cell]| assert_eq!(evaluate(rows, &WITNESS, &RING), Err(Error::InvalidTask));
    invalid(&cells[1..]);
    cells.push(cells[0]);
    invalid(&cells);
    cells.pop();
    let last = cells.len() - 1;
    let c = cells[last];
    assert_eq!((c.history, c.base, c.mask), (2, 204, 204));
    for malformed in [
        cells[0],
        Cell { history: 3, ..c },
        Cell { base: 255, ..c },
        Cell { mask: 0, ..c },
        Cell { mask: 205, ..c },
    ] {
        cells[last] = malformed;
        invalid(&cells);
    }
    let mut c = c;
    score(&mut c, 1, 2);
    for bad in [
        Outcome {
            declarations: 3,
            ..c.full
        },
        Outcome {
            passes: 5,
            ..c.full
        },
        Outcome {
            remaining: 1,
            ..c.full
        },
        Outcome {
            remaining: u32::MAX,
            ..c.full
        },
        Outcome {
            interactions: 9,
            ..c.full
        },
        Outcome {
            probes: 7,
            ..c.full
        },
        Outcome {
            optional: 143,
            ..c.full
        },
        Outcome {
            optional: u32::MAX,
            ..c.full
        },
    ] {
        cells[last] = Cell { full: bad, ..c };
        invalid(&cells);
        cells[last] = Cell { rule: bad, ..c };
        invalid(&cells);
    }
    cells[last] = Cell {
        full: c.rule,
        rule: c.full,
        ..c
    };
    invalid(&cells);
}

#[test]
fn the_first_request_is_shared_by_the_whole_starting_group() {
    let mut cells = rows();
    let i = cells
        .iter()
        .position(|c| c.history == 2 && c.mask == 204)
        .unwrap();
    score(&mut cells[i], 1, 1);
    // Four live members. Three cuts and two probes cannot include even
    // one common opening, although the total of five fits the budget.
    cells[i].full.interactions = 5;
    cells[i].full.probes = 2;
    assert_eq!(
        evaluate(&cells, &WITNESS, &RING).err(),
        Some(Error::InvalidTask)
    );
}

#[test]
fn no_current_start_can_have_a_winning_immediate_stop() {
    let mut cells = rows();
    let i = cells
        .iter()
        .position(|c| c.history == 1 && c.mask == 17)
        .unwrap();
    // Fresh work patch, only the paid witness material on this prefix.
    let stop = Outcome {
        remaining: 6,
        optional: 90,
        ..Outcome::default()
    };
    cells[i].full = stop;
    cells[i].rule = stop;
    assert_eq!(
        evaluate(&cells, &WITNESS, &RING).err(),
        Some(Error::InvalidTask)
    );
}

#[test]
fn an_opening_probe_still_leaves_every_member_a_productive_last_cut() {
    let mut cells = rows();
    let i = cells
        .iter()
        .position(|c| c.history == 2 && c.mask == 204)
        .unwrap();
    let errors = [4, 7].map(|interactions| {
        let o = Outcome {
            interactions,
            probes: 4,
            remaining: 12,
            optional: 144,
            ..Outcome::default()
        };
        cells[i].full = o;
        cells[i].rule = o;
        evaluate(&cells, &WITNESS, &RING).err()
    });
    assert_eq!(errors, [Some(Error::InvalidTask); 2]);
}
