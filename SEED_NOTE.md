# The AI is the machine tool

The starting point is a desired physical result. A workpiece should have a particular shape, tolerance and surface. Sometimes we care how much time, energy or stock gets used. A process description is one possible explanation of how the tool got there.

The project studies the tool as a whole. Its body gives it ways to act. Its senses give it ways to discover what those actions did. Its memory includes what is still in the way, what must be preserved and how this particular body has behaved in the material. The intelligence has to determine which physical experiment or transformation to make next. This leaves the grouping of cutters, actuators, sensors, local feedback and compute open to design.

Milling provides the first test because removing material is irreversible. No particular machine, controller, programming language or human machining sequence is assumed. Programming a CNC, driving one, or mimicking a machinist can all reproduce an action sequence without demonstrating the capability we care about.

## A discriminating experiment

Give two tools the same goal and the same prior information. Change a hidden aspect of how their bodies interact with material. Reveal only the consequences they can sense. Look for an observation that causes each tool to make a *different, better* next choice. Remove the ability to learn from the observation and measure the difference. Compare with a tool that already knows its body and with ordinary feedback that just repeats a cut. Expose failures, unmeasurable dimensions and cases that require stopping.

This experiment tests one implication of the idea. It leaves the full architecture open. A simulator can test logic and learning under specified assumptions. The long-term question is what survives contact with material.

## The control plane is an open experiment

A joint-embedding predictive architecture (JEPA) is a candidate for directing attention and comparing possible interventions. Give it a defined decision to improve. Compare it to explicit estimation, ordinary feedback and a matched learner without the latent prediction objective. Preserve the observations, physical units, constraints and task outcome independently of the model that proposes a choice. The central representation, learning rule and physical organization remain open questions.
