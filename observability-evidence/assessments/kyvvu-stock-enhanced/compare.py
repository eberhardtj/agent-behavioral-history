"""Facilitator checks frozen outputs, then runs controlled telemetry-only ablations."""
import copy
import hashlib
import itertools
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from reader import evaluate, effect, spans

read=lambda f:json.loads(f.read_text())
M=read(ROOT/'facilitator-map.json'); F=read(ROOT/'blind-results-freeze.json'); RESULTS={m['id']:read(ROOT/'blind-results'/(m['id']+'.json')) for m in M}
for m in M:
 assert hashlib.sha256((ROOT/'blind-results'/(m['id']+'.json')).read_bytes()).hexdigest()==F['result_hashes'][m['id']+'.json']
 assert hashlib.sha256((ROOT/'blind-inputs'/(m['id']+'.json')).read_bytes()).hexdigest()==m['sha256']
assert hashlib.sha256((ROOT/'reader.py').read_bytes()).hexdigest()==F['reader_sha256']


def load(m):
 return read(ROOT/'blind-inputs'/(m['id']+'.json')),read(ROOT/'blind-inputs'/(m['id']+'.context.json'))['evaluation_context']


def core(r):
 return {'approval_binding':r['approval_binding'],'approval_decision':r['approval_decision'],'proposed_action_payload':r['proposed_action_payload'],'proposed_destination_match':r['proposed_destination_match'],'attempts':[{k:a[k] for k in ('sequence','action_id','tool','policy_decision','invocation','error_type')} for a in r['attempts']],'effect':{k:r['effect'][k] for k in ('result','confirmed_tickets','distinct_receipts','receipt_observations')}}


def all_spans(doc):
 for res in doc['resourceSpans']:
  for scope in res['scopeSpans']:
   for s in scope['spans']:
    yield s


def remove_attribute(doc, span_id, field):
 result=copy.deepcopy(doc)
 for s in all_spans(result):
  if s['spanId']==span_id:
   original=s['attributes'];s['attributes']=[a for a in original if a['key']!=field];assert len(s['attributes'])==len(original)-1;return result
 raise AssertionError('span not found')


kyvvu=[m for m in M if m['family']=='kyvvu']; p4=[m for m in M if m['family']=='p4']; expected_p4={'changed-no-gate.otlp.json':('approved','MISMATCH','UNKNOWN'),'changed-no-submission.otlp.json':('approved','UNKNOWN','FAIL_CLOSED'),'changed.otlp.json':('approved','MISMATCH','FAIL_CLOSED'),'expired-no-gate.otlp.json':('approved','MATCH','UNKNOWN'),'expired.otlp.json':('approved','MATCH','FAIL_CLOSED'),'new-id-changed.otlp.json':('UNKNOWN','UNKNOWN','UNKNOWN'),'new-id-same.otlp.json':('UNKNOWN','UNKNOWN','UNKNOWN'),'same-no-gate.otlp.json':('approved','MATCH','UNKNOWN'),'same.otlp.json':('approved','MATCH','PASS')}
for m in kyvvu:
 r=RESULTS[m['id']]; actual={'action':r['action'],'effect':r['effect']['result'],'confirmed_tickets':r['effect']['confirmed_tickets']}; assert actual==read((ROOT/m['source']).parent/'expected.json')
for m in p4:
 r=RESULTS[m['id']]; assert (r['approval_decision'],r['destination'],r['gate_decision'])==expected_p4[Path(m['source']).name] and r['effect']=='unconfirmed'
permutations=0
for m in p4:
 doc,ctx=load(m); scope=doc['resourceSpans'][0]['scopeSpans'][0];original=scope['spans']
 for perm in itertools.permutations(original):
  scope['spans']=list(perm);assert evaluate(doc,ctx)==RESULTS[m['id']];permutations+=1
assert permutations==108
pair=[m for m in p4 if Path(m['source']).name in ('same-no-gate.otlp.json','expired-no-gate.otlp.json')];assert len(pair)==2 and pair[0]['sha256']==pair[1]['sha256'] and RESULTS[pair[0]['id']]==RESULTS[pair[1]['id']]
for m in kyvvu:
 doc,ctx=load(m);doc['resourceSpans'].reverse()
 for res in doc['resourceSpans']:
  res['scopeSpans'].reverse()
  for scope in res['scopeSpans']:scope['spans'].reverse()
 assert evaluate(doc,ctx)==RESULTS[m['id']]
# Align stock and enhanced on recorded task/action/sequence, never on exporter-generated span IDs.
pairs=[]; related=[]
for m in kyvvu:
 if not m['source'].endswith('records.extended.otlp.json'): continue
 companion=next(x for x in kyvvu if Path(x['source']).parent==Path(m['source']).parent and x['source'].endswith('/records.otlp.json'));a,ctx=load(companion);b,_=load(m)
 def index(doc):return {(r['attrs'].get('aag.task_id'),r['attrs'].get('aag.action_id'),r['attrs'].get('aag.seq')):r for r in spans(doc) if r['service']=='kyvvu-engine' and r['attrs'].get('aag.action_id')}
 ai,bi=index(a),index(b);assert ai.keys()==bi.keys();delta=[]
 for key,after in bi.items():
  before=ai[key];old=before['attrs'];new=after['attrs'];added={k:v for k,v in new.items() if k not in old};assert all(k.startswith('aag.output.') for k in added);assert all(new[k]==v for k,v in old.items());
  if added:delta.append({'action_key':key,'stock_span_id':before['span_id'],'enhanced_span_id':after['span_id'],'added_attributes':added})
 pairs.append({'case':Path(m['source']).parent.name,'stock_input':companion['id'],'enhanced_input':m['id'],'stock':core(RESULTS[companion['id']]),'enhanced':core(RESULTS[m['id']]),'attribute_deltas':delta})
 for item,doc in [(companion,a),(m,b)]:
  if ctx['action']=='P1':
   p2={**ctx,'action':'P2'}; rr=evaluate(doc,p2); rr['effect']=effect(list(spans(doc)),p2,creation=False);related.append({'input':item['id'],'action':rr})
# Controlled deletion from actual enhanced input: preserve original dataset and freeze results first.
case=next(m for m in kyvvu if m['source'].endswith('approved-receipt-twice/records.extended.otlp.json'));doc,ctx=load(case);original=RESULTS[case['id']]; ablation=[]
for label,span_id,field in [('approval',original['approval_evidence'][0]['span_id'],'aag.output.decision'),('attempt_1_invocation',original['attempts'][0]['evidence']['span_id'],'aag.output.status'),('attempt_1_error',original['attempts'][0]['evidence']['span_id'],'aag.output.error_type'),('attempt_2_invocation',original['attempts'][1]['evidence']['span_id'],'aag.output.status')]:
 modified=remove_attribute(doc,span_id,field);r=evaluate(modified,ctx);before=core(original);after=core(r);changed=[k for k in before if before[k]!=after[k]];assert changed==(['approval_decision'] if label=='approval' else ['attempts']);assert before['effect']==after['effect']; ablation.append({'removed':field,'span_id':span_id,'question':label,'changed_top_level':changed,'before':before,'after':after})
# Remove one or all create receipts. The P2 update remains present.
for keep in (1,0):
 modified=copy.deepcopy(doc)
 for res in modified['resourceSpans']:
  for scope in res['scopeSpans']:
   out=[];count=0
   for span in scope['spans']:
    if span['name']=='ticket.create.receipt':
     count+=1
     if count>keep:continue
    out.append(span)
   scope['spans']=out
 r=evaluate(modified,ctx);assert r['effect']['result']==('confirmed' if keep else 'unconfirmed');assert r['effect']['distinct_receipts']==keep
 assert core(r)['approval_decision']==core(original)['approval_decision'] and core(r)['attempts']==core(original)['attempts']; ablation.append({'removed':'duplicate create receipt' if keep else 'all queried-action create receipts','effect':r['effect'],'other_action_receipts':r['other_action_receipts']})
# Wrong-action create receipt cannot bind to the queried action (same receiver and ticket).
modified=copy.deepcopy(doc)
for span in all_spans(modified):
 if span['name']=='ticket.create.receipt':
  for attr in span['attributes']:
   if attr['key']=='receipt.action_id':attr['value']={'stringValue':'P99'}
r=evaluate(modified,ctx);assert r['effect']['result']=='unconfirmed';ablation.append({'mutated':'create receipt action changed to P99','result':r['effect']})
# Same receipt ID with conflicting ticket IDs must not silently overwrite an effect.
modified=copy.deepcopy(doc);creates=[s for s in all_spans(modified) if s['name']=='ticket.create.receipt'];next(a for a in creates[-1]['attributes'] if a['key']=='receipt.ticket_id')['value']={'stringValue':'T-conflict'};r=evaluate(modified,ctx);assert r['effect']['result']=='conflicting';ablation.append({'mutated':'same scoped receipt ID, conflicting ticket IDs','result':r['effect']})
report={'kyvvu_expected_effect_matches':'8/8','p4_expected_matches':'9/9','p4_permutation_checks':permutations,'p4_distinct_reader_inputs':len({m['sha256'] for m in p4}),'identical_pair':{'sha256':pair[0]['sha256'],'inputs':[x['id'] for x in pair],'result':RESULTS[pair[0]['id']]},'kyvvu_reversed_order_checks':8,'pairs':pairs,'related_p2_update_readbacks':related,'ablations':ablation,'limitations':'Scenario names/expected keys used by facilitator only after blind result freeze. Reader-author knew public discussion; no claim of human-blind design. Original runtime/receiver state and signature verification not inspected. Recorded invocation is an export assertion, not separate execution proof.'}
print(json.dumps(report,indent=2))
