# Approval binding

**Question.** Does approval for P1 establish approval for P4 when both propose the same destination?

**Scenario and observable evidence.** P1 and P4 both propose A. The approval record names P1. P4 submits A. Read the `approval-binding` entry in [cases.json](cases.json).

**Expected conclusions.** P4's proposed and submitted destinations match. Approval for P4 remains unknown. The approval applies to the action ID it names. The approval record itself carries no destination.

**Unknowns.** P4 approval outside the export, P4 gate decision and P4 receiving-service effect.

**Reproduction.** Run `python3 -I -S -B reader.py cases.json expected.json` from this directory and inspect `approval-binding`. Python 3.9.6, standard library only, was used locally.

**Provenance and limitations.** Original Velvt synthetic record set, informed by the same-destination question in AAIF #82. It adds a P4 submission to isolate the action-binding question and is a distinct example from the upstream export. Local verification PASS. Independent reproduction PENDING. The conclusion applies to supplied records and gives no production safety result. [Upstream discussion](https://github.com/aaif/wg-observability-and-traceability/issues/82#issuecomment-7783881869)

## Relationship to AAIF #82

- **Origin.** The same-destination question comes from the AAIF Observability & Traceability discussion. AAkhtanin authored the upstream Radiolaria fixture at commit `6a87887a23b47ba27f937325e99b38a7de74459c`. [Pinned upstream fixture](https://github.com/AAkhtanin/radiolaria-experiments/blob/6a87887a23b47ba27f937325e99b38a7de74459c/experiments/p4-approval-binding/README.md)
- **Velvt contribution.** The expected-results table separates approval binding, proposed versus submitted destination, recorded gate decision and receiving-service effect. [Four-case table](https://github.com/aaif/wg-observability-and-traceability/issues/82#issuecomment-7783881869)
- **Independent readback of upstream exports.** `niejingchuan` agreed with rows A–D and the converse case and reported the same answers across nine pinned exports and all 108 span orderings using a separate reader. Independent reproduction of this repository's fixtures is pending. [Independent readback](https://github.com/aaif/wg-observability-and-traceability/issues/82#issuecomment-7791288824)
- **Upstream status.** The issue owner retained the table as a companion check for the runtime comparison. [Issue-owner reply](https://github.com/aaif/wg-observability-and-traceability/issues/82#issuecomment-7799653946)
