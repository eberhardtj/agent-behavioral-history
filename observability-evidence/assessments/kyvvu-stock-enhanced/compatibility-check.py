"""Run only inspected pure functions from pinned source; no module imports or provider calls."""
import ast
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def load_functions(source, names, context=None):
    tree=ast.parse(source.read_text())
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes}==set(names)
    namespace={} if context is None else context
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source.name),'exec'),namespace)
    return namespace


# Source inspection: these three functions decode OTLP and perform an in-memory receipt join.
original=load_functions(HERE/'kit-run.py',('_value','spans','reference'))
adapted=load_functions(HERE/'kyvvu-check.py',('any_value',))['any_value']
old=original['_value']


def minimal(attr):
    v=attr['value']
    for kind in ('stringValue','boolValue'):
        if kind in v:
            return v[kind]
    if 'intValue' in v:
        return int(v['intValue'])
    if 'doubleValue' in v:
        return v['doubleValue']
    if 'arrayValue' in v:
        return [minimal({'value':item}) for item in v['arrayValue'].get('values',[])]
    raise ValueError(f'unsupported attribute value {v!r}')


scalars=[{'stringValue':'reference'},{'stringValue':''},{'boolValue':False},{'boolValue':True},{'intValue':'0'},{'intValue':'42'},{'intValue':-3}]
for v in scalars:
    a={'value':v};assert old(a)==adapted(a)==minimal(a);assert type(old(a)) is type(adapted(a)) is type(minimal(a))
extended=[{'doubleValue':0.321},{'arrayValue':{'values':[]}},{'arrayValue':{'values':[{'intValue':'2'},{'doubleValue':0.5},{'arrayValue':{'values':[{'boolValue':False}]}}]}}]
for v in extended:
    a={'value':v}
    try:old(a)
    except ValueError:pass
    else:raise AssertionError('original unexpectedly accepted extended value')
    assert adapted(a)==minimal(a)
for v in ({},{'unknownValue':'x'},{'kvlistValue':{'values':[]}}):
    for decoder in (old,minimal):
        try:decoder({'value':v})
        except ValueError:pass
        else:raise AssertionError('unsupported value must fail')
    # MKaptein's fallback returns the first value, even if unsupported or empty.
    assert adapted({'value':v})==next(iter(v.values()),None)

results=[]
for f in sorted((HERE/'inputs').glob('input-*.json')):
    if '.context.' in f.name:continue
    export=json.loads(f.read_text()); context=json.loads(f.with_name(f.stem+'.context.json').read_text())['evaluation_context']
    original['_value']=old
    try:original['reference'](export,context,None,('effect_correlation',))
    except ValueError as e:problem=str(e).split('unsupported attribute value ',1)[0] or 'unsupported attribute value'
    else:raise AssertionError('expected unsupported OTLP type')
    original['_value']=adapted; a=original['reference'](export,context,None,('effect_correlation',))
    original['_value']=minimal; b=original['reference'](export,context,None,('effect_correlation',));assert a==b
    results.append({'input':f.stem,'original':'FAILED_UNSUPPORTED_ATTRIBUTE_TYPE','adapted':a,'minimal':b,'same_effect_semantics':True})
assert len(results)==8
print(json.dumps({'scalar_controls':len(scalars),'array_double_controls':len(extended),'unsupported_controls':3,'original_failed_exports':8,'adapted_and_minimal_match':8,'results':results,'scope':'Inspected pure helper, spans and reference functions executed only in isolated temporary directory on anonymous telemetry. Effect correlation only, no signature verification.'},indent=2))
