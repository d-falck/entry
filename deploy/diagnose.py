"""Read-only deployment checks. Never emit config, tokens, or private files."""
import json
from finish import APP, MACHINE, api

machine = api(f'/v1/apps/{APP}/machines/{MACHINE}')
config = machine.get('config',{})
print(json.dumps({'machine_state':machine.get('state'),
    'entrypoint':config.get('init',{}).get('exec',[''])[0],
    'has_data_mount':any(m.get('path')=='/data' for m in config.get('mounts',[])),
    'recent_event_types':[e.get('type') for e in machine.get('events',[])[:5]]}),flush=True)

code = """import json,os,http.client,subprocess
from pathlib import Path
values={name:Path(path).exists() for name,path in {
'runtime_python':'/data/runtime/bin/python','ring_session':'/data/ring-token.json',
'state_database':'/data/state.sqlite','bootstrap':'/opt/bootstrap.sh',
'app_source':'/app/ring-handler/server.py'}.items()}
try:
 c=http.client.HTTPConnection('127.0.0.1',8080,timeout=3);c.request('GET','/healthz');values['http_status']=c.getresponse().status
except Exception as error:values['http_error']=type(error).__name__
try:
 p=subprocess.run(['/data/runtime/bin/python','-c',\"print('ready')\"],capture_output=True,text=True,timeout=5)
 values['runtime_returncode']=p.returncode;values['runtime_prints_ready']=p.stdout.strip()=='ready'
 values['runtime_error_categories']=[x for x in ['Permission denied','No such file','shared libraries','ModuleNotFoundError','Fatal Python error','Traceback'] if x in p.stderr]
except Exception as error:values['runtime_error']=type(error).__name__
print(json.dumps(values))
"""
try:
    result = api(f'/v1/apps/{APP}/machines/{MACHINE}/exec',
        {'command':['/usr/local/bin/python','-c',code],'timeout':10})
    print('Inspection exit code:',result.get('exit_code'),flush=True)
    if result.get('exit_code') == 0:
        values=json.loads(result.get('stdout','{}'))
        print(json.dumps({k:values[k] for k in ['runtime_python','ring_session',
            'state_database','bootstrap','app_source','http_status','http_error',
            'runtime_returncode','runtime_prints_ready','runtime_error_categories','runtime_error'] if k in values}),flush=True)
    else:
        print('Inspection command did not start successfully; private output withheld.',flush=True)
except RuntimeError as error:
    print(str(error),flush=True)
