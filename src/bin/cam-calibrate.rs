//! Offline sensor for two-contact calibration. Only the verifier sees ranks and costs.
use cam_coprocessor::{Action, Band, Body, Mode, Problem, Reading, Site, Tool};
use std::io::{self, BufRead, Read, Write};

// Stable session handles in evaluator order. Acquisition gets them in numeric order.
const SESSIONS: [[u32; 8]; 2] = [
    [761, 152, 607, 289, 915, 563, 348, 481],
    [290, 467, 991, 613, 128, 391, 742, 533],
];

fn calibration_problem() -> Problem {
    let mut bands = vec![Band { lo: 0, hi: 16 }; 225];
    bands[120].lo = 1;
    Problem::new(25, 9, bands).unwrap()
}

fn invalid() -> io::Error {
    io::Error::other("invalid calibration request or observation")
}

fn dwell(p: &Problem, site: usize, depth: u8) -> io::Result<Action> {
    p.segments()
        .find(|(_, s)| s.ends() == (Site(site), Site(site)))
        .map(|(id, _)| Action::Cut(id, depth))
        .ok_or_else(invalid)
}

struct Blank<'p> {
    tool: Tool<'p>,
    surface: Vec<u8>,
}

impl<'p> Blank<'p> {
    fn new(p: &'p Problem, session: u32, blank: u32) -> Self {
        let surface = p.blank();
        let job = (u64::from(session) << 32) | u64::from(blank);
        let tool = Tool::new(p, job, &surface, 255, 2, Mode::Dual).unwrap();
        Self { tool, surface }
    }

    fn step(&mut self, p: &Problem, h: Body, action: Action, slot: u32) -> io::Result<u8> {
        let proposal = self.tool.propose(action).map_err(|_| invalid())?;
        if u32::from(proposal.step) != slot {
            return Err(invalid());
        }
        let ticket = self.tool.commit(proposal).map_err(|_| invalid())?;
        let y = p
            .apply(&mut self.surface, h, action)
            .map_err(|_| invalid())?;
        self.tool
            .observe(Some(Reading::exact(ticket, y)))
            .map_err(|_| invalid())?;
        if self.tool.estimate(h) != Some(self.surface.as_slice()) {
            return Err(invalid());
        }
        Ok(y)
    }
}

#[derive(Default)]
struct Session<'p> {
    current: Option<Blank<'p>>,
    blanks: u32,
    paid: u32,
    optional: u64,
}

impl<'p> Session<'p> {
    fn finish_blank(&mut self, p: &Problem) -> io::Result<()> {
        if let Some(b) = self.current.take() {
            let score = p.score(&b.surface).map_err(|_| invalid())?;
            if score.remaining != 1 || score.lost != 0 || (self.blanks == 1 && self.paid != 2) {
                return Err(invalid());
            }
            self.optional += u64::from(score.optional);
        }
        Ok(())
    }

    fn measure(
        &mut self,
        p: &'p Problem,
        h: Body,
        short: bool,
        fields: [u32; 6],
    ) -> io::Result<u8> {
        let [session, blank, slot, kind, site, depth] = fields;
        if slot == 1 {
            if self.blanks.checked_add(1) != Some(blank) {
                return Err(invalid());
            }
            self.finish_blank(p)?;
            self.current = Some(Blank::new(p, session, blank));
            self.blanks = blank;
        }
        if blank != self.blanks {
            return Err(invalid());
        }
        let action = match (blank, slot, kind, site, depth) {
            (1, 1, 1, 104, 5) => dwell(p, 104, 5)?,
            (1, 2, 2, 106, 0) => Action::Probe(Site(106)),
            (2.., 1 | 2, 1, _, 1..=16) if site == (if short && slot == 2 { 112 } else { 104 }) => {
                dwell(p, site as usize, depth as u8)?
            }
            _ => return Err(invalid()),
        };
        let y = self
            .current
            .as_mut()
            .ok_or_else(invalid)?
            .step(p, h, action, slot)?;
        self.paid = self.paid.checked_add(1).ok_or_else(invalid)?;
        Ok(y)
    }
}

fn send(out: &mut impl Write, words: &[u32]) -> io::Result<()> {
    for word in words {
        out.write_all(&word.to_le_bytes())?;
    }
    out.flush()
}

fn receive<const N: usize>(input: &mut impl Read) -> io::Result<[u32; N]> {
    let mut row = [0; N];
    for word in &mut row {
        let mut bytes = [0; 4];
        input.read_exact(&mut bytes)?;
        *word = u32::from_le_bytes(bytes);
    }
    Ok(row)
}

fn main() -> io::Result<()> {
    let mut args = std::env::args().skip(1);
    let verify = match args.next().as_deref() {
        Some("collect") => false,
        Some("verify") => true,
        _ => return Err(invalid()),
    };
    let short = match args.next().as_deref() {
        Some("0") => false,
        Some("1") => true,
        _ => return Err(invalid()),
    };
    if args.next().is_some() {
        return Err(invalid());
    }
    let ids = SESSIONS[short as usize];
    let mut input = io::stdin().lock();
    let mut out = io::BufWriter::new(io::stdout().lock());
    if !verify {
        let mut handles = ids;
        handles.sort_unstable();
        send(&mut out, &handles)?;
    }
    let p = calibration_problem();
    let mut sessions: [Session; 8] = Default::default();
    while !input.fill_buf()?.is_empty() {
        let fields = receive::<6>(&mut input)?;
        let [id, b, slot, kind, site, d] = fields;
        let i = ids.iter().position(|&s| s == id).ok_or_else(invalid)?;
        let y = sessions[i].measure(&p, Body::ALL[i], short, fields)?;
        if verify {
            if receive::<2>(&mut input)? != [u32::from(y), i as u32 + 1] {
                return Err(invalid());
            }
        } else {
            send(&mut out, &[id, b, slot, kind, site, d, u32::from(y)])?;
        }
    }
    for s in &mut sessions {
        if s.blanks < 2 {
            return Err(invalid());
        }
        s.finish_blank(&p)?;
    }
    if verify {
        for (i, s) in sessions.iter().enumerate() {
            let optional = u32::try_from(s.optional).map_err(|_| invalid())?;
            send(&mut out, &[i as u32 + 1, s.blanks, s.paid, optional])?;
        }
    }
    out.flush()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ticket_cannot_cross_blanks() {
        let p = calibration_problem();
        let action = dwell(&p, 104, 5).unwrap();
        let mut first = Blank::new(&p, 172, 1);
        let mut second = Blank::new(&p, 172, 2);
        let request = first
            .tool
            .commit(first.tool.propose(action).unwrap())
            .unwrap();
        assert!(second.tool.commit(request).is_err());
        second
            .tool
            .commit(second.tool.propose(action).unwrap())
            .unwrap();
        assert_eq!(
            second.tool.observe(Some(Reading::exact(request, 5))),
            Err(cam_coprocessor::Stop::Stale)
        );
    }

    #[test]
    fn longer_history_and_replacement_are_outside_the_experiment() {
        let p = calibration_problem();
        let action = dwell(&p, 104, 16).unwrap();
        let mut z = p.blank();
        let h3 = Body::ALL[2];
        let h4 = Body::ALL[3];
        assert_eq!(p.apply(&mut z, h3, action), Ok(10));
        let mut other = p.blank();
        assert_eq!(p.apply(&mut other, h4, action), Ok(10));
        assert_eq!(z, other);
        assert_eq!(p.apply(&mut z, h3, action), Ok(14));
        assert_eq!(p.apply(&mut other, h4, action), Ok(13));
        assert_eq!(p.apply(&mut z, h3, action), Ok(15));
    }
}
