"""Actual host cancellation after business revocation. Synthetic fixture only."""
import json,subprocess,time
from uuid import uuid4
from run_multiturn import HERE,assemble_pilot,R7_SYSTEM,raw,cases
def main():
    root=HERE/'runs'/('intent-fixture-'+uuid4().hex);root.mkdir(parents=True)
    seen=[]
    def transport(p):
        seen.append(p);(root/'packet.json').write_text(json.dumps({**p,'instruction':R7_SYSTEM,'fixed_response':raw(p['request'])},ensure_ascii=False),encoding='utf8')
        with (root/'cancel-launch.log').open('w',encoding='utf8') as log:
            proc=subprocess.Popen(['D:/SoftWare/nodejs/install/node.exe',str(HERE/'launch-cancel.cjs'),str(root)],stdout=log,stderr=subprocess.STDOUT,encoding='utf8')
            # Launcher owns and closes host, including failure/timeout; no detached jobs.
            marker=root/'result.json.inflight';deadline=time.monotonic()+15
            while not marker.exists() and proc.poll() is None and time.monotonic()<deadline:time.sleep(.05)
            try:
                assert marker.exists()
                m=json.loads(marker.read_text(encoding='utf8'));assert m=={'sessionId':p['session_id'],'requestId':p['request_id'],'accepted':True,'requests':1,'headers':1}
                task=p['request']['task_id'];assert l.revoke(task,p['logical']);assert l.recover(task)[0]['status']=='CANCELLED'
                (root/'result.json.revoked').write_text(json.dumps({'sessionId':p['session_id'],'requestId':p['request_id'],'status':'CANCELLED'}),encoding='utf8')
            finally:
                proc.wait(timeout=55)
        assert proc.returncode==0
        raise TimeoutError('revoked and cancelled')
    d,l=assemble_pilot(root/'intent.db',transport)
    v=d.turn(cases[0]['text']);assert len(seen)==1 and not v.get('proposals')
    p=seen[0];task=p['request']['task_id'];rows=l.recover(task);state=l.inspect(task)
    x=json.loads((root/'result.json').read_text(encoding='utf8'));host=json.loads((root/'host.json').read_text(encoding='utf8'))
    assert x['ok'] and x['phase']=='cancelled' and host['ownedHostClosed']
    assert rows[0]['status']=='CANCELLED' and state['snapshot']['facts']=={}
    assert not l.finish(p,'CANDIDATE',{'late':True})
    assert l.recover(task)==rows and l.inspect(task)==state
    report={'status':'NATIVE_CANCEL_AFTER_REVOCATION_PASS','root':str(root),'task':task,'binding_status':'CANCELLED','native_result':x,'facts_unchanged':True,'late_rejected':True}
    (root/'cancel-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
