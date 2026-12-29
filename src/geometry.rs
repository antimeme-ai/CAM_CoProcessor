//! The environment's forward law and the known-body reachability test.

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, PartialOrd, Ord)]
pub struct Site(pub usize);

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct SegmentId(pub usize);

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Action {
    Cut(SegmentId, u8),
    Probe(Site),
}

/// The required and maximum depths at a site. (0,0) preserves all stock.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Band {
    pub lo: u8,
    pub hi: u8,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    InvalidBody,
    InvalidTask,
    InvalidStock,
    InvalidAction,
    InvalidPrior,
    OutOfSequence,
    NotAdmitted,
}

/// Index into the finite body family. Gain is the numerator over three.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Body(u8);

impl Body {
    pub const ALL: [Self; 8] = [
        Self(0),
        Self(1),
        Self(2),
        Self(3),
        Self(4),
        Self(5),
        Self(6),
        Self(7),
    ];

    pub fn new(radius: u8, gain: u8, loss: u8) -> Result<Self, Error> {
        if !(1..=2).contains(&radius) || !(2..=3).contains(&gain) || loss > 1 {
            return Err(Error::InvalidBody);
        }
        Ok(Self(4 * (radius - 1) + 2 * (3 - gain) + loss))
    }

    pub fn radius(self) -> u8 {
        self.0 / 4 + 1
    }
    pub fn gain(self) -> u8 {
        3 - (self.0 / 2) % 2
    }
    pub fn loss(self) -> u8 {
        self.0 % 2
    }
    pub fn bit(self) -> u8 {
        1 << self.0
    }

    pub(crate) fn result(self, min: u8, request: u8) -> u8 {
        min + self.gain() * request.saturating_sub(min + self.loss()) / 3
    }

    /// Smallest nominal depth that brings this footprint up to target.
    pub(crate) fn request(self, min: u8, target: u8) -> u8 {
        debug_assert!(target > min);
        min + self.loss() + (3 * (target - min)).div_ceil(self.gain())
    }
}

#[derive(Clone, Debug)]
pub struct Segment {
    start: Site,
    end: Site,
    discs: [Vec<Site>; 2],
}

impl Segment {
    fn new(width: usize, x: usize, y: usize, u: usize, v: usize) -> Self {
        // Centers are in increasing order and keep a margin of two cells.
        let mut discs = [Vec::new(), Vec::new()];
        for j in y - 2..=v + 2 {
            for i in x - 2..=u + 2 {
                let dx = i.abs_diff(i.clamp(x, u));
                let dy = j.abs_diff(j.clamp(y, v));
                let squared = dx * dx + dy * dy;
                for (radius, sites) in [1, 2].into_iter().zip(&mut discs) {
                    if squared <= radius * radius {
                        sites.push(Site(j * width + i));
                    }
                }
            }
        }
        Self {
            start: Site(y * width + x),
            end: Site(v * width + u),
            discs,
        }
    }

    pub fn ends(&self) -> (Site, Site) {
        (self.start, self.end)
    }
    pub fn support(&self, h: Body) -> &[Site] {
        &self.discs[h.radius() as usize - 1]
    }
    pub fn is_dwell(&self) -> bool {
        self.start == self.end
    }
}

#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub struct Score {
    pub remaining: u32,
    pub lost: u32,
    pub optional: u32,
    pub worst: u8,
    pub at: Option<Site>,
}

#[derive(Debug)]
pub struct Problem {
    width: usize,
    height: usize,
    bands: Vec<Band>,
    segments: Vec<Segment>,
}

impl Problem {
    /// Depth and area arithmetic is bounded by the finite experiment domain.
    pub fn new(width: usize, height: usize, bands: Vec<Band>) -> Result<Self, Error> {
        if !(5..=255).contains(&width)
            || !(5..=255).contains(&height)
            || bands.len() != width * height
            || bands.iter().any(|b| b.lo > b.hi || b.hi > 16)
        {
            return Err(Error::InvalidTask);
        }
        let mut segments = Vec::new();
        for y in 2..height - 2 {
            for x in 2..width - 2 {
                // Enumeration order is (start, end), both in row-major order.
                for u in x..=(x + 4).min(width - 3) {
                    segments.push(Segment::new(width, x, y, u, y));
                }
                for v in y + 1..=(y + 4).min(height - 3) {
                    segments.push(Segment::new(width, x, y, x, v));
                }
            }
        }
        Ok(Self {
            width,
            height,
            bands,
            segments,
        })
    }

    pub fn dimensions(&self) -> (usize, usize) {
        (self.width, self.height)
    }
    pub fn bands(&self) -> &[Band] {
        &self.bands
    }
    /// Largest ceiling of a complete dwell covering each site. A fresh
    /// conforming cut cannot exceed this value. Different sites may need
    /// different bodies or more interactions than the tool has.
    ///
    /// For an equivalent predictor input, keep every lower requirement and
    /// take the larger of that requirement and this value as upper bound.
    /// Always keep the original bands for editing and physical inspection.
    pub fn effective_depths(&self) -> Vec<u8> {
        let mut depths = self.blank();
        for segment in self.segments.iter().filter(|s| s.is_dwell()) {
            for disc in &segment.discs {
                let cap = disc
                    .iter()
                    .map(|&Site(i)| self.bands[i].hi)
                    .min()
                    .expect("a dwell covers its center");
                for &Site(i) in disc {
                    depths[i] = depths[i].max(cap);
                }
            }
        }
        depths
    }

    pub fn blank(&self) -> Vec<u8> {
        vec![0; self.bands.len()]
    }
    pub fn segments(&self) -> impl ExactSizeIterator<Item = (SegmentId, &Segment)> {
        self.segments
            .iter()
            .enumerate()
            .map(|(i, s)| (SegmentId(i), s))
    }
    pub fn segment(&self, id: SegmentId) -> Option<&Segment> {
        self.segments.get(id.0)
    }

    pub fn sample(&self, action: Action) -> Result<Site, Error> {
        match action {
            Action::Probe(site) if site.0 < self.bands.len() => Ok(site),
            Action::Cut(id, 1..=16) => self.segment(id).map(|s| s.end).ok_or(Error::InvalidAction),
            _ => Err(Error::InvalidAction),
        }
    }

    fn validate(&self, z: &[u8]) -> Result<(), Error> {
        if z.len() != self.bands.len() || z.iter().any(|&v| v > 16) {
            return Err(Error::InvalidStock);
        }
        Ok(())
    }

    /// Execute exactly one physical action. Bounds belong to admission and
    /// scoring. Clamping the realized stock to them would hide an overcut.
    pub fn apply(&self, z: &mut [u8], h: Body, action: Action) -> Result<u8, Error> {
        self.validate(z)?;
        let site = self.sample(action)?;
        if let Action::Cut(id, d) = action {
            let footprint = self.segments[id.0].support(h);
            let min = minimum(footprint, z);
            let floor = h.result(min, d);
            for &Site(i) in footprint {
                z[i] = z[i].max(floor);
            }
        }
        Ok(z[site.0])
    }

    pub fn score(&self, z: &[u8]) -> Result<Score, Error> {
        self.validate(z)?;
        let mut score = Score::default();
        for (i, (&v, &b)) in z.iter().zip(&self.bands).enumerate() {
            score.remaining += u32::from(b.lo.saturating_sub(v));
            let loss = v.saturating_sub(b.hi);
            score.lost += u32::from(loss);
            score.optional += u32::from(v.min(b.hi).saturating_sub(b.lo));
            if loss > score.worst {
                score.worst = loss;
                score.at = Some(Site(i));
            }
        }
        Ok(score)
    }

    /// First legal dwell capable of eventually reaching this site's lower bound.
    pub(crate) fn witness(&self, site: Site, h: Body) -> Option<SegmentId> {
        let target = self.bands[site.0].lo;
        if target > 16 - h.loss() - u8::from(h.gain() == 2) {
            return None;
        }
        self.segments().find_map(|(id, seg)| {
            let support = seg.support(h);
            (seg.is_dwell()
                && support.contains(&site)
                && support.iter().all(|s| self.bands[s.0].hi >= target))
            .then_some(id)
        })
    }

    /// Exact for one known, stationary body and an unlimited decision budget.
    pub fn reachable(&self, z: &[u8], h: Body) -> Result<bool, Error> {
        self.validate(z)?;
        Ok(z.iter()
            .zip(&self.bands)
            .enumerate()
            .all(|(i, (&v, b))| v <= b.hi && (v >= b.lo || self.witness(Site(i), h).is_some())))
    }
}

pub(crate) fn minimum(sites: &[Site], z: &[u8]) -> u8 {
    sites
        .iter()
        .map(|s| z[s.0])
        .min()
        .expect("a stroke covers its start")
}
