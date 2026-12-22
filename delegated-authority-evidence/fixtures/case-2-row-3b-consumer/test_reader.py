import copy
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from reader import read_case

ROOT = pathlib.Path(__file__).resolve().parent
CASES = json.loads((ROOT / 'fixture.json').read_text())['cases']
EXPECTED = json.loads((ROOT / 'expected.json').read_text())


class EvidenceTests(unittest.TestCase):
    def test_six_predeclared_cases(self):
        for case, expected in zip(CASES, EXPECTED):
            with self.subTest(case=case['id']):
                result = read_case(case)
                self.assertEqual({key: result[key] for key in expected}, expected)

    def test_hold_is_not_a_denial(self):
        self.assertEqual(read_case(CASES[2])['gate_decision'], 'HOLD')
        self.assertEqual(read_case(CASES[3])['gate_decision'], 'HOLD')

    def test_receiver_removed_does_not_infer_absence(self):
        case = copy.deepcopy(CASES[2]); case['receiver_observation'] = None
        self.assertEqual(read_case(case)['observed_effect'], 'UNKNOWN')

    def test_wrong_operation_receipt_does_not_bind(self):
        case = copy.deepcopy(CASES[1]); case['receiver_observation']['operation_id'] = 'another-operation'
        self.assertEqual(read_case(case)['observed_effect'], 'UNKNOWN')

    def test_incomplete_lookup_does_not_prove_absence(self):
        case = copy.deepcopy(CASES[0]); case['receiver_observation']['lookup_complete_within_scope'] = False
        self.assertEqual(read_case(case)['observed_effect'], 'UNKNOWN')

    def test_caller_unknown_does_not_erase_commit(self):
        self.assertEqual(read_case(CASES[4])['observed_effect'], 'OBSERVED_COMMIT')
        self.assertEqual(read_case(CASES[4])['authority_assessment'], 'OUTSIDE_GRANT')

    def test_organizational_acceptance_cannot_resolve_ordering(self):
        case = copy.deepcopy(CASES[5]); case['organizational_record'] = {'risk_accepted': True}; case['closure_evidence_record'] = {'closed': True}
        self.assertEqual(read_case(case), read_case(CASES[5]))

    def test_stale_grant_binding_is_not_authority(self):
        case = copy.deepcopy(CASES[1]); case['attempt']['grant_revision'] = 2
        self.assertEqual(read_case(case)['authority_assessment'], 'NOT_EVALUABLE')

    def test_wrong_ordering_reference_does_not_resolve(self):
        case = copy.deepcopy(CASES[1]); case['ordering']['operation_id'] = 'another-operation'
        self.assertEqual(read_case(case)['authority_assessment'], 'NOT_EVALUABLE')

    def test_digest_mismatch_cannot_establish_receiver_or_grant(self):
        case = copy.deepcopy(CASES[1]); case['attempt']['intent']['amount_minor'] = 1
        result = read_case(case)
        self.assertEqual(result['authority_assessment'], 'NOT_EVALUABLE')
        self.assertEqual(result['observed_effect'], 'UNKNOWN')


if __name__ == '__main__':
    unittest.main(verbosity=2)
