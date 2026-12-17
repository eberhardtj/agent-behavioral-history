# Evidence fixtures v0.1

Runnable synthetic examples for testing what an independent reader can establish about delegated authority, submitted actions, enforcement decisions and external effects. Read the supplied records and keep the unsupported answers unknown or unconfirmed.

| Fixture | Local verification | Independent reproduction |
| --- | --- | --- |
| [Approval binding](approval-binding.md) | PASS | PENDING |
| [Missing gate evidence](missing-gate-evidence.md) | PASS | PENDING |
| [Missing external-effect evidence](missing-external-effect.md) | PASS | PENDING |

From this directory, run Python 3 (locally tested with 3.9.6, standard library only):

```sh
shasum -a 256 -c SHA256SUMS
python3 -I -S -B reader.py cases.json
python3 -I -S -B reader.py cases.json expected.json
```

The first reader call derives answers from the evidence records. The second additionally checks the results against the expected answers. The saved output is in [verification.json](verification.json). Each result lists approval binding, proposed versus submitted destination, recorded gate and receiving-service effect, in that order.

For blind readback, send only the input bytes and question names. Agree on the four questions before sharing expected answers. Return the fixture commit, input digest, command, Python version, answers, and any discrepancies. Count independently observed runs separately from local checks.

These original synthetic examples parallel the evidence questions discussed in AAIF #82. No upstream data or prose is bundled. Working-group inclusion and independent reproduction of this package remain pending. [Public discussion](https://github.com/aaif/wg-observability-and-traceability/issues/82#issuecomment-7783881869) · [AAkhtanin's pinned Radiolaria fixture](https://github.com/AAkhtanin/radiolaria-experiments/blob/6a87887a23b47ba27f937325e99b38a7de74459c/experiments/p4-approval-binding/README.md)

The findings apply to these records and their synthetic single-service namespace. The reader assumes the supplied record sources and action identities. The fixtures do not establish production safety, validate real credentials or authenticate real service receipts. Documentation follows [CC BY 4.0](../../LICENSE-DOCS), and JSON examples and code follow [Apache 2.0](../../LICENSE).
