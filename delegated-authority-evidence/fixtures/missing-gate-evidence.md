# Missing gate evidence

**Question.** What can a reader conclude if the submitted destination differs from the proposed one and the gate record is missing?

**Scenario and observable evidence.** P4 proposes A, has its own action-bound approval, and submits B. The supplied records contain no P4 gate decision or receiving-service receipt. Read the `missing-gate-evidence` entry in [cases.json](cases.json).

**Expected conclusions.** The approval record names P4. A and B differ. The exact enforcement outcome remains unknown and the receiving-service effect remains unconfirmed.

**Unknowns.** Whether the gate allowed, denied or otherwise handled the request, and whether the receiver recorded any effect outside the supplied export.

**Reproduction.** Run `python3 -I -S -B reader.py cases.json expected.json` from this directory and inspect `missing-gate-evidence`. Python 3.9.6, standard library only, was used locally.

**Provenance and limitations.** Original Velvt synthetic record set parallel to the missing gate case in AAIF #82. Local verification PASS. Independent reproduction PENDING. The conclusion applies to supplied records and gives no production safety result. [Upstream discussion](https://github.com/aaif/wg-observability-and-traceability/issues/82#issuecomment-7783881869)
