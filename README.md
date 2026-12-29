# CAM_CoProcessor

Can a small mill explain **how it would make a part, which constraints bind, and when it lacks the evidence to choose a cut**?

This project studies a CAM co-processor that works beside a machine controller. A designer supplies a target, stock, tools, fixtures and machine capabilities. The co-processor should compare plans against the material still in the way, predict what can be measured, and show why it rejected alternatives.

Milling is the first application. The work starts offline. No controller connection or authorization to move a machine is part of this repository.

## First questions

- Can we reproduce material removal and detect an infeasible operation with a geometric oracle, even when a planner is confidently wrong?
- Where do learned models improve over search, physical models or a lookup on held-out parts and machines?
- What minimum measurements must a new machine supply before a prediction can transfer?

The [engineering journal](journal/0000_charter.md) records the first investigation. Research reports and source manifests are public. Third-party files stay outside Git.
