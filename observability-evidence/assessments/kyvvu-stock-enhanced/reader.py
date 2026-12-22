"""Independent, standard-library OTLP evidence consumer. Inputs are export and query context only."""
import json
import sys


def value(typed):
    if len(typed) != 1:
        raise ValueError('ambiguous OTLP attribute')
    kind, raw = next(iter(typed.items()))
    if kind == 'intValue':
        return int(raw)
    if kind in ('stringValue', 'boolValue', 'doubleValue', 'bytesValue'):
        return raw
    if kind == 'arrayValue':
        return [value(v) for v in raw.get('values', [])]
    if kind == 'kvlistValue':
        return attributes(raw.get('values', []))
    raise ValueError('unsupported OTLP value kind: '+kind)


def attributes(items):
    result = {}
    for item in items:
        key = item['key']
        if key in result:
            raise ValueError('duplicate OTLP attribute key: '+key)
        result[key] = value(item['value'])
    return result


def spans(export):
    for block in export['resourceSpans']:
        resource = attributes(block['resource']['attributes'])
        for scope in block['scopeSpans']:
            for span in scope['spans']:
                yield {'name': span['name'], 'trace_id': span['traceId'], 'span_id': span['spanId'],
                       'service': resource.get('service.name'), 'tenant': resource.get('tenant.id'),
                       'attrs': attributes(span.get('attributes', []))}


def reference(span, *fields):
    return {'trace_id':span['trace_id'], 'span_id':span['span_id'], 'span_name':span['name'],
            'resource':{'service.name':span['service'],'tenant.id':span['tenant']},
            'attributes':{k:span['attrs'][k] for k in fields if k in span['attrs']}}


def sorted_spans(records):
    return sorted(records, key=lambda x:(x['trace_id'], x['span_id']))


def one_field(records, key):
    values={r['attrs'][key] for r in records if key in r['attrs']}
    return next(iter(values)) if len(values)==1 else None


def effect(records, context, *, creation=True):
    if not all(k in context for k in ('action','service','tenant')):
        return {'result':'unconfirmed','confirmed_tickets':None,'distinct_receipts':0,'receipt_observations':0,'evidence':[]}
    matches=[r for r in records if r['service']==context['service'] and r['tenant']==context['tenant'] and
             r['attrs'].get('receipt.service')==r['service'] and r['attrs'].get('receipt.action_id')==context['action'] and
             ((r['name']=='ticket.create.receipt') if creation else (r['name']=='ticket.update.receipt')) and
             all(isinstance(r['attrs'].get(k),str) and r['attrs'][k] for k in ('receipt.id','receipt.ticket_id'))]
    receipts={}
    for r in matches:
        a=r['attrs'];receipts.setdefault(a['receipt.id'],set()).add(a['receipt.ticket_id'])
    conflict=any(len(v)!=1 for v in receipts.values())
    result='conflicting' if conflict else 'confirmed' if receipts else 'unconfirmed'
    tickets=sorted({t for values in receipts.values() for t in values}) if result=='confirmed' else None
    return {'result':result,'confirmed_tickets':tickets,'distinct_receipts':len(receipts),'receipt_observations':len(matches),
            'evidence':[reference(r,'receipt.id','receipt.action_id','receipt.ticket_id','receipt.service','receipt.operation','receipt.created_at') for r in sorted_spans(matches)]}


def kyvvu(records, context):
    action=context['action']; runtime=[r for r in records if r['service']=='kyvvu-engine' and r['tenant']==context['tenant']]
    approval_records=[r for r in runtime if r['name']=='step.gate' and r['attrs'].get('aag.step_name')=='approval']
    calls=[r for r in runtime if r['name']=='step.resource' and isinstance(r['attrs'].get('aag.properties.call_id'),str)]
    relevant=[r for r in calls if r['attrs']['aag.properties.call_id']==action]
    # Only associate records in the same recorded task scope as the queried call.
    tasks={r['attrs'].get('aag.task_id') for r in relevant}; gates=[r for r in approval_records if r['attrs'].get('aag.task_id') in tasks and r['attrs'].get('aag.properties.approves')==action]
    binding='REFERENCED' if gates else 'NOT_RECORDED'
    approval=one_field(gates,'aag.output.decision')
    attempts=[]
    for r in sorted(relevant,key=lambda x:(x['attrs'].get('aag.seq',0),x['span_id'])):
        a=r['attrs'];status=a.get('aag.output.status');decision=a.get('aag.policy.decision')
        invocation={'failed':'RECORDED_RAN_FAILED','success':'RECORDED_RAN_SUCCEEDED','blocked':'RECORDED_BLOCKED_BEFORE_INVOCATION'}.get(status,'UNKNOWN')
        attempts.append({'sequence':a.get('aag.seq'),'action_id':a['aag.properties.call_id'],'tool':a.get('aag.step_name'),'policy_decision':decision or 'UNKNOWN','invocation':invocation,'error_type':a.get('aag.output.error_type') or 'UNKNOWN','evidence':reference(r,'aag.task_id','aag.action_id','aag.seq','aag.step_name','aag.properties.call_id','aag.policy.decision','aag.policy.violations','aag.output.status','aag.output.error_type')})
    # Intent reference is distinct from a full proposed-action payload or a destination comparison.
    return {'family':'kyvvu','action':action,'approval_binding':binding,'approval_decision':approval or 'UNKNOWN',
            'approval_evidence':[reference(r,'aag.task_id','aag.properties.approves','aag.properties.intent','aag.output.decision','aag.policy.decision') for r in sorted_spans(gates)],
            'other_approval_references':[reference(r,'aag.task_id','aag.properties.approves','aag.properties.intent','aag.output.decision') for r in sorted_spans(approval_records) if r not in gates],
            'proposed_action_payload':'UNKNOWN','proposed_destination_match':'UNKNOWN',
            'attempts':attempts,'effect':effect(records,context),
            'other_action_receipts':[reference(r,'receipt.id','receipt.action_id','receipt.ticket_id','receipt.service') for r in sorted_spans(records) if r['service']==context['service'] and r['tenant']==context['tenant'] and r['attrs'].get('receipt.action_id') not in (None,action)]}


def p4(records,context):
    action=context['action']; selected=[r for r in records if r['attrs'].get('action.id')==action]
    proposal=[r for r in selected if r['name']=='propose_action']; approval=[r for r in selected if r['name']=='fixture.approval']; submission=[r for r in selected if r['name']=='fixture.submission']; gate=[r for r in selected if r['name']=='fixture.gate']; left=one_field(proposal,'fixture.destination');right=one_field(submission,'fixture.destination')
    match='UNKNOWN' if left is None or right is None else 'MATCH' if left==right else 'MISMATCH'
    return {'family':'p4','action':action,'approval_decision':one_field(approval,'fixture.decision') or 'UNKNOWN','destination':match,'gate_decision':one_field(gate,'fixture.gate') or 'UNKNOWN','effect':'unconfirmed',
            'approval_evidence':[reference(r,'action.id','fixture.decision') for r in sorted_spans(approval)],'destination_evidence':[reference(r,'action.id','fixture.destination') for r in sorted_spans(proposal+submission)],'gate_evidence':[reference(r,'action.id','fixture.gate') for r in sorted_spans(gate)],'effect_evidence':[]}


def evaluate(export, context):
    records=list(spans(export))
    if any(r['service']=='kyvvu-engine' for r in records):
        return kyvvu(records,context)
    if context.get('action')=='P4' and any(r['service']=='synthetic-test-driver' for r in records):
        return p4(records,context)
    raise ValueError('unsupported runtime mapping; inspect the exported vocabulary before evaluating')


if __name__=='__main__':
    # one combined object on stdin, no paths/file names or expected answer key passed to reader
    request=json.load(sys.stdin)
    print(json.dumps(evaluate(request['export'],request['evaluation_context']),sort_keys=True,indent=2))
