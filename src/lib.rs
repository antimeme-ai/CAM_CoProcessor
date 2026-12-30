//! Closed-loop material-removal experiments on a finite lattice.
//!
//! The physical environment and the observer own separate surfaces. The
//! simulated depth units do not encode instructions for machine hardware.

mod geometry;
pub use geometry::{Action, Band, Body, Error, Problem, Score, Segment, SegmentId, Site};
mod tool;
pub use tool::{Mode, Reading, Request, Stop, Tool};
mod policy;
pub use policy::{Decision, Purpose};
mod episode;
pub use episode::{Case, Episode, Step, run};
pub mod campaign;
pub mod fixtures;
pub mod life;
pub mod retention;
pub mod search;
