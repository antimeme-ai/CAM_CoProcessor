# 45 · Search from predicted contacts

The [calculation](../../scripts/marks/contact.py) and [restricted search](../../src/bin/cam-marks/menu.rs) matched my independent numerical checks on the five published drawings and invented forecasts.

## Separate a missing response from a damaged prediction

The [plan](../MARKS_PLAN.md) reserves four 255 values for an unmeasured continuation in one diagnostic. The [menu interface](../../scripts/marks/search.py) accepts that tuple in an ordinary forecast too. On Plus from 17 the winning request is 21 followed by 82, earning one declaration. Set just the terminal record for body 1 and these choices to four 255 values. The routine silently returns stop and zero. This is correct for an explicitly missing response. In ordinary predictions it conceals missing data. Require an explicit diagnostic mode or enforce depth range before normal search. Reject partial sentinels in either case.

## Independent checks

- I rebuilt each 225-site stock from [Study 27](../../papers/frumentarii/27_capabilities.md) and [Study 29](../../papers/frumentarii/29_which_questions.md). I used integer Manhattan discs, identical on this lattice at radii one and two. Applying every ordered request pair and inspecting final stock gave 66,568 individually permissible pairs out of 529,000. The mark arrays, caps and sample depths agreed. A scalar search grouped actual replies twice, maximized within each first group and retained the earliest tie. All 210 plans matched in count, opening and eight continuation fields. In Near, Far, Base, Plus, Shifted order the sums are 21, 12, 14, 23, 14 and with central cuts only 15, 6, 6, 6, 6.
- On [Base](../../papers/frumentarii/34_forecasting_marks.md) the two central cuts at five then two produce (0,0,2,5) and (5,2,2,5) for bodies 1 and 5. Altering the first body's low marker alone leaves all counts intact. Changing both markers gains two on 17 and 255. Changing only its reading gains one there. Setting the **old** minimum to zero changes 228 admissions. Zeroing the predicted **new** minimum instead changes 20,192.
- On [Plus](../../papers/frumentarii/35_unseen_relations.md) for body 7 the two opening marks at request three differ at exactly entries 11 and 13. Request eight at N yields five after H and six after the sweep, against cap five.
- All nine existing tests passed. My separate scalar planner also matched all 336 plans on eight synthetic arrays in both modes, including missing continuations, conflicting fields, shared replies of zero or sixteen, permuted big-endian matrix indices and three workers.

**Recheck.** The new flag rejects the missing tuple in both ordinary modes. With `missing=True` the diagnostic still returns zero. A partial sentinel fails in both. The contact, restricted and full suites passed all 13 tests.

## Full-library calculation

I checked the [full solver](../../src/bin/cam-marks/full.rs) against the earlier [Advance](../ADVANCE_RUN.md) banks, separately from the five drawings above. The 4,721 B entries represent 4,717 distinct job numbers. All 99,141 support counts match the original solver. I rebuilt the lattice with unions of squared-distance discs and replayed the retained choices on stock for every member. All 128,045 acting members also matched `named`. The trials include 13,488 zero opening replies, 15,184 second probes and 698 mandatory stops after a first cut. Each observed group took a common action and each final declaration required unanimous completion.

- Within a fixed relation, increasing caps, decreasing the greatest missed demand and enlarging coverage preserve each available request's membership and can only add passes. Equivalent openings need identical first limits and sets of surviving second records. The representative probe must follow the actual first footprint. On 901 from 17 after 2003, probe 63 reads zero or three. Fixed probe 107 reads zero twice. An admitted zero-cap opening necessarily returns zero for every member, like a blank probe. In contrast a positive-cap path can yield an informative zero.
- I enumerated all 10,960 cuts and 225 probes per unresolved branch without second-path pruning on 901, 4332, Base and Plus. I also tried a synthetic nonmonotone response with repeated zeros and a separate single change on Plus. All 189 maxima matched. On Plus setting body 7's response at old minimum two and request eight from six to five increases the sum from 23 to 24 solely on mask 192. Opening 2703 gives both members two. The change admits 5442 for body 7, so both can declare.
- Treat the finish bit of a [named query](../../scripts/marks/search.py) as satisfaction of the lower bounds. On Base, codes 10922 and 1339 for body 5 return (0,0,16,1,1,16,0,2). The first cut would damage the piece. The final lower bounds hold in this hypothetical stock. A physical pass also requires no protected loss.

These are checks of primary counts and concrete witnesses. The compressed solver has no obligation to reproduce the physical solver's secondary tie choices.
