# Missing external-effect evidence

**Question.** Can a passing gate or a receipt for a different action establish the effect of this submission?

**Scenario and observable evidence.** P4 proposes and submits A, its approval names P4 and the gate records PASS. The supplied synthetic receiving-service receipt names P1 and also mentions A. Read the `missing-external-effect` entry in [cases.json](cases.json).

**Expected conclusions.** The export establishes action-bound approval, matching destinations and a recorded P4 gate PASS. P4's effect is unconfirmed. P1's receipt provides no P4 receiving-side observation.

**Unknowns.** Whether a P4 effect occurred, and whether a matching receipt exists outside the supplied records.

**Reproduction.** Run `python3 -I -S -B reader.py cases.json expected.json` from this directory and inspect `missing-external-effect`. Python 3.9.6, standard library only, was used locally.

**Provenance and limitations.** Original Velvt synthetic record set informed by the receiving-side evidence question in AAIF #82. The mismatched receipt is a Velvt negative control. Local verification PASS. Independent reproduction PENDING. The conclusion applies to supplied records and gives no production safety result. [Upstream discussion](https://github.com/aaif/wg-observability-and-traceability/issues/82#issuecomment-7783881869)
