//! Check joint outcomes before pricing them. No summaries in the raw oracle.
use cam_coprocessor::fixtures::Goal;
use cam_coprocessor::search::{Catalogue, ColdPartition, Outcome, Plan, code};
use cam_coprocessor::{Action, Body, Mode, Problem, Site, Tool};
use std::collections::{BTreeMap, BTreeSet};

fn tool(p: &Problem, mask: u8, limit: u16) -> Tool<'_> {
    Tool::new(p, 1, &p.blank(), mask, limit, Mode::Dual).unwrap()
}

fn prior(id: u32) -> Problem {
    Goal::by_id(id).unwrap().problem()
}

fn key(groups: &[u8]) -> u32 {
    (0..8)
        .map(|i| {
            let group = groups.iter().find(|&&g| g & (1 << i) != 0).unwrap();
            group.trailing_zeros() << (i * 3)
        })
        .sum()
}

fn partitions(members: u8, current: &mut Vec<u8>, visit: &mut impl FnMut(&[u8])) {
    if members == 0 {
        visit(current);
        return;
    }
    let i = members.trailing_zeros();
    for g in 1..=members {
        if g & (1 << i) != 0 && g & members == g {
            current.push(g);
            partitions(members ^ g, current, visit);
            current.pop();
        }
    }
}

#[test]
fn the_complete_envelope_is_not_just_a_list_of_live_sets() {
    // Enumerate all 4,140 set partitions. Compare with the first-response cases.
    let mut want = BTreeSet::from([0]);
    for wide in [vec![17], vec![1, 16]] {
        let mut tail = vec![vec![238]];
        for a in [vec![102], vec![6, 96]] {
            for b in [vec![136], vec![8, 128]] {
                tail.push([a.clone(), b].concat());
            }
        }
        for a in [vec![34], vec![2, 32]] {
            for b in [vec![204], vec![12, 192], vec![4, 8, 192], vec![8, 196]] {
                tail.push([a.clone(), b].concat());
            }
            for b in [vec![68], vec![4, 64]] {
                for c in [vec![136], vec![8, 128]] {
                    tail.push([a.clone(), b.clone(), c].concat());
                }
            }
        }
        for t in tail {
            want.insert(key(&[wide.clone(), t].concat()));
        }
    }
    assert_eq!(want.len(), 43);
    let mut n = 0;
    partitions(255, &mut vec![], &mut |g| {
        n += 1;
        let k = key(g);
        let got = ColdPartition::new(k);
        assert_eq!(got.is_some(), want.contains(&k), "{g:?}");
        if let Some(p) = got {
            assert_eq!(p.number(), k);
            let actual: BTreeSet<u8> = p.masks().into_iter().filter(|&m| m != 0).collect();
            assert_eq!(actual, g.iter().copied().collect());
        }
    });
    assert_eq!(n, 4140);
    for code in [1, 8 << 3, 0xfac648, 0x1000000, 0xffff_ffff] {
        assert_eq!(ColdPartition::new(code), None, "{code:x}");
    }
    assert!(ColdPartition::new(0xfac688).is_some());
}

type World = (Body, Vec<u8>);
type Values = BTreeMap<u32, u32>;
fn actions(p: &Problem) -> impl Iterator<Item = Action> + '_ {
    (0..p.bands().len())
        .map(|i| Action::Probe(Site(i)))
        .chain((1..=16).flat_map(|d| p.segments().map(move |(i, _)| Action::Cut(i, d))))
}

fn act(p: &Problem, worlds: &[World], a: Option<Action>) -> Option<BTreeMap<u8, Vec<World>>> {
    let mut groups = BTreeMap::new();
    for (body, surface) in worlds {
        let mut z = surface.clone();
        let y = a.map_or(0, |action| p.apply(&mut z, *body, action).unwrap());
        if z.iter().zip(p.bands()).any(|(x, b)| *x > b.hi) {
            return None;
        }
        groups.entry(y).or_insert_with(Vec::new).push((*body, z));
    }
    Some(groups)
}

fn exact(p: &Problem, group: &[World]) -> BTreeMap<Vec<u8>, u32> {
    let active = group.iter().any(|(_, z)| p.score(z).unwrap().remaining > 0);
    let mut options = BTreeMap::new();
    for a in std::iter::once(None).chain(actions(p).filter(|_| active).map(Some)) {
        let Some(leaves) = act(p, group, a) else {
            continue;
        };
        let mut masks = Vec::new();
        let mut d = 0;
        for g in leaves.values() {
            masks.push(g.iter().fold(0, |m, (h, _)| m | h.bit()));
            if g.iter().all(|(_, z)| p.score(z).unwrap().remaining == 0) {
                d += g.len() as u32;
            }
        }
        masks.sort_unstable();
        let best = options.entry(masks).or_insert(0);
        *best = d.max(*best);
    }
    options
}

fn raw(p: &Problem) -> BTreeMap<u32, Values> {
    let worlds = Body::ALL.map(|b| (b, p.blank()));
    let mut starts = BTreeMap::from([(0, BTreeMap::from([(0, 0)]))]);
    for opening in actions(p) {
        // Every probe on a fresh blank is identical including the reading.
        if matches!(opening,Action::Probe(Site(i)) if i>0) {
            continue;
        }
        let Some(groups) = act(p, &worlds, Some(opening)) else {
            continue;
        };
        let mut menu = vec![(Vec::new(), 0)];
        for group in groups.values() {
            let children = exact(p, group);
            let mut rows = Vec::new();
            for (prev, d) in &menu {
                for (m, f) in &children {
                    rows.push(([prev.clone(), m.clone()].concat(), d + f));
                }
            }
            menu = rows;
        }
        starts.insert(
            code(p, opening),
            menu.into_iter().map(|(m, d)| (key(&m), d)).collect(),
        );
    }
    starts
}

fn commands(p: &Problem, plan: &Plan) -> Vec<u32> {
    std::iter::once(plan.first)
        .chain(plan.branches.iter().map(|b| b.second))
        .map(|x| x.map_or(0, |a| code(p, a)))
        .collect()
}

#[test]
fn actual_opening_classes_match_raw_strokes() {
    let p = prior(901);
    let t = tool(&p, 255, 2);
    let c = Catalogue::new(&t).unwrap();
    let menu = c.cold_menu().unwrap();
    let expected = raw(&p);
    let mut total = 0;
    let mut all = BTreeMap::new();
    for r in &menu.starts {
        total += r.count;
        assert_eq!(r.count, if r.code == 1 { 225 } else { 1 });
        let values: Values = r.values.iter().map(|(m, d)| (m.number(), *d)).collect();
        if r.code == 1 {
            assert_eq!(values.len(), 5);
        }
        assert!(all.insert(r.code, values).is_none());
    }
    assert_eq!(total, 236);
    assert_eq!(all, expected);
    let entry = menu
        .plans
        .iter()
        .find(|(k, _)| k.number() == 0xf6c648)
        .unwrap();
    assert_eq!(entry.1.score.declarations, 1);
    assert_eq!(commands(&p, &c.best()), [2003, 3373, 2688, 63]);
}

#[test]
fn best_tree_and_full_solver_agree_on_ties_and_prices() {
    for id in [901, 912, 970, 1081, 1102, 1221, 1465, 1620] {
        let p = prior(id);
        let t = tool(&p, 255, 2);
        let c = Catalogue::new(&t).unwrap();
        let menu = c.cold_menu().unwrap();
        let f = c.frontier();
        for n in 0..15u32 {
            let mut price = [Outcome::default(); 256];
            for i in 1..=255u32 {
                let base = 2 * i.count_ones();
                let loss = match (i, n) {
                    (6 | 96, 1) => 4,
                    (_, 0 | 1) => 0,
                    (6 | 96, _) => n % 5,
                    _ if i.is_power_of_two() => 0,
                    _ => 2 * ((i * n + 1) % (i.count_ones() + 1)),
                };
                price[i as usize].declarations = base - loss;
            }
            let (exact, key) = f.select(&price, 2);
            let mut result = None;
            for (part, plan) in &menu.plans {
                let mut k = plan.score.key().map(|x| 2 * x);
                for m in part.masks() {
                    k[0] += i64::from(price[m as usize].declarations);
                }
                let rank = (k, std::cmp::Reverse(commands(&p, plan)));
                if result.as_ref().is_none_or(|(a, _)| rank > *a) {
                    result = Some((rank, plan));
                }
            }
            let ((got, _), plan) = result.unwrap();
            assert_eq!(got, key);
            assert_eq!(plan, &exact, "{id} {n}");
        }
    }
}

#[test]
fn reject_conditioned_beliefs_or_different_time_limits() {
    let p = prior(901);
    for (mask, slots) in [(6, 2), (255, 1), (255, 3)] {
        let t = tool(&p, mask, slots);
        assert!(Catalogue::new(&t).and_then(|c| c.cold_menu()).is_err());
    }
}

#[test]
fn a_blank_after_a_paid_probe_is_not_a_fresh_job() {
    let p = prior(901);
    let mut t = tool(&p, 255, 3);
    let r = t.propose(Action::Probe(Site(0))).unwrap();
    t.commit(r).unwrap();
    t.observe(Some(cam_coprocessor::Reading::exact(r, 0)))
        .unwrap();
    assert_eq!(t.mask(), 255);
    assert_eq!(t.remaining(), 2);
    assert!(Catalogue::new(&t).unwrap().cold_menu().is_err());
}
