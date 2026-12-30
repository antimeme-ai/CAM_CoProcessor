# 56 · Does the forecast follow a different history?

**Accepted after correction.** I reviewed the [donor calculation](../../scripts/marks/fidelity.py) and [diagnostic integration](../../scripts/marks/diagnose.py) against [the proposed exchange](../../journal/0116_marks_donors.md). Only hand drawings and synthetic forecasts entered these CPU checks.

## A wrong control can preserve the error rate

On drawings 9003–9005 set all four forecast terminal fields to 16 everywhere. A path rotation mislabeled as the equal-mark control preserved the error total. The initial recorder accepted 100,352 such exchanges, although 67,624 required different true answers. Supplying the identity permutation for either intervention also passed and erased its denominator.

The revised recorder reconstructs each prescribed assignment, checks the first marks and verifies each exchanged continuation. It rejected all three substitutions. All nine [donor](../../tests/test_marks_donors.py) and [diagnostic](../../tests/test_marks_diagnose.py) tests passed.

## Counting the opportunities

I independently enumerated the literal hand stocks, grouped members by reading within each prior, enforced the two permissions and the mandatory stop, and formed the donor cycles with lists of equal first marks within a slot. Scalar classification on mixed synthetic forecasts matched all 216 contingency rows. The five drawings share three distinct matrices. The first column counts each eligible virtual record once per matrix. The next two count occurrences over drawings, starting supports and members.

| Exchange and true terminal records | Virtual | Recipient reachable | Both histories reachable |
| --- | ---: | ---: | ---: |
| Rotation, different | 201,462 | 139,772 | 69,038 |
| Rotation, equal | 99,594 | 97,346 | 72,121 |
| Equal-mark control, equal | 94,080 | 107,408 | 96,084 |

The last column is an extra hand check. It requires the donor pair to be possible on the same drawing under the same initial support, body and second cut. The diagnostic uses recipient reachability. Among the 97,346 reachable rotation cases with equal targets, 58,230 had zero first replies. In the other 39,116 cases truly different first marks led to the same terminal answer.

## Interpretation

With different targets, a 0 → 1 transition means both histories received their own correct answer with the second command fixed. A deterministic predictor insensitive to the first memory cannot do this. The exchanged answer is also an existing forecast at the donor address, so this is a paired description of the same predictions. With equal targets use the changed count inside 2 → 2 to identify changes between two different wrong answers. Claims about benefit to the tool require the corresponding message changes and signed declarations on actual work.
