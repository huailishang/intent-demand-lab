"""Actual native host stays alive while independent business caller exits or revokes.
Supervisor owns the host launcher; no detached process or real model."""
import json,os,sys,subprocess,time
from pathlib import Path
from uuid import uuid4
HERE=Path(__file__).resolve().parent
P2=HERE.parent/'INTENT-DSH-NATIVE-P2-MULTITURN-20261210'
sys.path.insert(0,str(P2))
from run_multiturn import assemble_pilot,R7_SYSTEM,raw,cases
from pilot import Correlation,Authority
NODE='D:/SoftWare/nodejs/install/node.exe'
def put(path,obj):
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')
    os.replace(tmp,path)
def read(path):return json.loads(path.read_text(encoding='utf8'))
def waitfile(path,process,seconds=15):
    until=time.monotonic()+seconds
    while not path.exists() and process.poll() is None and time.monotonic()<until:time.sleep(.03)
    assert path.exists(),str(path)
    return read(path)
def receipt(p,x):
    assert x['ok'] and x['requestId']==p['request_id'] and x['created']['sessionId']==p['session_id']
    assert x['requests']==x['headers']==1 and x['toolAttempts']==0 and x['answer']==raw(p['request'])
    return {**{k:p[k] for k in ('subject','goal','session_id','request_id','request_digest','observed_event')},'status':'COMPLETED','tool_calls':0,'text':x['answer']}
def caller(root):
    def transport(p):
        put(root/'packet.json',{**p,'instruction':R7_SYSTEM,'fixed_response':raw(p['request'])})
        end=time.monotonic()+45
        while time.monotonic()<end:
            if (root/'exit-caller.json').exists():os._exit(91)
            if (root/'result.json').exists():return receipt(p,read(root/'result.json'))
            time.sleep(.03)
        raise TimeoutError
    d,l=assemble_pilot(root/'intent.db',transport)
    v=d.turn(cases[0]['text'])
    put(root/'caller-result.json',{'proposals':v.get('proposals',[]),'diagnostic':v.get('diagnostic'),'facts':l.inspect(d.session.context.task_id)['snapshot']['facts']})
def trial(mode):
    root=HERE/'runs'/('intent-fixture-'+uuid4().hex);root.mkdir(parents=True)
    with (root/'caller.log').open('w',encoding='utf8') as cl,(root/'launcher.log').open('w',encoding='utf8') as hl:
        c=subprocess.Popen([sys.executable,'-B','-X','utf8',str(__file__),'caller',str(root)],stdout=cl,stderr=subprocess.STDOUT)
        h=None
        try:
            p=waitfile(root/'packet.json',c);task=p['request']['task_id']
            h=subprocess.Popen([NODE,str(HERE/'launch-late.cjs'),str(root)],stdout=hl,stderr=subprocess.STDOUT)
            m=waitfile(root/'result.json.inflight',h)
            assert m=={'sessionId':p['session_id'],'requestId':p['request_id'],'requests':1,'headers':1}
            l=Correlation(Authority(root/'intent.db'));before=l.inspect(task);rows=l.recover(task)
            assert len(rows)==1 and rows[0]['status']=='DISPATCHING' and before['snapshot']['facts']=={}
            assert h.poll() is None and c.poll() is None and not (root/'result.json').exists()
            if mode=='caller_exit':
                put(root/'exit-caller.json',{'stop':True})
                assert c.wait(timeout=5)==91 and h.poll() is None
                observed=l.recover_cold(task,p['logical'],lambda row:c.returncode==91 and row==rows[0])
                assert observed['status']=='UNKNOWN';status='UNKNOWN'
            else:
                assert l.revoke(task,p['logical']);status='CANCELLED'
                assert c.poll() is None
            assert l.recover(task)[0]['status']==status and h.poll() is None and not (root/'result.json').exists()
            put(root/'result.json.release',{'sessionId':p['session_id'],'requestId':p['request_id'],'status':status})
            assert h.wait(timeout=45)==0
            x=read(root/'result.json');host=read(root/'host.json');r=receipt(p,x)
            assert host['ownedHostClosed'] and x['releaseStatus']==status
            if mode=='caller_exit':
                assert not l.finish(p,'CANDIDATE',r)
            else:
                assert c.wait(timeout=10)==0
                cv=read(root/'caller-result.json');assert cv['proposals']==[] and cv['facts']=={}
                assert not l.finish(p,'CANDIDATE',r)
            assert l.recover(task)[0]['status']==status and l.inspect(task)==before
            try:l.claim(p['request'],l.a.current_event(task) if hasattr(l.a,'current_event') else before['event'])
            except ValueError:pass
            else:raise AssertionError('duplicate admitted')
            report={'status':'PASS','mode':mode,'root':str(root),'caller_exit':c.returncode,'host_alive_before_release':True,'original_sends':1,'business_status':status,'actual_late_reply_rejected':True,'facts_unchanged':True,'native_result':x,'host':host}
            put(root/'race-report.json',report)
            print(json.dumps({k:v for k,v in report.items() if k not in ('native_result','host')},ensure_ascii=False),flush=True)
        finally:
            if c.poll() is None:
                put(root/'exit-caller.json',{'stop':True})
                try:c.wait(timeout=5)
                except subprocess.TimeoutExpired:c.kill();c.wait()
            if h is not None and h.poll() is None:
                h.wait(timeout=45)
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='caller':caller(Path(sys.argv[2]))
    else:
        for mode in ('caller_exit','revoke'):trial(mode)
