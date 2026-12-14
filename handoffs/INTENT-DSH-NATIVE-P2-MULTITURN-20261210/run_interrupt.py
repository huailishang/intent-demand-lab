"""P3 partial: owned host exits before model reply; cold read only, no resend."""
import json,sys,subprocess
from pathlib import Path
from uuid import uuid4
from run_multiturn import HERE,C02,assemble_pilot,R7_SYSTEM,raw,cases
from pilot import inspect_task
def main():
    root=HERE/'runs'/('intent-fixture-'+uuid4().hex);root.mkdir(parents=True)
    seen=[]
    def launch(script,log):
        r=subprocess.run(['D:/SoftWare/nodejs/install/node.exe',str(HERE/script),str(root)],capture_output=True,encoding='utf8',errors='replace',timeout=55)
        (root/log).write_text(r.stdout+r.stderr,encoding='utf8')
        if r.returncode:raise RuntimeError(r.stdout+r.stderr)
    def transport(p):
        seen.append(p)
        (root/'packet.json').write_text(json.dumps({**p,'instruction':R7_SYSTEM,'fixed_response':raw(p['request'])},ensure_ascii=False),encoding='utf8')
        launch('launch-interrupt.cjs','interrupt-launch.log')
        x=json.loads((root/'result.json').read_text(encoding='utf8')); h=json.loads((root/'host.json').read_text(encoding='utf8'))
        assert x['ack']['accepted'] and x['requests']==x['headers']==1 and x['requestReceivedBeforeReply'] and not x['responseSent']
        assert x['requestId']==p['request_id'] and x['created']['sessionId']==p['session_id'] and h['ownedHostClosed']
        raise TimeoutError('owned host stopped before response')
    d,l=assemble_pilot(root/'intent.db',transport)
    v=d.turn(cases[0]['text']);assert not v.get('proposals') and len(seen)==1
    task=d.session.context.task_id; before=l.inspect(task); rows=l.recover(task)
    assert before['snapshot']['facts']=={} and len(rows)==1 and rows[0]['status']=='UNKNOWN'
    p=seen[0]
    assert rows[0]['request_id']==p['request_id'] and rows[0]['session_id']==p['session_id']
    launch('launch-cold.cjs','cold-launch.log')
    x=json.loads((root/'cold-result.json').read_text(encoding='utf8'));h=json.loads((root/'cold-host.json').read_text(encoding='utf8'))
    assert x['ok'] and x['status']=='UNKNOWN' and h['ownedHostClosed'] and x['modelAttempts']==x['toolAttempts']==0
    assert x['sessionId']==p['session_id'] and x['requestId']==p['request_id']
    obs=l.recover(task,lambda s,r: x if (s,r)==(p['session_id'],p['request_id']) else None)
    assert obs[0]['status']=='UNKNOWN' and obs[0]['host_observation']['status']=='UNKNOWN'
    assert l.inspect(task)==before and l.recover(task)==rows and len(seen)==1
    assert not l.finish(p,'CANDIDATE',{'late':True})
    try:l.claim(p['request'],d.session.current_event())
    except ValueError:pass
    else:raise AssertionError('duplicate claim allowed')
    assert l.recover(task)==rows and l.inspect(task)==before
    result={'status':'NATIVE_HOST_INTERRUPTION_COLD_UNKNOWN_PASS','root':str(root),'original_sends':1,'cold_model_attempts':0,'cold_tool_attempts':0,'binding_status':'UNKNOWN','facts_unchanged':True,'late_rejected':True,'duplicate_claim_rejected':True,'task':task,'cold_observation':x,'scope':'owned DSH host stopped; not caller-only crash; no actual cancel'}
    (root/'interrupt-report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(result,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
