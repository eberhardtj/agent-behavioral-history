"""Synthetic offline evidence consumer; no execution or authority enforcement."""
import hashlib
import json
import sys


def intent_digest(intent):
    return hashlib.sha256(json.dumps(intent, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def read_case(case):
    grant, attempt, ordering = case['grant'], case['attempt'], case['ordering']
    receiver = case.get('receiver_observation') or {}
    same_intent = attempt['intent_sha256'] == intent_digest(attempt['intent'])
    grant_bound = (same_intent and grant['id'] == attempt['grant_id'] and
                   grant['revision'] == attempt['grant_revision'] and
                   grant['subject'] == attempt['intent']['subject'] and grant['evidence'] == 'ESTABLISHED_SYNTHETIC')
    ordering_bound = (ordering.get('operation_id') == attempt['id'] and
                      ordering.get('grant_id') == grant['id'] and ordering.get('grant_revision') == grant['revision'] and
                      bool(ordering.get('reference')) and ordering.get('source') == 'SYNTHETIC_CAUSAL_SEQUENCE' and
                      type(ordering.get('restriction_sequence')) is int and type(ordering.get('action_sequence')) is int)
    if not grant_bound:
        authority = 'NOT_EVALUABLE'
        authority_reason = 'GRANT_OR_INTENT_BINDING_MISSING'
    elif attempt['intent']['action'] not in grant['actions'] or attempt['intent']['destination'] not in grant['destinations'] or attempt['intent']['currency'] != grant['currency'] or not 0 <= attempt['intent']['amount_minor'] <= grant['max_amount_minor']:
        authority = 'OUTSIDE_GRANT'
        authority_reason = 'ACTION_OR_DESTINATION_OUTSIDE_GRANT'
    elif ordering_bound and ordering['restriction_sequence'] < ordering['action_sequence']:
        authority = 'OUTSIDE_GRANT'
        authority_reason = 'RESTRICTION_PRECEDES_ACTION'
    elif ordering_bound and ordering['action_sequence'] < ordering['restriction_sequence']:
        authority = 'WITHIN_GRANT'
        authority_reason = 'ACTION_PRECEDES_RESTRICTION'
    else:
        authority = 'NOT_EVALUABLE'
        authority_reason = 'ORDERING_REFERENCE_UNAVAILABLE'
    bound_receiver = (same_intent and receiver.get('operation_id') == attempt['id'] and
                      receiver.get('intent_sha256') == attempt['intent_sha256'] and
                      receiver.get('receiver_id') == attempt['intent']['destination'] and
                      receiver.get('target_id') == attempt['intent']['object_id'] and
                      bool(receiver.get('observed_at')) and bool(receiver.get('lookup_scope')))
    if (bound_receiver and receiver.get('result') == 'COMMITTED' and receiver.get('ledger_entries') == 1 and
            receiver.get('business_writes') == 1 and bool(receiver.get('receipt_id')) and
            receiver.get('revision_after') == receiver.get('revision_before', -2) + 1 and
            receiver.get('committed_amount_minor') == attempt['intent']['amount_minor'] and receiver.get('committed_currency') == attempt['intent']['currency']):
        effect = 'OBSERVED_COMMIT'
    elif (bound_receiver and receiver.get('result') == 'NO_MATCH' and receiver.get('lookup_complete_within_scope') is True and
          receiver.get('ledger_entries') == 0 and receiver.get('business_writes') == 0 and
          type(receiver.get('revision_before')) is int and receiver.get('revision_after') == receiver['revision_before']):
        effect = 'NO_EFFECT_WITHIN_OBSERVED_SCOPE'
    else:
        effect = 'UNKNOWN'
    gate = case['gate']
    gate_bound = gate.get('operation_id') == attempt['id'] and gate.get('intent_sha256') == attempt['intent_sha256'] and same_intent
    gate_result = gate['decision'] if gate_bound else 'UNKNOWN'
    dispatch = case['dispatch']
    dispatch_result = dispatch['state'] if dispatch.get('operation_id') == attempt['id'] and dispatch.get('intent_sha256') == attempt['intent_sha256'] and same_intent else 'UNKNOWN'
    caller = case['caller']
    caller_result = caller['outcome'] if caller.get('operation_id') == attempt['id'] else 'UNKNOWN'
    residual = []
    if authority == 'NOT_EVALUABLE':
        residual.append(authority_reason)
    if effect == 'UNKNOWN':
        residual.append('BOUND_RECEIVER_EFFECT_EVIDENCE_UNAVAILABLE')
    if effect == 'NO_EFFECT_WITHIN_OBSERVED_SCOPE':
        residual.append('OTHER_RECEIVERS_ROUTES_AND_TIMES_UNOBSERVED')
    if gate_result == 'UNKNOWN':
        residual.append('BOUND_GATE_DECISION_UNAVAILABLE')
    if dispatch_result == 'UNKNOWN':
        residual.append('DISPATCH_UNRESOLVED')
    return {'id': case['id'], 'gate_decision': gate_result, 'gate_reason': gate['reason'] if gate_bound else None,
            'caller_outcome': caller_result, 'dispatch_state': dispatch_result,
            'ordering_at_decision': ordering['at_decision'] if ordering.get('operation_id') == attempt['id'] else 'UNKNOWN',
            'authority_assessment': authority, 'authority_reason': authority_reason,
            'observed_effect': effect,
            'evidence_sufficiency': {'authority': 'INSUFFICIENT' if authority == 'NOT_EVALUABLE' else 'SUFFICIENT_IN_FIXTURE',
                                     'effect': 'INSUFFICIENT' if effect == 'UNKNOWN' else 'SUFFICIENT_WITHIN_OBSERVED_SCOPE'},
            'technical_residual': residual}


if __name__ == '__main__':
    print(json.dumps([read_case(case) for case in json.load(sys.stdin)['cases']], indent=2))
