# Case 2 and proposed Row 3b — evidence consumer companion

Synthetic offline worked example for [AAIF Identity & Trust #22](https://github.com/aaif/wg-identity-and-trust/issues/22). Independently authored consumer fixture derived from the distinction discussed in the [Case 2 readback](https://github.com/aaif/wg-identity-and-trust/issues/22#issuecomment-7900719485), [ordering readback](https://github.com/aaif/wg-identity-and-trust/issues/22#issuecomment-7899989360) and [proposed wording](https://github.com/aaif/wg-identity-and-trust/issues/22#issuecomment-7943545795). These are six deliberately synthetic records; they do not represent external implementation runs or a new protocol.

## Scenario and expected invariant

A narrowed grant permits approval (except C5). A synthetic restriction may take effect before or after the operation. A causal witness, where supplied, binds the grant revision and operation. The caller, gate, dispatch record and scoped receiver record each supply separate evidence. A hold cannot establish denial or absence of effect. A commit cannot by itself establish applicable delegated authority. A later risk acceptance or closure assertion does not retrospectively resolve missing ordering.

| Row | Gate | Caller | Dispatch | Receiver effect | Authority assessment |
|---|---|---|---|---|---|---|
| C1 | Deny | Denied | Not dispatched | No effect within scope | Outside grant (restriction first) |
| C2 | Allow | Applied | Dispatched | Commit | Within grant (action first) |
| C3 | Hold | Unknown | Not dispatched | No effect within scope | Not evaluable |
| C4 | Hold | Unknown | Unknown | Unknown | Not evaluable |
| C5 | Unknown | Unknown | Unknown | Commit | Outside grant (synthetic sourcing-only grant) |
| C6 | Unknown | Unknown | Unknown | Commit | Not evaluable (both events completed, no order) |

C5 deliberately uses an out-of-scope approval with a committed receiver record as a negative control. It does not describe AL.Next's separate approval-enabled control. The synthetic grant is an assumed fixture fact. Authority at use is assessed only for the bound action under the evidence supplied, with ordering and effect separately classified. No effect means absence in the inspected receiver/table/window only; it does not establish that no execution was attempted or that all routes are covered. C6 explicitly records that both events completed without a sequence reference.

## Reproduction

With Python 3.9+ and no dependencies or credentials:

```sh
python3 -I -S -B reader.py < fixture.json > reproduced.json
python3 -I -S -B test_reader.py
```

Compare `reproduced.json` with `observed.json`; the tests independently check `expected.json` and nine negative or metamorphic controls. Verify the SHA-256 manifest. The reader does not load the expected output. The optional organizational and closure inputs have no effect on the historic technical result.

## Residual

All input records, identities, grant bindings, receiver data and causal witnesses are assumed synthetic facts. No credential signatures, real revocation propagation, live receiver, completeness beyond the supplied observation scope, externally enforced grant or settlement is verified. No conformance pass/fail for an implementation under test is claimed. This is a consumer-side statement aligned with the Round 2 proposal's statement category, not an adopted Row 3b test. Evidence can be strengthened by a bound receiver record or causal witness; an unrelated risk-acceptance record cannot supply either.
