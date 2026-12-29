# Advance forecast · independent review

I checked [the forecast commands](../../scripts/advance/forecast.py) against the [plan](../ADVANCE_PLAN.md). I used invented deployments and grids, including the [hand-built development quartet](../../papers/frumentarii/22_unseen.md#a-four-way-intervention-to-check-by-hand). All [eight test methods](../../tests/test_advance_forecast.py) passed with those fixtures substituted at setup. No trained student, held input or outcome bank entered the checks.

## Inference and numeric identity

I independently summed the two layers in order with scalar tanh, rounded the active logits to the prescribed grid and projected costs with integer arithmetic. The 75 student columns agreed on three examples, including a failed student using the fallback. All 78 ordinary message columns and seven sets of prices survived singleton, repeated and reordered queries. The prediction function takes bands and deployment data. The separate hybrid computes responses after reading the ordinary forecast.

- A half-unit logit advantage over zero tied at zero. One and a half units won. Inactive logits of 100 lost both times. All-negative tied projections selected the first active row.
- A radius-two diamond about (12,4), ceiling 12, requiring 12 at (11,4) and (14,4), gives published code 3. That code is inactive in the toy learned dictionary. The published lookup correctly keeps its own labels.
- I decoded the little-endian dimensions, eight 13-word dictionary entries and 29,096 double values independently. The 233,228-byte student reproduced column 311. Failed Joint seed 11 gave the 460-byte dictionary and fallback. I verified the ordinary and hybrid round trip with Joint, Price and Spread failures in the same deployment. An existing export survived an attempted overwrite.

## Corrections checked

The original hybrid accepted an inactive Joint message and a replacement student that changed every Joint message. The readers also accepted a neighbor code that contradicted its prices and 99 declarations for a singleton. The revised deployment-aware read rejects the changed student before hybrid computation. I changed the tables in 17 separate cases and regenerated their checksums to exercise the content checks. Inactive codes, failed fallback mismatches, bad projections, wrong headers, impossible support totals, inconsistent denominators and impossible work counts were rejected.

Two isolated required cells 112 and 120 with bands [1,2] and all other sites protected yield two components and zero candidate work. The old work-count test incorrectly demanded a connected fallback. The revised topology check accepts the exact zero. A complex bias containing an infinite imaginary part also used to export after conversion to real. Both forecast and export now reject malformed students.

For scoring, supply the deployment to both readers and the bands and checked first forecast to the hybrid reader. The shorter calls omit those cross-checks. The forecast checksums cover deterministic prediction tables. Elapsed times require their own reporting checks.
