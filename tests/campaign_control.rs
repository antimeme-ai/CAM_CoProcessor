use cam_coprocessor::Error;
use cam_coprocessor::campaign::{
    Engine, Policy, Port, Price, Receipt, Rule, Schedule, Ticket, Work, state,
};
use std::collections::BTreeMap;

type Row = (Vec<u8>, [u8; 2]);

fn layout() -> Vec<Row> {
    let mut rows = Vec::new();
    for d in 0..4 {
        for x in 0..6usize.pow(d) {
            let h: Vec<_> = (0..d)
                .rev()
                .map(|j| (x / 6usize.pow(j) % 6) as u8)
                .collect();
            if h.windows(2).any(|p| p[0] > p[1]) {
                continue;
            }
            for k in 1..=4 - d as u8 {
                for n2 in 0..=k {
                    rows.push((h.clone(), [n2, k - n2]));
                }
            }
        }
    }
    rows
}

#[test]
fn the_complete_policy_has_only_the_actions_physically_available() {
    let rows = layout();
    assert_eq!(rows.len(), 285);
    assert!(Policy::decode(&[0; 284]).is_err());
    assert!(Policy::decode(&[0; 286]).is_err());
    assert!(state(&[0, 2, 6], [1, 0]).is_err());
    assert!(state(&[0, 1, 1], [2, 0]).is_err());
    assert!(state(&[0, 1, 1, 1], [0, 1]).is_err());
    assert!(state(&[], [0, 0]).is_err());
    assert!(state(&[], [255, 1]).is_err());
    let mut counts = [0; 4];
    for (i, (mut h, a)) in rows.into_iter().enumerate() {
        h.reverse();
        assert_eq!(state(&h, a), Ok(i));
        let k = a[0] + a[1];
        counts[k as usize - 1] += 1;
        let mut bytes = [0; 285];
        for b in 0u8..=255 {
            bytes[i] = b;
            let good = b == 0
                || ((b & 3 == 2 && a[0] > 0 || b & 3 == 3 && a[1] > 0)
                    && b < if k == 2 { 32 } else { 4 });
            assert_eq!(Policy::decode(&bytes).is_ok(), good, "{i} {b}");
        }
    }
    assert_eq!(counts, [168, 84, 28, 5]);
}

#[test]
fn a_committed_reply_beats_an_identical_count_state_even_after_treatment() {
    let engine = Engine::new();
    // Two profiles differ only in which of the first two answers was low.
    // Always open a 2. At 2 left, buy after 1 exactly when a 3 came first.
    let mut entries = [0; 285];
    for (i, (h, a)) in layout().iter().enumerate() {
        if a == &[3, 0] && h.is_empty() {
            entries[i] = 2;
        }
        if a == &[2, 0] && h.len() == 1 {
            entries[i] = 2 + if h == &[2] { 4 } else { 0 };
        }
    }
    for conflict in [0, 2] {
        entries[state(&[0, 2], [1, 0]).unwrap()] = conflict;
        let policy = Policy::decode(&entries).unwrap();
        for (pieces, chosen, tail) in [
            (
                [14, 10, 12, 0],
                [3, 1, 2, 0],
                vec![Port::North, Port::North, Port::T, Port::North],
            ),
            (
                [10, 14, 12, 0],
                [1, 3, 0, 0],
                vec![Port::North, Port::T, Port::North, Port::T],
            ),
        ] {
            let mut steps = vec![];
            let audit = engine
                .run(Rule::Learned(&policy), pieces, |s| steps.push(s))
                .unwrap();
            assert_eq!(audit.work.north, chosen);
            assert_eq!(
                steps[8..].iter().map(|s| s.ticket.port).collect::<Vec<_>>(),
                tail
            );
            assert_eq!(steps.last().unwrap().ticket.piece, 2);
        }
    }
}

#[test]
fn wrong_piece_repeated_ticket_invented_depth_or_failed_sensor_cannot_buy_a_reading() {
    let engine = Engine::new();
    for error in 0..5 {
        let mut issued = 0;
        let mut accepted = 0;
        let result = engine.operate(
            Rule::Collect(Schedule::Direct, Price::Standard),
            |t: Ticket| {
                let mut r = Receipt {
                    ticket: t,
                    depth: 2,
                };
                issued += 1;
                if issued == 3 {
                    match error {
                        0 => r.ticket.piece = 0,
                        1 => r.ticket.serial -= 1,
                        2 => r.ticket.port = Port::T,
                        3 => r.depth = 1,
                        _ => return Err(Error::InvalidStock),
                    }
                }
                Ok(r)
            },
            |_| accepted += 1,
        );
        assert!(result.is_err());
        assert_eq!((issued, accepted), (3, 2));
    }
}

fn letter(code: usize) -> (u8, u8) {
    if code == 0 {
        (1, 1)
    } else {
        (2 + (code - 1) as u8 / 3, 1 + (code - 1) as u8 % 3)
    }
}
fn book(index: usize) -> [(u8, u8); 4] {
    std::array::from_fn(|i| letter(index / 7usize.pow(3 - i as u32) % 7))
}
fn profiles(p: [(u8, u8); 4]) -> [u8; 4] {
    p.map(|(w, n)| (w - 1) * 10 + (n - 1) * 2)
}

// Specify purchases as a subset of positions within each opening group.
// A low on the other type, or a switch after treatment, cannot change it.
fn expected(p: [(u8, u8); 4], rule: u8, price: u8) -> Vec<usize> {
    let mut groups = [2, 3].map(|w| (0..4).filter(|&i| p[i].0 == w).collect::<Vec<_>>());
    if groups[1].len() > groups[0].len() {
        groups.swap(0, 1);
    }
    let mut order = vec![];
    for g in &groups {
        let h = |j: usize| p[g[j]].1 >= 2;
        for (j, &i) in g.iter().enumerate() {
            let take = match rule {
                0 => false,
                1 => true,
                _ => match g.len() {
                    1 => false,
                    2 | 3 => (0..j).all(h),
                    4 => match j {
                        0 => true,
                        1 => h(0),
                        2 => h(0) && (price == 13 || h(1)),
                        _ => h(0) && (h(1) || (price == 13 && h(2))),
                    },
                    _ => unreachable!(),
                },
            };
            if take {
                order.push(i);
            }
        }
    }
    if groups[0].len() == 3 && groups[1].len() == 1 {
        let answers = groups[0]
            .iter()
            .fold(0u16, |v, &i| v * 10 + u16::from(p[i].1));
        if match rule {
            3 => matches!(answers, 222 | 223 | 232 | 233 | 322 | 323 | 332 | 333),
            4 => matches!(answers, 221 | 231 | 331 | 223),
            5 => matches!(answers, 221 | 331 | 223 | 233),
            _ => false,
        } {
            order.push(groups[1][0]);
        }
    }
    order
}

fn verify(p: [(u8, u8); 4], checks: &[usize], got: &Work) -> [u8; 6] {
    let count = p.iter().filter(|x| x.0 > 1).count() as u8;
    let mut north = [0; 4];
    let mut saved = 0;
    let mut order = 0;
    for (j, &i) in checks.iter().enumerate() {
        north[i] = p[i].1;
        saved += u8::from(north[i] > 1);
        order |= (i as u8) << (j * 2);
    }
    assert_eq!(got.north, north);
    assert_eq!(got.west, p.map(|x| x.0));
    let mut signals = vec![];
    let mut removed = 0;
    for (i, (w, n)) in p.into_iter().enumerate() {
        signals.extend([w, north[i]]);
        removed += 6 + w + n;
        if w > 1 && north[i] < 2 {
            removed += 4 + w + n.max(2);
        }
    }
    assert_eq!(got.log().as_slice(), signals);
    let inquiries = checks.len() as u8;
    for fee in [Price::Standard, Price::Dear] {
        let gain = 88 * i16::from(count) - 96 + 24 * i16::from(saved)
            - i16::from(fee as u8) * i16::from(4 + inquiries);
        assert_eq!(got.net(fee), gain);
    }
    [
        4 + count - saved,
        4 + inquiries,
        count,
        count,
        removed,
        order,
    ]
}

#[test]
fn each_collector_buys_the_published_prefix_and_accounts_for_all_four_blanks() {
    let engine = Engine::new();
    for k in 0..2401 {
        let p = book(k);
        for id in 0..6 {
            for price in [Price::Standard, Price::Dear] {
                let rule = Rule::Collect(Schedule::try_from(id).unwrap(), price);
                let a = engine.run(rule, profiles(p), |_| {}).unwrap();
                let order = expected(p, id, price as u8);
                assert_eq!(a.row(), verify(p, &order, &a.work), "{k} {id} {price:?}");
            }
        }
    }
    assert!(Schedule::try_from(6u8).is_err());
    assert!(Price::try_from(12u8).is_err());
    assert!(
        engine
            .run(
                Rule::Collect(Schedule::Full, Price::Standard),
                [0, 0, 0, 25],
                |_| {}
            )
            .is_err()
    );
}

#[test]
fn return_to_the_first_piece_only_after_the_right_order_and_mandatory_treatment() {
    let engine = Engine::new();
    for (pieces, buy) in [([22, 12, 14, 10], true), ([22, 14, 12, 10], false)] {
        let mut tail = vec![];
        let a = engine
            .run(
                Rule::Collect(Schedule::Sparse, Price::Standard),
                pieces,
                |s| {
                    tail.push((s.ticket.piece, s.ticket.port));
                },
            )
            .unwrap();
        assert_eq!(a.work.north[0], if buy { 2 } else { 0 });
        assert_eq!(
            &tail[11..],
            &[(3, Port::T), (0, if buy { Port::North } else { Port::T })]
        );
    }
}

#[test]
fn trained_policy_bytes_select_the_earned_history_on_all_ordered_responses() {
    let rows = layout();
    let engine = Engine::new();
    let index = rows
        .iter()
        .cloned()
        .enumerate()
        .map(|(i, r)| (r, i))
        .collect::<BTreeMap<_, _>>();
    for j in 0..8 {
        let mut bytes = [0; 285];
        for (i, (_, a)) in rows.iter().enumerate() {
            let w = if a[1] == 0 || (a[0] > 0 && (i + j) % 3 != 0) {
                2
            } else {
                3
            };
            if (i + j) % 7 != 0 {
                bytes[i] = w + if a[0] + a[1] == 2 {
                    4 * ((11 * i + j) % 8) as u8
                } else {
                    0
                };
            }
        }
        let policy = Policy::decode(&bytes).unwrap();
        for k in 0..2401 {
            let p = book(k);
            let mut pending = (0..4).filter(|&i| p[i].0 != 1).collect::<Vec<usize>>();
            let mut checks = vec![];
            let mut history = vec![];
            while !pending.is_empty() {
                let n = pending.iter().filter(|&&i| p[i].0 == 2).count();
                history.sort_unstable();
                let code = bytes[index[&(history.clone(), [n as u8, (pending.len() - n) as u8])]];
                if code == 0 {
                    break;
                }
                let i = pending.remove(pending.iter().position(|&i| p[i].0 == code % 4).unwrap());
                checks.push(i);
                let (w, s) = p[i];
                history.push(3 * (w - 2) + s - 1);
                if pending.len() == 1 {
                    if code & (2 << s) != 0 {
                        checks.push(pending[0]);
                    }
                    break;
                }
            }
            let a = engine
                .run(Rule::Learned(&policy), profiles(p), |_| {})
                .unwrap();
            assert_eq!(a.row(), verify(p, &checks, &a.work));
        }
    }
}
