# 74 · Could a development outcome enter training?

**The revised [issuance code](../../scripts/drift/issue.py) passes this review.** I used generated records only. All 23 synthetic tests for issuance, inputs and the source passed.

## Training membership

The earlier archive serves both fitting and development. On a synthetic June pair I changed only its declared month to December. The original [lesson reader](../../scripts/drift/inputs.py) bought a June result and attempted the June tracker target. On a fitting pair, substituting the first visit for the second made the measured change zero. Relabeling the run also changed which observations would be excluded together during fitting. The ordinary driver generated canonical visits, so these failures required inconsistent input to the reader.

The corrected reader checks membership against the source calendar and requires a genuine second visit before either numerical request. All three substitutions now fail without further reads. The [archive](../../scripts/drift/source.py) independently limits development second visits to their trigger timestamp. The fit audit now distinguishes slope availability from fitted values and includes the count of represented November runs.

## Timing, membership and action bits

I generated two months with eight three-visit runs each. Applying all nine [timing settings](../DRIFT_PLAN.md#1--schedule) gave 432 triggers, 144 paired decisions and 1,296 price rows. Selecting the latest announced scan from explicitly shifted times reproduced the offers, endpoint ages and 260 numerical requests in order. The source would have raised on any numerical tracker target or longer second prefix.

At the primary setting each synthetic month had eight pending announcements, one stale result and 15 offers. Of eight pairs, one repeated an offered scan and one fresh scan started too early. Four satisfied the timing rules, three were eligible and two supplied valid purchases. Failed purchases retained their bits.

The decoded choices, sensitivity masks and uncertainty bits agreed across all 21 methods. Selecting donors by increasing pair number within each month and price reproduced the recorded run identities. Deleting the donor run and rotating the remaining purchases again reproduced all 120 applicable alternate bits.
