use super::contact::{Contact, Port, Surface};
use crate::Error;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Survey {
    pub removed: u16,
    pub remaining: u16,
    pub lost: u16,
}
impl Survey {
    fn of(tool: &Contact, z: &Surface) -> Self {
        let s = tool.problem().score(z).expect("profile surface");
        Self {
            removed: z.iter().map(|&v| u16::from(v)).sum(),
            remaining: s.remaining as u16,
            lost: s.lost as u16,
        }
    }
    pub fn passes(self) -> bool {
        self.remaining == 0 && self.lost == 0
    }
}

struct Face {
    z: Surface,
    survey: Survey,
}
impl Face {
    fn new(tool: &Contact, z: Surface) -> Self {
        Self {
            survey: Survey::of(tool, &z),
            z,
        }
    }
}

/// For reduced execution only three actual surfaces can occur on one profile.
/// Neither the grid nor its reference to this table crosses the sensor channel.
struct Material {
    faces: [Face; 3],
}
impl Material {
    fn new(tool: &Contact, profile: u8) -> Self {
        let mut z = [0; 225];
        let blank = Face::new(tool, z);
        tool.apply(&mut z, profile, tool.command(Port::C))
            .expect("legal opening");
        let marked = Face::new(tool, z);
        tool.apply(&mut z, profile, tool.command(Port::T))
            .expect("legal treatment");
        let finished = Face::new(tool, z);
        Self {
            faces: [blank, marked, finished],
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Stage {
    Fresh,
    Marked,
    High,
    LowNorth,
    Closed,
    Failed,
}

impl Stage {
    fn ports(self) -> &'static [Port] {
        match self {
            Self::Fresh => &[Port::C],
            Self::Marked => &[Port::West],
            Self::High => &[Port::North, Port::T],
            Self::LowNorth => &[Port::T],
            Self::Closed | Self::Failed => &[],
        }
    }

    fn after(port: Port, depth: u8) -> Self {
        match port {
            Port::C => Self::Marked,
            Port::West if depth == 1 => Self::Failed,
            Port::West => Self::High,
            Port::North if depth == 1 => Self::LowNorth,
            Port::North | Port::T => Self::Closed,
        }
    }
}

pub struct Stock<'a> {
    material: &'a Material,
    index: usize,
    stage: Stage,
}

impl Stock<'_> {
    pub fn surface(&self) -> &Surface {
        &self.material.faces[self.index].z
    }
    pub fn survey(&self) -> Survey {
        self.material.faces[self.index].survey
    }

    /// The public acquisition schedule limits which point can be bought.
    /// No test for whether the hidden surface already passes is made here.
    pub fn apply(&mut self, port: Port) -> Result<u8, Error> {
        if !self.stage.ports().contains(&port) {
            return Err(Error::OutOfSequence);
        }
        if port.stroke() {
            self.index += 1;
        }
        let depth = self.surface()[port.site().0];
        self.stage = Stage::after(port, depth);
        Ok(depth)
    }
}

struct Node {
    possible: Vec<(u8, Surface)>,
    mask: u32,
    certified: bool,
    next: [[Option<usize>; 4]; 4],
}

impl Node {
    /// Partition hypotheses by the response alone. A permission requires
    /// checking all present surfaces, including ones whose probability is tiny.
    fn build(
        nodes: &mut Vec<Node>,
        tool: &Contact,
        stage: Stage,
        possible: Vec<(u8, Surface)>,
    ) -> usize {
        assert!(!possible.is_empty());
        let certified = possible.iter().all(|(_, z)| Survey::of(tool, z).passes());
        assert_eq!(certified, stage == Stage::Closed);
        let mask = possible.iter().fold(0, |bits, (p, _)| bits | (1 << p));
        let mut next = [[None; 4]; 4];
        for &port in stage.ports() {
            let mut buckets: [Vec<_>; 4] = std::array::from_fn(|_| Vec::new());
            for &(profile, mut z) in &possible {
                let mark = tool
                    .apply(&mut z, profile, tool.command(port))
                    .expect("menu must fit all survivors");
                assert_eq!(mark.stroke, port.stroke());
                buckets[mark.depth as usize].push((profile, z));
            }
            for (depth, children) in buckets.into_iter().enumerate() {
                if children.is_empty() {
                    continue;
                }
                let child = Self::build(nodes, tool, Stage::after(port, depth as u8), children);
                next[port as usize][depth] = Some(child);
            }
        }
        let id = nodes.len();
        nodes.push(Node {
            possible,
            mask,
            certified,
            next,
        });
        id
    }
}

/// A history has one node regardless of which piece or campaign produced it.
#[derive(Clone, Copy)]
pub struct Observer<'a> {
    nodes: &'a [Node],
    index: usize,
}

impl<'a> Observer<'a> {
    pub fn certified(&self) -> bool {
        self.nodes[self.index].certified
    }
    pub fn survivors(&self) -> u32 {
        self.nodes[self.index].mask
    }
    pub fn surface(&self, profile: u8) -> Option<&'a Surface> {
        self.nodes[self.index]
            .possible
            .iter()
            .find(|(p, _)| *p == profile)
            .map(|(_, z)| z)
    }
    pub fn allowed(&self, port: Port) -> bool {
        self.nodes[self.index].next[port as usize]
            .iter()
            .any(Option::is_some)
    }
    pub fn receive(self, port: Port, depth: u8) -> Result<Self, Error> {
        let index = self.nodes[self.index].next[port as usize]
            .get(depth as usize)
            .copied()
            .flatten()
            .ok_or(Error::OutOfSequence)?;
        Ok(Self { index, ..self })
    }
}

pub struct Engine {
    material: [Material; 25],
    nodes: Vec<Node>,
    root: usize,
}

impl Default for Engine {
    fn default() -> Self {
        Self::new()
    }
}
impl Engine {
    pub fn new() -> Self {
        let tool = Contact::new();
        let material = std::array::from_fn(|p| Material::new(&tool, p as u8));
        let mut nodes = Vec::new();
        let root = Node::build(
            &mut nodes,
            &tool,
            Stage::Fresh,
            (0..25).map(|p| (p, [0; 225])).collect(),
        );
        Self {
            material,
            nodes,
            root,
        }
    }
    pub fn blank(&self, profile: u8) -> Result<Stock<'_>, Error> {
        let material = self
            .material
            .get(profile as usize)
            .ok_or(Error::InvalidBody)?;
        Ok(Stock {
            material,
            index: 0,
            stage: Stage::Fresh,
        })
    }
    pub fn observer(&self) -> Observer<'_> {
        Observer {
            nodes: &self.nodes,
            index: self.root,
        }
    }
}
