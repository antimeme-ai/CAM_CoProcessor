# 0008 · 2026-12-29 · One result can reference two components

I wrote [the tests](../tests/test_inspection.py) first. Running `python3 -m unittest -v tests.test_inspection` failed to import the missing module. After implementing [the reader](../scripts/inspection.py), seven synthetic tests passed. The opt-in test against verified archive 9101 then failed. My expected set of unreferenced Plate components contained 157. The reader found none.

I checked the original Plate first-article QIF. Result 117 references two actual components, 156 and 157. My earlier check had considered only the first child. Component 157 lacks a serial. I corrected the [review](../docs/reviews/02_plan_body.md), [plan](../docs/IMPLEMENTATION.md) and test expectation. The additional synthetic case preserved both references and counted readings once, but initially failed because it did not mark the known candidate serial within a shared result as ambiguous. The report now exposes both the ambiguity and the component IDs.

Eight synthetic tests passed. With `CHECK_9101=1` all nine passed. Running `python3 -m scripts.inspection` found six documents, 60 trace names and one broken feature reference count. The [results](../docs/results/inspection.md) explain why no verified connection to an operation follows. The experiment performed no joins, repairs, network requests or schema validation.
