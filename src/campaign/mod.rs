//! Four persistent pieces, a paid observer and a separate survey.
//!
//! The contact response differs from the gain and radius law of the first
//! experiment. Only the segment catalogue, band geometry and survey are shared.

mod contact;
mod observer;

pub use contact::{Contact, Mark, Port, Price, Surface};
pub use observer::{Engine, Observer, Stock, Survey};

mod execution;
mod strategy;
pub use execution::{Audit, Intent, Receipt, Step, Ticket, Work};
pub use strategy::{POLICY_LEN, Policy, Rule, Schedule, state};
