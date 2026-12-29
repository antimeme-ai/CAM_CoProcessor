//! Two separately paid jobs with a common body. A first-job decision has one
//! tree for all eight bodies. Only Known gets an initial singleton.
use crate::table::{Book, Prices, Runs, Table, diagnose, replay};
use cam_coprocessor::life::Contract;
use cam_coprocessor::search::{Catalogue, Outcome, Plan};
use cam_coprocessor::{Body, Mode, Problem, Tool};
use std::collections::BTreeMap;

pub const N: usize = 9;
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
#[repr(usize)]
pub enum Policy {
    Reset,
    Radius,
    Carry,
    Witness,
    Average,
    Blind,
    Choose,
    Both,
    Known,
}
use Policy::*;
pub const ALL: [Policy; N] = [
    Reset, Radius, Carry, Witness, Average, Blind, Choose, Both, Known,
];

impl Policy {
    pub fn id(self) -> usize {
        self as usize + 1
    }
    pub fn prior(self, observed: u8) -> u8 {
        match self {
            Reset => 255,
            Radius => Contract::Radius.prior(observed),
            _ => observed,
        }
    }
}

pub fn evaluate(first: &Runs, second: &Book, policy: Policy) -> (Outcome, Outcome) {
    let (mut a, mut b) = (Outcome::default(), Outcome::default());
    for (i, t) in first.iter().enumerate() {
        a.add(t.outcome());
        b.add(second.get(policy.prior(t.mask), i).outcome());
    }
    (a, b)
}

fn price(a: Outcome, b: Outcome) -> [i64; 5] {
    let x = a.key();
    let y = b.key();
    std::array::from_fn(|i| x[i] + y[i])
}

/// A small request can evaluate only the B supports that actually occur in
/// the frontier. The planner still gets the complete set of first choices.
pub fn planned(a: &Problem, b: &Problem) -> (Runs, Runs) {
    let tool = Tool::new(a, 1, &a.blank(), 255, 2, Mode::Dual).unwrap();
    let next = Catalogue::new(&tool).unwrap().frontier();
    let book = Book::solve(b, &next.masks());
    let (plan, expected) = next.select(&book.future, 1);
    let first = replay(a, 1, 0, 255, &plan);
    let (x, y) = evaluate(&first, &book, Both);
    assert_eq!(price(x, y), expected);
    let second = std::array::from_fn(|i| book.get(first[i].mask, i));
    (first, second)
}

#[derive(Default, Clone, Copy)]
pub struct Costs {
    pub d: u64,
    pub p: u64,
    pub w: u64,
    pub i: u64,
    pub o: u64,
    pub probes: u64,
}

impl Costs {
    pub fn record(&mut self, v: Outcome) {
        self.d += u64::from(v.declarations);
        self.p += u64::from(v.passes);
        self.w += u64::from(v.remaining);
        self.i += u64::from(v.interactions);
        self.o += u64::from(v.optional);
        self.probes += u64::from(v.probes);
    }
    pub fn add(&mut self, v: Self) {
        self.d += v.d;
        self.p += v.p;
        self.w += v.w;
        self.i += v.i;
        self.o += v.o;
        self.probes += v.probes;
    }
    fn key(self) -> [i64; 5] {
        [
            self.d as i64,
            self.p as i64,
            -(self.w as i64),
            -(self.i as i64),
            -(self.o as i64),
        ]
    }
}

#[derive(Clone, Copy, Default)]
pub struct Totals {
    pub a: Costs,
    pub b: Costs,
    /// Bits 2 and 1 mean A and B accepted. Second axis is Plan both.
    pub changes: [[u64; 4]; 4],
    pub different_first: u64,
    pub different_second: u64,
}

impl Totals {
    pub fn add(&mut self, v: &Self) {
        self.a.add(v.a);
        self.b.add(v.b);
        self.different_first += v.different_first;
        self.different_second += v.different_second;
        for (row, other) in self.changes.iter_mut().zip(v.changes) {
            for (dst, value) in row.iter_mut().zip(other) {
                *dst += value;
            }
        }
    }
    pub fn count(&self) -> u64 {
        self.a.d + self.b.d
    }
    fn key(&self) -> [i64; 5] {
        let mut v = self.a;
        v.add(self.b);
        v.key()
    }
}

#[derive(Clone, Copy)]
pub struct Entry {
    pub tree: usize,
    pub a: Outcome,
    pub b: Outcome,
    pub both: u8,
}

impl Entry {
    pub fn declared(self) -> u32 {
        self.a.declarations + self.b.declarations
    }
    pub fn key(self) -> [i64; 5] {
        price(self.a, self.b)
    }
}

pub struct Scan {
    pub trees: Vec<Runs>,
    pub pairs: Vec<[Entry; N]>,
    pub families: BTreeMap<u8, [Totals; N]>,
    pub totals: [Totals; N],
    /// For each observed A support, count actual trials. Policy::prior
    /// maps these deterministically to delivered supports.
    pub observed: [[u64; 256]; N],
}

struct Library<'a> {
    p: &'a Problem,
    cache: Vec<(Plan, usize)>,
    trees: Vec<Runs>,
}

impl Library<'_> {
    fn install(&mut self, runs: Runs) -> usize {
        if let Some(id) = self.trees.iter().position(|t| t == &runs) {
            return id;
        }
        self.trees.push(runs);
        self.trees.len() - 1
    }
    fn issue(&mut self, plan: Plan) -> usize {
        if let Some((_, id)) = self.cache.iter().find(|(tree, _)| *tree == plan) {
            return *id;
        }
        let id = self.install(replay(self.p, 1, 0, 255, &plan));
        self.cache.push((plan, id));
        id
    }
}

/// Public forecast of one preset strategy. Simulate all eight possibilities
/// on A. The selector only needs their total cost and the disjoint supports
/// delivered to B. It receives no per-body outcomes on either piece.
#[derive(Clone, Copy)]
struct Forecast {
    now: Outcome,
    leaves: [u8; 8],
}

impl Forecast {
    fn new(possible: &Runs) -> Self {
        let mut now = Outcome::default();
        let mut leaves = [0; 8];
        for (i, t) in possible.iter().enumerate() {
            now.add(t.outcome());
            let group = t.mask.trailing_zeros() as usize;
            leaves[group] |= 1 << i;
        }
        for t in possible {
            assert_eq!(leaves[t.mask.trailing_zeros() as usize], t.mask);
        }
        Self { now, leaves }
    }

    fn price(&self, future: &Prices, scale: u32) -> [i64; 5] {
        let mut total = self.now.key().map(|x| x * i64::from(scale));
        for &mask in self.leaves.iter().filter(|&&m| m != 0) {
            for (dst, v) in total.iter_mut().zip(future[mask as usize].key()) {
                *dst += v;
            }
        }
        total
    }
}

fn choose(options: &[Forecast; 2], future: &Prices) -> (Policy, [[i64; 5]; 2]) {
    let prices = options.map(|a| a.price(future, 1));
    (
        if prices[1] > prices[0] {
            Witness
        } else {
            Carry
        },
        prices,
    )
}

fn evaluate_pair(
    trees: &[Runs],
    ids: &[usize; N],
    options: &[Forecast; 2],
    second: &Book,
    expected: [i64; 5],
    stats: &mut [Totals; N],
    observed: &mut [[u64; 256]; N],
) -> [Entry; N] {
    let (strategy, forecast) = choose(options, &second.future);
    let score = |k: Policy| {
        let tree = ids[k as usize];
        let (a, b) = evaluate(&trees[tree], second, k);
        Entry {
            tree,
            a,
            b,
            both: 0,
        }
    };
    let carry = score(Carry);
    let witness = score(Witness);
    assert_eq!(forecast, [carry.key(), witness.key()]);
    let chosen = if strategy == Witness { witness } else { carry };
    let mut results = ALL.map(|k| match k {
        Witness => witness,
        Carry => carry,
        Choose => chosen,
        _ => score(k),
    });
    let get = |k: Policy| results[k as usize];
    assert_eq!(get(Both).key(), expected);
    assert!(get(Carry).declared() >= get(Reset).declared());
    assert!(get(Both).declared() <= get(Carry).a.declarations + get(Known).b.declarations);
    for k in [Carry, Witness, Average, Blind] {
        assert!(get(Both).key() >= get(k).key());
    }
    let ceiling = get(Known).declared();
    let target = &trees[get(Both).tree];
    for k in ALL {
        let j = k as usize;
        let result = &mut results[j];
        assert!(result.declared() <= ceiling);
        let s = &mut stats[j];
        s.a.record(result.a);
        s.b.record(result.b);
        for (i, t) in trees[result.tree].iter().enumerate() {
            let b = second.get(k.prior(t.mask), i);
            let u = target[i];
            let v = second.get(u.mask, i);
            let joint = 2 * usize::from(t.declared) + usize::from(b.declared);
            let other = 2 * usize::from(u.declared) + usize::from(v.declared);
            s.changes[joint][other] += 1;
            result.both += u8::from(joint == 3);
            observed[j][usize::from(t.mask)] += 1;
            if t.codes[0] != u.codes[0] {
                s.different_first += 1;
            } else if t.codes[1] != u.codes[1] {
                s.different_second += 1;
            }
        }
    }
    results
}

pub fn scan(a: &Table, bs: &[Table], fit: &Prices, n: u32, mix: &Prices) -> Scan {
    let p = a.goal.problem();
    let tool = Tool::new(&p, 1, &p.blank(), 255, 2, Mode::Dual).unwrap();
    let next = Catalogue::new(&tool).unwrap().frontier();
    let mut library = Library {
        p: &p,
        cache: Vec::new(),
        trees: Vec::new(),
    };
    let carry = library.issue(a.plan(0, 255).clone());
    let mut ids = [carry; N];
    ids[Witness as usize] = library.install(diagnose(&p, 5));
    let known = std::array::from_fn(|i| {
        let bit = Body::ALL[i].bit();
        replay(&p, 1, 0, bit, a.plan(0, bit))[i]
    });
    ids[Known as usize] = library.install(known);
    let options = [Carry, Witness].map(|k| Forecast::new(&library.trees[ids[k as usize]]));
    let mut blind = [0; 5];
    for (policy, future, scale) in [(Average, fit, n), (Blind, mix, bs.len() as u32)] {
        let (plan, expected) = next.select(future, scale);
        let id = library.issue(plan);
        assert_eq!(
            Forecast::new(&library.trees[id]).price(future, scale),
            expected
        );
        ids[policy as usize] = id;
        if policy == Blind {
            blind = expected;
        }
    }
    let mut families = BTreeMap::<u8, [Totals; N]>::new();
    let mut pairs = Vec::with_capacity(bs.len());
    let mut observed = [[0u64; 256]; N];
    for b in bs {
        let (plan, expected) = next.select(&b.book.future, 1);
        ids[Both as usize] = library.issue(plan);
        let stats = families.entry(b.goal.family).or_default();
        pairs.push(evaluate_pair(
            &library.trees,
            &ids,
            &options,
            &b.book,
            expected,
            stats,
            &mut observed,
        ));
    }
    let mut totals = [Totals::default(); N];
    for stats in families.values() {
        for (dst, v) in totals.iter_mut().zip(stats) {
            dst.add(v);
        }
    }
    let price = |k: Policy| totals[k as usize].key();
    assert_eq!(price(Blind), blind);
    assert!(price(Both) >= blind && blind >= price(Average) && blind >= price(Carry));
    Scan {
        trees: library.trees,
        pairs,
        families,
        totals,
        observed,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::table::blank;
    use cam_coprocessor::fixtures::Goal;

    #[test]
    fn choose_can_break_a_tie_without_access_to_second_job_executions() {
        let p = Goal::by_id(1221).unwrap().problem();
        let q = Goal::by_id(1130).unwrap().problem();
        let carry = replay(&p, 1, 0, 255, &blank(&p, 255));
        let witness = diagnose(&p, 5);
        let mut future = [Outcome::default(); 256];
        for t in carry.iter().chain(&witness) {
            future[t.mask as usize] = blank(&q, t.mask).score;
        }
        let options = [&carry, &witness].map(Forecast::new);
        let (policy, prices) = choose(&options, &future);
        assert_eq!(prices, [[4, 4, -246, -22, -1216], [4, 4, -240, -28, -628]]);
        assert_eq!(policy, Witness);
        assert_eq!(choose(&[options[1], options[1]], &future).0, Carry);
    }

    #[test]
    fn choose_commits_to_one_whole_strategy_without_any_previous_tree() {
        let p = Goal::by_id(901).unwrap().problem();
        let q = Goal::by_id(912).unwrap().problem();
        let tool = Tool::new(&p, 1, &p.blank(), 255, 2, Mode::Dual).unwrap();
        let next = Catalogue::new(&tool).unwrap().frontier();
        let mut masks = next.masks();
        masks.extend([15, 240]);
        let book = Book::solve(&q, &masks);
        let (plan, expected) = next.select(&book.future, 1);
        let carry = replay(&p, 1, 0, 255, &blank(&p, 255));
        let known = std::array::from_fn(|i| {
            let bit = 1 << i;
            replay(&p, 1, 0, bit, &blank(&p, bit))[i]
        });
        let trees = [carry, diagnose(&p, 5), known, replay(&p, 1, 0, 255, &plan)];
        let ids = [0, 0, 0, 1, 0, 0, usize::MAX, 3, 2];
        let mut stats = [Totals::default(); N];
        let mut observed = [[0; 256]; N];
        let options = [&trees[0], &trees[1]].map(Forecast::new);
        let rows = evaluate_pair(
            &trees,
            &ids,
            &options,
            &book,
            expected,
            &mut stats,
            &mut observed,
        );
        assert_eq!(rows[Choose as usize].tree, 1);
        assert_eq!(rows[Choose as usize].declared(), 8);
        assert_eq!(rows[Both as usize].declared(), 9);
    }
}
