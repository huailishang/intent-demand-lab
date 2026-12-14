"""P2 synthetic fixed-response multi-turn: real native Session per semantic request."""
import sys,json,subprocess
from pathlib import Path
from uuid import uuid4
HERE=Path(__file__).resolve().parent
C02=HERE.parent/'INTENT-DSH-NATIVE-P0-C02-20261209'
sys.path.insert(0,str(C02))
from pilot import assemble_pilot,Authority,R7_SYSTEM,decode
from intent_demand.dialogue import Dialogue
R5=HERE.parent/'INTENT-R5-MODEL-UNDERSTANDING-20261205'
entries=json.loads((R5/'chat-model-candidates.json').read_text(encoding='utf8'))['entries']
cases=[x for x in entries if x['case']=='D2']+[x for x in entries if x['case']=='N3' and x['text'].startswith('手机被')]
scanner='家里有扫描仪，接受扫描仪输出，不研究设备'
cases.append({'text':scanner,'units':[{'quote':q,'status':'understood','candidates':[{'field':f,'value':True}]} for q,f in [('家里有扫描仪','existing_scanner_available'),('接受扫描仪输出','existing_scanner_accepted'),('不研究设备','research_declined')]]})
def raw(req):
    e=next(x for x in cases if x['text']==req['text'])
    if 'question' in e:assert req['question']==e['question'],req
    return json.dumps({**{k:req[k] for k in ('task_id','revision','turn')},'units':e['units']},ensure_ascii=False)
steps=[cases[0]['text'],'确认','可以','确认','选择 手机',cases[2]['text'],'确认',scanner,'确认','优先 现有工具','选择 扫描仪']
def main():
    dry='--dry' in sys.argv
    root=HERE/'runs'/('business-'+uuid4().hex); root.mkdir(parents=True)
    seen=[];transcript=[]
    def transport(p):
        seen.append(p); answer=raw(p['request'])
        if not dry:
            run=HERE/'runs'/('intent-fixture-'+uuid4().hex);run.mkdir()
            (run/'packet.json').write_text(json.dumps({**p,'instruction':R7_SYSTEM,'fixed_response':answer},ensure_ascii=False),encoding='utf8')
            proc=subprocess.run(['D:/SoftWare/nodejs/install/node.exe',str(HERE/'launch.cjs'),str(run)],capture_output=True,encoding='utf8',errors='replace',timeout=55)
            (run/'launcher.log').write_text(proc.stdout+proc.stderr,encoding='utf8')
            if proc.returncode:raise ValueError('native failure '+str(run))
            result=json.loads((run/'result.json').read_text(encoding='utf8'));host=json.loads((run/'host.json').read_text(encoding='utf8'))
            assert result['ok'] and host['ownedHostClosed'] and result['created']['sessionId']==p['session_id']
            assert result['requestId']==p['request_id'] and result['requests']==result['headers']==1
            assert result['tools']==result['agentTools']==[] and result['toolAttempts']==0 and result['answer']==answer
            (root/('native-'+str(len(seen))+'.json')).write_text(json.dumps({'run':str(run),'result':result,'host':host},ensure_ascii=False,indent=2),encoding='utf8')
        return {**{k:p[k] for k in ('subject','goal','session_id','request_id','request_digest','observed_event')},'status':'COMPLETED','tool_calls':0,'text':answer}
    d,l=assemble_pilot(root/'intent.db',transport)
    b=Dialogue(enable_shopping=False,chat_model_understander=lambda r:decode(r,raw(r)),session_factory=Authority(root/'baseline.db').session)
    try:
        for i,cmd in enumerate(steps):
            a=b.turn(cmd);v=d.turn(cmd)
            for k in ('facts','proposals','route','need','priority','research_declined','questions','first'):
                assert a.get(k)==v.get(k),(i,k,a.get(k),v.get(k))
            state=l.inspect(d.session.context.task_id)
            transcript.append({'input':cmd,'facts':v.get('facts'),'proposals':v.get('proposals'),'questions':v.get('questions'),'first':v.get('first'),'route':v.get('route'),'revision':state['event']['revision'],'generation':state['event']['generation'],'diagnostic':v.get('diagnostic')})
            print(i,cmd,v.get('route'),v.get('facts'),v.get('questions'),flush=True)
            if i==0:assert state['snapshot']['facts']=={} and v['proposals']
            if i==1:assert d.question_field=='phone_capture_accepted'
            if i==2:assert 'phone_capture_accepted' not in state['snapshot']['facts'] and v['proposals']
            if i==4:assert v['route']=='self_service'
            if i==5:assert state['snapshot']['facts']['phone_available'] is True and v['proposals']
            if i==6:assert v['facts']['phone_available'] is False and 'phone' not in v['first']
            if i==8:assert v['facts']['existing_scanner_available'] is True and v['facts']['existing_scanner_accepted'] is True
        assert v['route']=='self_service' and len(seen)==4
        assert len({p['request']['task_id'] for p in seen})==1 and len({p['session_id'] for p in seen})==4
        assert seen[1]['request']['question']=='phone_capture_accepted'
        assert seen[2]['request']['facts']['phone_available'] is True
        assert seen[3]['request']['facts']['phone_available'] is False
        task=d.session.context.task_id; rows=l.recover(task); assert len(rows)==4 and all(x['status']=='CANDIDATE' for x in rows)
        state=l.inspect(task)
        child=subprocess.run([sys.executable,'-B','-X','utf8',str(C02/'pilot.py'),'--vertical-db',str(root/'intent.db'),'--inspect-task',task],capture_output=True,encoding='utf8',timeout=15,check=True)
        obs=json.loads(child.stdout);assert obs['business']==state and obs['requests']==rows
        # Repeated read-only query does not dispatch or change business state.
        assert l.recover(task)==rows and l.inspect(task)==state and len(seen)==4
        report={'status':'DRY_PASS' if dry else 'NATIVE_MULTITURN_PASS','semantic_turns':4,'native_sessions':0 if dry else 4,'external_model_calls':0,'business_turns':len(steps),'same_business_task':True,'baseline_equivalent':True,'independent_readback':True,'task':task,'root':str(root),'transcript':transcript}
    except Exception as e:
        report={'status':'FAIL','error':repr(e),'root':str(root),'semantic_turns':len(seen),'transcript':transcript}
        (root/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
        raise
    (root/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k!='transcript'},ensure_ascii=False),flush=True)
if __name__=='__main__':main()
