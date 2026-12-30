# 54 · Why three triggers can miss an actual decision

A tool might need many numbers to reconstruct a probability table but very few to decide whether to pay for a point. [Study 53](53_one_extra_point.md) found a rule for obtaining all needed numbers by making an extra purchase after any of four specific sequences. **Could three sequences always suffice to make the optimal decisions?** For the independent-bit family in [Study 51](51_west_first.md), the answer is no. This holds even with infinitely many campaigns and eight distinct tables with known equal weights.

## Which collection rules?

Keep every purchase of the productive rule in Study 53. In a campaign with three pieces of high type A and one of high type B, choose a **fixed** set of exact ordered triples on A which trigger an additional question on B. Leave B untouched until the A questions have settled. A low on the first or second A stops the questions. So there are 12 possible terminal triples. A decision to ask on an earlier stop would add only first- or second-degree evidence in A. Keep the order within each type independent of the replies. Allow as many questions as desired in the reverse orientation.

Write X,Y for the numerators of the probabilities of north 2 and 3 on A, with denominator 100. At each pair in column P below give B the row (4,48,48)/100. At each pair in M give it (88,6,6)/100. For the other task exchange these B assignments. Keep the common failure row. All eight A rows have high probability at least .88. Every pair of tasks belongs to the support of the ideal generator. No assertion about their frequency in a pseudorandom sample is needed.

In each line, P and M have equal sums of 1, X, Y, X², XY and Y². Let d be the sum over P minus the sum over M of the four quantities (X³, X²Y, XY², Y³). For the final history in the table multiply three numerators, using 100−X−Y for a 1. S and N are the difference and sum of these totals over P and M.

| Interval | P | M | d | Final A history | S | N |
|---|---|---|---|---|---:|---:|
| 0 | (2,86) (11,86) (9,86) (6,86) | (8,86) (5,86) (3,86) (12,86) | (−108,0,0,0) | 221 | 108 | 2100 |
| 1 | (2,86) (5,91) (4,91) (7,86) | (2,91) (5,86) (4,86) (7,91) | (0,−60,0,0) | 211 | −120 | 1742 |
| 0–1 | (2,90) (7,84) (6,84) (7,90) | (4,84) (5,90) (4,90) (9,84) | (−72,72,0,0) | 222 | −72 | 1892 |
| 1–2 | (2,86) (12,82) (16,76) (6,92) | (12,76) (2,92) (6,86) (16,82) | (0,−480,480,0) | 211 | −480 | 4016 |
| 0–2 | (4,85) (4,88) (4,93) (11,84) | (10,85) (7,88) (2,93) (4,84) | (108,−108,108,0) | 222 | 108 | 2938 |
| 0–3 | (2,94) (62,34) (63,33) (65,31) | (94,2) (34,62) (33,63) (31,65) | (−172608,172608,−172608,172608) | 233 | −172608 | 613440 |

## Find an indistinguishable pair

All observations on A alone have the same probabilities. So does any pattern with at most two observations on A, including any number on B, by agreement through degree two. Each three-A trigger is high, high and then either high or low. For the tasks to have identical probabilities of all the added observations, every trigger imposes one of these conditions.

- Three highs with k threes require dₖ = 0, numbering from zero.
- Two highs with k threes then a low require dₖ + dₖ₊₁ = 0. Expand 100−X−Y and cancel the lower degrees.

Arrange coordinates 0 to 3 in a line. Mark a coordinate for the first kind of condition. Draw an edge between adjacent coordinates for the second kind. With at most three conditions some connected interval lacks a mark, since adding an edge reduces the number of components by at most one. Choose a table line whose interval is that component, interchanging X and Y if necessary. Those six lines and their reflections cover all ten intervals. In each line d alternates on the interval and is zero elsewhere. Every condition holds. No amount of these training logs reveals which task was drawn. This reasoning also covers purchases added after early lows.

## What the lost information would buy

On the same opening, the best tool for either task buys all three A answers. Every one earns at least 4.06 on its own piece even conditional on the table. Asking B earlier can inform no useful choice on A. It gives up the option to decline B after seeing all of A. In the indicated final history the conditional gains on B are

    −0.02 + 5.04 S/N       and       −0.02 − 5.04 S/N.

The signs are opposite in all six lines. For instance the first gives +.2392 and −.2792. These histories have positive probability under optimal inspection of A. A history such as 211 is reachable by a learned controller even though the **training** rule stops on the earlier low. The missing decision is about paying for evidence on B, regardless of whether training would have reached this history. If a policy tries to avoid it by always buying B early, this too is strictly worse for one task.

## The cheapest qualifying fixed schedule

Three adjacent sums and any one specified high triple determine all four coordinates. No set consisting only of adjacent sums suffices. For a random A table use the [finite average in Study 53](53_one_extra_point.md#a-strong-starting-rule-before-collecting-data). Each ordered pure high triple has probability .097788 and each mixed high triple .0347495. Ending in a low with equal first two grades has probability .0108125 per order and with unequal grades .005901. The latter two orders supply the same condition. Thus the cheapest set capable of resolving every pair above includes one of 231 and 321, both 221 and 331, and one mixed high triple. With 223 this is Study 53's rule.

| Singleton triggers, used both ways | Probability given 3+1 | Added checks per campaign | Mean total net |
|---|---:|---:|---:|
| 221, 231, 331, 223 | .0622755 | .0127540224 | 69.250696635392 |
| 221, 331, 223, 233 | .091124 | .0186621952 | 69.248451529728 |
| All three-high sequences | .404073 | .0827541504 | 69.224096586752 |

The second rule obtains both mixed powers directly, then each pure power by a single subtraction as in Study 53. The first uses 231. In one orientation the chance of 231 followed by B north 2 averages just .000154086912 across tasks. In 1,024 campaigns from one random task the chance of **no such joint example** is at least (1−.000154086912)¹⁰²⁴, about .854. This uses convexity of the zero-count probability in the task-specific event rate.

These are minima for fixed deterministic sets of exact ordered triggers with this schedule and the generator-average point count as price. A policy that can draw an independent coin could buy each of these questions very rarely. There is then no strictly positive minimum asymptotic cost. The argument establishes a worst case for the independent-bit family. It says neither that four are necessary in the balanced family nor that a fitted model usually needs them. A small mixture can use structure beyond linear moment identities.
