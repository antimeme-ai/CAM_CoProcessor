//! Render simulator records directly into a portable HTML presentation.
//! There is no second implementation of the transition or the policy here.

use std::io::{self, Write};

use cam_coprocessor::{Action, Band, Body, Case, Mode, Problem, run};

/// A grid uses one base-17 digit per cell, from zero to the depth cap.
fn grid(depths: impl Iterator<Item = u8>) -> String {
    depths
        .map(|z| char::from_digit(z.into(), 17).unwrap())
        .collect()
}

fn bounds(bands: &[Band]) -> (String, String) {
    (
        grid(bands.iter().map(|b| b.lo)),
        grid(bands.iter().map(|b| b.hi)),
    )
}

#[derive(Clone, Copy)]
struct Trial {
    body: usize,
    mode: Mode,
    prior: u8,
}

fn trial(out: &mut impl Write, p: &Problem, job: u64, budget: u16, t: Trial) -> io::Result<()> {
    let h = Body::ALL[t.body - 1];
    let e = run(p, job, h, t.prior, budget, t.mode).expect("fixed replay");
    writeln!(
        out,
        concat!(
            r#"<article data-body="{}" data-radius="{}" data-mode="{:?}" data-prior="{}" "#,
            r#"data-stop="{}" data-accepted="{}" data-remaining="{}" data-lost="{}">"#
        ),
        t.body,
        h.radius(),
        t.mode,
        t.prior,
        super::outcome(&e),
        e.accepted(),
        e.survey.remaining,
        e.survey.lost
    )?;
    for s in e.steps {
        let r = s.request;
        let (start, depth) = match r.action {
            Action::Probe(site) => (site, 0),
            Action::Cut(id, d) => (p.segment(id).unwrap().ends().0, d),
        };
        let (lo, hi) = bounds(s.envelope.as_ref().expect("consistent sensor"));
        writeln!(
            out,
            concat!(
                r#"<p data-step="{}" data-site="{}" data-seen="{}" data-mask="{}" "#,
                r#"data-start="{}" data-depth="{}" data-purpose="{:?}" "#,
                r#"data-lo="{}" data-hi="{}" data-actual="{}"></p>"#
            ),
            r.step,
            r.site.0,
            s.value,
            s.mask,
            start.0,
            depth,
            s.purpose,
            lo,
            hi,
            grid(s.actual.into_iter())
        )?;
    }
    writeln!(out, "</article>")
}

pub fn render(out: &mut impl Write) -> io::Result<()> {
    let (begin, end) = include_str!("replay.html")
        .split_once("<!-- TRIALS -->")
        .unwrap();
    write!(out, "{begin}")?;
    let learned = run(
        &Case::Witness.problem(),
        1,
        Body::ALL[0],
        255,
        3,
        Mode::Dual,
    )
    .unwrap()
    .mask;
    let both = |mode, prior| [1, 5].map(|body| Trial { body, mode, prior });
    let cases = [
        (Case::Twin, 3, both(Mode::Dual, 255)),
        (Case::Twin, 3, both(Mode::Rate, 255)),
        (Case::Witness, 3, both(Mode::Dual, 255)),
        (Case::Tight, 3, both(Mode::Dual, learned)),
        (
            Case::Trap,
            8,
            [Mode::Known, Mode::Prepared].map(|mode| Trial {
                body: 3,
                mode,
                prior: Body::ALL[2].bit(),
            }),
        ),
    ];
    let mut job = 1;
    for (case, budget, pair) in cases {
        let p = case.problem();
        let (w, h) = p.dimensions();
        let (lo, hi) = bounds(p.bands());
        writeln!(
            out,
            r#"<section data-w="{w}" data-h="{h}" data-budget="{budget}" data-lo="{lo}" data-hi="{hi}">"#
        )?;
        for t in pair {
            job += 1;
            trial(out, &p, job, budget, t)?;
        }
        writeln!(out, "</section>")?;
    }
    write!(out, "{end}")
}
