# QA and Repair Guide

Before handoff, VDG runs independent LLM review and deterministic Decision Card
checks: required sections, source-post leakage, reference limit and mandatory
avoid rules. A failing card is not written as `DECISION_CARD_READY`.

The reusable QA layer supports source failure codes F01–F18. It maps concept
failures (for example multiple focal points or invented claims) to
`REBUILD_CONCEPT`; identity, crop, text, background and balance defects map to
`REPAIR_RENDER`; a sole crop defect may be `LOCAL_EDIT`. Repair packets always
preserve the frozen thesis and metaphor unless the class is `REBUILD_CONCEPT`.

`F07_ACCIDENTAL_CROP` includes a Navigator pressed to a canvas edge, a clipped
side silhouette, a crop through a joint, or a partial leg/foot. A valid repair
restores the frozen `WHOLE_FIGURE_SAFE` or `WAIST_UP_SAFE` mode without changing
the concept.

Image QA is intentionally human-operated in the file MVP. Use
`record-feedback` with `IMAGE_ACCEPTED` or `IMAGE_REJECTED`; rejection never
silently rewrites a Decision Card. Notes become calibration material for future
policy updates.
