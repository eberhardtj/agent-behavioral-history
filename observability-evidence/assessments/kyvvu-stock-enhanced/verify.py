"""Reproduce the frozen anonymous reader outputs and post-freeze tests, offline."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(sys.argv[1]).resolve()
canonical=lambda value: hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
expected= json.loads((ROOT/'results-digests.json').read_text())
read=lambda path:json.loads(path.read_text())
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
for row in read(ROOT/'pinned-file-receipts.json'):
    assert sha(ROOT/row['file'])==row['sha256'],row['file']
    blob=(ROOT/row['file']).read_bytes();assert hashlib.sha1(f'blob {len(blob)}\0'.encode()+blob).hexdigest()==row['git_blob']
# The facilitator can see mapping and expected files. The reader receives only stdin telemetry and context.
with tempfile.TemporaryDirectory(prefix='aaif-82-repro-') as tmp:
    stage=Path(tmp); private=stage/'reader-only'; private.mkdir();shutil.copy2(ROOT/'reader.py',private/'reader.py')
    env={'PATH':'/usr/bin:/bin:/opt/homebrew/bin','HOME':str(private),'TMPDIR':str(private)}
    command=[sys.executable,'-I','-S','-B']; hashes=read(ROOT/'blind-results-freeze.json')['result_hashes']; count=0
    for row in read(ROOT/'facilitator-map.json'):
        ident=row['id'];f=ROOT/'blind-inputs'/(ident+'.json');assert sha(f)==row['sha256'];context=read(ROOT/'blind-inputs'/(ident+'.context.json'))
        payload=json.dumps({'export':read(f),**context}).encode();r=subprocess.run(command+['reader.py'],cwd=private,env=env,input=payload,capture_output=True,timeout=10);assert r.returncode==0,r.stderr.decode();assert hashlib.sha256(r.stdout).hexdigest()==hashes[ident+'.json'];(ROOT/'blind-results'/(ident+'.json')).write_bytes(r.stdout);count+=1
    assert count==17
    print('17/17 frozen reader results reproduced exactly')
    # Post-freeze evaluation uses only anonymous export data, the saved frozen outputs and expected answers.
    facilitator=stage/'facilitator';facilitator.mkdir();
    for name in ('reader.py','compare.py','facilitator-map.json','blind-results-freeze.json'):shutil.copy2(ROOT/name,facilitator/name)
    for name in ('blind-inputs','blind-results','pinned'):shutil.copytree(ROOT/name,facilitator/name)
    env={'PATH':'/usr/bin:/bin:/opt/homebrew/bin','HOME':str(facilitator),'TMPDIR':str(facilitator)}
    r=subprocess.run(command+['compare.py'],cwd=facilitator,env=env,capture_output=True,timeout=20);assert r.returncode==0,r.stderr.decode();assert canonical(json.loads(r.stdout))==expected['assessment-results.json']
    print('8/8 Kyvvu effects, 9/9 P4 rows, 108 P4 permutations, 8 reversed-order checks and 8 evidence ablations reproduced')
    # Inspectable source subset: the pinned helpers are selected by AST in compatibility-check.py.
    compat=stage/'compatibility';compat.mkdir();(compat/'inputs').mkdir();shutil.copy2(ROOT/'compatibility-check.py',compat/'compatibility-check.py');shutil.copy2(ROOT/'pinned/kit/run.py',compat/'kit-run.py');shutil.copy2(ROOT/'pinned/kyvvu/check.py',compat/'kyvvu-check.py')
    for row in read(ROOT/'facilitator-map.json'):
        if row['family']=='kyvvu':
            for ext in ('.json','.context.json'):shutil.copy2(ROOT/'blind-inputs'/(row['id']+ext),compat/'inputs'/(row['id']+ext))
    env={'PATH':'/usr/bin:/bin:/opt/homebrew/bin','HOME':str(compat),'TMPDIR':str(compat)}
    r=subprocess.run(command+['compatibility-check.py'],cwd=compat,env=env,capture_output=True,timeout=20);assert r.returncode==0,r.stderr.decode();assert canonical(json.loads(r.stdout))==expected['compatibility-results.json']
    print('8/8 reference reader compatibility comparisons reproduced, 7 scalar + 3 array/double + 3 unsupported controls')
