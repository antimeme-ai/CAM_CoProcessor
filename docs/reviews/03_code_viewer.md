# Code review 03 · Which stock did the viewer show?

Reviewed [the renderer](../../src/replay.rs), [HTML template](../../src/replay.html) and [standalone trial viewer](../results/body/replay.html) against [design §2](../DESIGN_SPEC.md#2-hidden-body-experiment). The initial standalone file had SHA-256 prefix `366a6704b079`. I found a site-selection problem and several misleading descriptions. The stored histories agreed with the simulation. The regenerated viewer at prefix `8382eca4dd5c` resolves the findings.

## A selected damaged site disappears on switching views

In scene 04 at the first interaction, focus the right map and press Up twice. The selected site (4,2) must stay intact. Both panels estimate depth zero there. Switching to actual stock reset the selected site to (4,4), where both readings agree at one. Selecting with the mouse also lost the site when the pointer left the map. This hides the case the viewer is meant to explain.

The corrected viewer retains a selected site independently of temporary hover. I repeated both the keyboard and mouse cases in Chromium. After moving the pointer across other cells and off the map, switching views and advancing to the survey, the selected site stayed at (4,2). Actual depth was zero in A and one in B. Escape restored the sensor position and loading a different experiment cleared the selection. The viewer identifies unfinished and lost stock as survey results when displaying the last tool estimate.

## Distinguish unfinished work from irreversible damage

- Scene 02 originally said the late probe cost A the part. At budget three A has six units unfinished, with zero excess. Running `cam trace 6 1 4 4` adds a fourth interaction that finishes the part. The updated text states the budget failure. The first two scenes now identify dual control and strict rate and explain their different choices on the rate tie.
- Scene 05 claimed every left stroke would exceed a limit. After the second cut, another left dwell at (3,4) with request 12 and minimum 11 gives 11 again. Its zero progress is legal. The revised wording limits the claim to further progress.
- The script-free note originally directed readers to `cam trace` for every scene. In scene 04 the prior is carried from Witness. A fresh `cam trace 8 5 5 3` stalls without a cut. The updated note points to `cam demo` and `cam memory` for transfer.

## Independent checks

The release binary's `cam replay` matched the standalone file byte for byte. Across ten trials I decoded the base-17 depth digits and reconstructed each footprint as the union of integer discs at every center. Starting from the exported goals and priors, I checked every proposed stroke against the upper bounds before pruning by its reading. On 26 interactions I stepped 76 possible body and stock pairs. The realized depth, surviving envelope and body mask agreed at all 3,474 site and interaction combinations. I recomputed terminal work, excess and acceptance. The eight ordinary histories matched `cam trace` action by action. The carried histories agree with the separate transfer experiment.

In Chromium I visited each stage of every scene in both evidence views. All 100 maps and 13,284 rendered cells agreed with the selected histories for required outlines, uncertainty, stock and overcut. The endpoint readouts and default inspection details also agreed. The stale estimate concealed the radius change while acting. The actual survey recorded eight damaged sites.
