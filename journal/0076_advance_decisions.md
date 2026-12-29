# 0076 · Does a change of message matter?

The first seven tests lacked the decision module. After the first pass, the [independent review](../docs/reviews/27_decisions.md) identified two problems with malformatted inputs. Scoring a swap could silently broadcast a different A or accept negative indexing. Two reserved minima could overflow to zero. Seven adversarial subcases reproduced failures. Require the exact A identity and active choices on every row and exclude reserved columns before adding. All eleven tests now pass.

Preserve two additional numerical counterexamples. On A 1081, partition 4768904 succeeds on bodies 2 and 6. The corresponding B 902 successes are on bodies 1 and 5. Zero trials succeed twice. On A 970 and B 2193 or 2194, two different openings improve on an exchange but one of the openings would already be optimal on both. In contrast, the same edge costs one declaration on A 901 if constrained to a single first action. These comparisons use development examples.

The independent checks matched 18,144 member joins, 54 privileged optima and 387 terminal B results. They also compared 500 small decision games and all 32,768 conflict graphs on six vertices. Require complete, ordered parents before edge scoring. The held outcomes have not been generated.
