use super::{Engine, Observer, Policy, Port, Price, Rule, Schedule, Survey, state};
use crate::Error;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Ticket {
    pub serial: u8,
    pub piece: u8,
    pub port: Port,
}

#[derive(Debug, Clone, Copy)]
pub struct Receipt {
    pub ticket: Ticket,
    pub depth: u8,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Intent {
    Open,
    Collect,
    Choice { row: usize, code: u8 },
    Committed(bool),
    Required,
    Settle,
}

/// Visible after one purchase. Contains no information from the survey.
#[derive(Debug, Clone, Copy)]
pub struct Step {
    pub ticket: Ticket,
    pub depth: u8,
    pub intent: Intent,
    pub survivors: u32,
    pub certified: bool,
}

#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub struct Work {
    pub west: [u8; 4],
    pub north: [u8; 4],
    pub strokes: u8,
    pub points: u8,
    pub declarations: u8,
    order: u8,
}

impl Work {
    /// Public training row, in original piece order. Zero means no purchase.
    pub fn log(self) -> [u8; 8] {
        std::array::from_fn(|j| {
            if j % 2 == 0 {
                self.west[j / 2]
            } else {
                self.north[j / 2]
            }
        })
    }

    pub fn net(self, price: Price) -> i16 {
        112 * i16::from(self.declarations)
            - 24 * i16::from(self.strokes)
            - i16::from(price as u8) * i16::from(self.points)
    }

    pub fn inspections(&self) -> impl Iterator<Item = usize> + '_ {
        (0..self.points.saturating_sub(4)).map(|j| usize::from((self.order >> (2 * j)) & 3))
    }
}

#[derive(Debug, Clone, Copy)]
pub struct Audit {
    pub work: Work,
    pub survey: [Survey; 4],
}

impl Audit {
    /// Private batch result. A north purchase takes two bits for its piece
    /// number, first purchase in bits 0..1. There are points−4 purchases.
    pub fn row(&self) -> [u8; 6] {
        let w = self.work;
        let passed = self.survey.iter().filter(|s| s.passes()).count() as u8;
        let removed = self.survey.iter().map(|s| s.removed).sum::<u16>();
        [
            w.strokes,
            w.points,
            w.declarations,
            passed,
            removed.try_into().expect("four finite surfaces"),
            w.order,
        ]
    }
}

struct Controller<'a, R, F> {
    observed: [Observer<'a>; 4],
    work: Work,
    pending: u8,
    read: R,
    emit: F,
}

impl<R, F> Controller<'_, R, F>
where
    R: FnMut(Ticket) -> Result<Receipt, Error>,
    F: FnMut(Step),
{
    fn buy(&mut self, i: usize, port: Port, intent: Intent) -> Result<u8, Error> {
        let before = self.observed[i];
        if !before.allowed(port) {
            return Err(Error::NotAdmitted);
        }
        let ticket = Ticket {
            serial: self.work.strokes + self.work.points,
            piece: i as u8,
            port,
        };
        let reply = (self.read)(ticket)?;
        if reply.ticket != ticket {
            return Err(Error::OutOfSequence);
        }
        let depth = reply.depth;
        let after = before.receive(port, depth)?;
        self.observed[i] = after;
        match port {
            Port::C | Port::T => self.work.strokes += 1,
            Port::West => {
                self.work.west[i] = depth;
                if depth >= 2 {
                    self.pending |= 1 << i;
                }
                self.work.points += 1;
            }
            Port::North => {
                self.work.north[i] = depth;
                self.work.order |= (i as u8) << (2 * (self.work.points - 4));
                self.work.points += 1;
            }
        }
        let certified = after.certified();
        if certified {
            self.work.declarations += 1;
            self.pending &= !(1 << i);
        }
        (self.emit)(Step {
            ticket,
            depth,
            intent,
            certified,
            survivors: after.survivors(),
        });
        Ok(depth)
    }

    fn inspect(&mut self, i: usize, intent: Intent) -> Result<u8, Error> {
        let paid = self.buy(i, Port::North, intent)?;
        if paid == 1 {
            self.buy(i, Port::T, Intent::Required)?;
        }
        Ok(paid)
    }

    fn settle(&mut self, mut intent: Intent) -> Result<(), Error> {
        for i in 0..4 {
            if self.pending & (1 << i) != 0 {
                self.buy(i, Port::T, intent)?;
                intent = Intent::Settle;
            }
        }
        Ok(())
    }

    fn mask(&self, w: u8) -> u8 {
        self.work.west.iter().enumerate().fold(
            0,
            |mask, (i, &a)| if w == a { mask | (1 << i) } else { mask },
        ) & self.pending
    }

    fn collect(&mut self, schedule: Schedule, price: Price) -> Result<(), Error> {
        let mut groups = [self.mask(2), self.mask(3)];
        if groups[1].count_ones() > groups[0].count_ones() {
            groups.swap(0, 1);
        }
        let mut singleton = false;
        for mut group in groups {
            let count = group.count_ones() as usize;
            let mut replies = [0; 4];
            for j in 0..count {
                if !singleton && !schedule.buy(count, &replies[..j], price) {
                    break;
                }
                let i = group.trailing_zeros() as usize;
                group &= group - 1;
                replies[j] = self.inspect(i, Intent::Collect)?;
            }
            // An unanswered slot stays zero, never matching a trigger.
            singleton = count == 3 && schedule.singleton(&replies[..3]);
        }
        self.settle(Intent::Settle)
    }

    fn deploy(&mut self, policy: &Policy) -> Result<(), Error> {
        let mut h = [0; 4];
        while self.pending != 0 {
            let groups = [self.mask(2), self.mask(3)];
            let a = groups.map(|x| x.count_ones() as u8);
            let d = usize::from(self.work.points - 4);
            let row = state(&h[..d], a)?;
            let code = policy.entry(row);
            let intent = Intent::Choice { row, code };
            if code == 0 {
                return self.settle(intent);
            }
            let kind = (code & 3) - 2;
            let i = groups[usize::from(kind)].trailing_zeros() as usize;
            // Keep the entire plan on the stack, including during any T.
            let reply = self.inspect(i, intent)?;
            h[d] = 3 * kind + reply - 1;
            if a[0] + a[1] == 2 {
                let buy = code & (2 << reply) != 0;
                let last = Intent::Committed(buy);
                if buy {
                    let i = self.pending.trailing_zeros() as usize;
                    self.inspect(i, last)?;
                } else {
                    self.settle(last)?;
                }
                break;
            }
        }
        Ok(())
    }
}

impl Engine {
    /// Run with only the paid sensor. The controller does not have a
    /// supplier for the true stock, unrequested replies or population.
    ///
    /// The caller supplies one fresh synchronous sensor for this campaign.
    /// Ticket numbers start at zero on each call. Address checks reject a
    /// mismatch within the call. They cannot detect a substituted plausible
    /// value or a reused reply with the same address from another campaign.
    /// [Self::run] binds its own supplier to four fresh pieces.
    pub fn operate(
        &self,
        rule: Rule<'_>,
        read: impl FnMut(Ticket) -> Result<Receipt, Error>,
        emit: impl FnMut(Step),
    ) -> Result<Work, Error> {
        let mut tool = Controller {
            observed: [self.observer(); 4],
            work: Work::default(),
            pending: 0,
            read,
            emit,
        };
        for i in 0..4 {
            tool.buy(i, Port::C, Intent::Open)?;
            tool.buy(i, Port::West, Intent::Open)?;
        }
        match rule {
            Rule::Collect(s, p) => tool.collect(s, p)?,
            Rule::Learned(policy) => tool.deploy(policy)?,
        }
        let w = tool.work;
        let highs = w.west.iter().filter(|&&a| a > 1).count() as u8;
        let saved = w.north.iter().filter(|&&n| n > 1).count() as u8;
        let paid = w.north.iter().filter(|&&n| n > 0).count() as u8;
        if tool.pending != 0
            || w.declarations != highs
            || w.strokes != 4 + highs - saved
            || w.points != 4 + paid
        {
            return Err(Error::OutOfSequence);
        }
        Ok(w)
    }

    pub fn run(
        &self,
        rule: Rule<'_>,
        profiles: [u8; 4],
        emit: impl FnMut(Step),
    ) -> Result<Audit, Error> {
        let [a, b, c, d] = profiles.map(|p| self.blank(p));
        let mut stock = [a?, b?, c?, d?];
        let work = self.operate(
            rule,
            |ticket| {
                let depth = stock[usize::from(ticket.piece)].apply(ticket.port)?;
                Ok(Receipt { ticket, depth })
            },
            emit,
        )?;
        let survey = stock.map(|s| s.survey());
        for (i, s) in survey.iter().enumerate() {
            if s.lost != 0 || s.passes() != (work.west[i] >= 2) {
                return Err(Error::InvalidStock);
            }
        }
        Ok(Audit { work, survey })
    }
}
