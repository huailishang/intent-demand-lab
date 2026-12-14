"""Bounded real DSH native role testing, same business state, one native Session per request."""
import json,sys,subprocess,datetime
from pathlib import Path
from uuid import uuid4
HERE=Path(__file__).resolve().parent
C02=HERE.parent/'INTENT-DSH-NATIVE-P0-C02-20261209'
sys.path.insert(0,str(C02))
from pilot import assemble_pilot,R7_SYSTEM
TEXTS=json.loads((HERE/'cases.json').read_text(encoding='utf8'))
GRANT=json.loads((HERE/'OWNER-GRANT.json').read_text(encoding='utf8'))
RUNS=HERE/'runs'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
def slots():
    existing=sorted(RUNS.glob('slot-*.json'))
    for i,p in enumerate(existing,1):
        x=read(p);assert p.name==f'slot-{i:02d}.json' and x['slot']==i and x['paidAllowed'] is False
    return len(existing)
def main(mode):
    assert datetime.datetime.now(datetime.timezone.utc).date().isoformat()==GRANT['date']
    assert GRANT['newMax']==10 and GRANT['paidAllowed'] is False
    root=RUNS/('business-'+mode+'-'+uuid4().hex);root.mkdir()
    observed=[];transcript=[];checks=[]
    def check(name,ok):
        checks.append({'check':name,'pass':bool(ok)})
        if not ok:raise AssertionError(name)
    def transport(p):
        slot=slots()+1;assert slot<=GRANT['newMax']
        assert p['request']['text'] in TEXTS
        run=RUNS/('intent-live-'+uuid4().hex);run.mkdir()
        save(run/'packet.json',{**p,'instruction':R7_SYSTEM,'slot':slot})
        record={'slot':slot,'run':str(run),'text':p['request']['text'],'request':p['request']}
        observed.append(record);save(root/'native-observations.json',observed)
        proc=subprocess.run(['D:/SoftWare/nodejs/install/node.exe',str(HERE/'launch-live-c04.cjs'),str(run)],capture_output=True,encoding='utf8',errors='replace',timeout=175)
        (run/'launcher.log').write_text(proc.stdout+proc.stderr,encoding='utf8')
        record['returncode']=proc.returncode
        for name in ('result','host'):
            if (run/(name+'.json')).exists():record[name]=read(run/(name+'.json'))
        save(root/'native-observations.json',observed)
        assert proc.returncode==0, 'native execution failed'
        x=record['result'];h=record['host']
        assert x['ok'] and h['ownedHostClosed'] and x['created']['sessionId']==p['session_id']
        assert x['requestId']==p['request_id'] and x['headers']==1 and x['toolAttempts']==0
        return {**{k:p[k] for k in ('subject','goal','session_id','request_id','request_digest','observed_event')},'status':'COMPLETED','tool_calls':0,'text':x['answer']}
    d,l=assemble_pilot(root/'intent.db',transport)
    def turn(t):
        v=d.turn(t)
        task=d.session.context.task_id
        entry={'input':t,'view':v,'persisted':l.inspect(task),'requests':l.recover(task)}
        transcript.append(entry);save(root/'transcript.json',transcript)
        print(json.dumps({'input':t,'domain':v.get('domain'),'route':v.get('route'),'facts':v.get('facts'),'proposals':v.get('proposals'),'questions':v.get('questions'),'diagnostic':v.get('diagnostic')},ensure_ascii=False),flush=True)
        return v
    def props(v):return {p['field']:p['value'] for p in v.get('proposals',[])}
    def facts(v):return v.get('facts',{})
    def candidate(v,expected):
        check('native receipt candidate',l.recover(d.session.context.task_id)[-1]['status']=='CANDIDATE')
        check('semantic fields '+str(expected),all(props(v).get(k)==val for k,val in expected.items()))
    status='FAIL';error=None
    try:
        if mode in ('smoke','multi','seeded'):
            if mode=='seeded':
                from intent_demand.model_bridge import decode
                cb=d.bound_model_understander;d.bound_model_understander=None
                def seed(req):
                    assert req['text']==TEXTS[0]
                    answer={**{k:req[k] for k in ('task_id','revision','turn')},'units':[{'quote':q,'status':'understood','candidates':[{'field':f,'value':val}]} for q,f,val in [('这几张纸得变成电子文件交给对方','delivery_required',True),('就这一回','household_scanning_recurs',False),('我手边有手机','phone_available',True)]]}
                    return decode(req,json.dumps(answer,ensure_ascii=False))
                d.chat_model_understander=seed
                v=turn(TEXTS[0]);check('local seed candidate',props(v).get('delivery_required') is True)
                v=turn('确认');check('local seed question',d.question_field=='phone_capture_accepted')
                d.chat_model_understander=None;d.bound_model_understander=cb
                check('seed did not consume model call',not observed)
            else:
                v=turn(TEXTS[0]);candidate(v,{'delivery_required':True,'household_scanning_recurs':False,'phone_available':True})
                check('no guessed acceptance',props(v).get('phone_capture_accepted') is None)
                check('no facts committed before confirmation',l.inspect(d.session.context.task_id)['snapshot']['facts']=={})
                v=turn('确认');check('clarification required',d.question_field=='phone_capture_accepted')
            if mode in ('multi','seeded'):
                v=turn(TEXTS[1]);candidate(v,{'phone_capture_accepted':True})
                check('confirmation still required','phone_capture_accepted' not in facts(v))
                v=turn('确认');check('phone acceptance confirmed',facts(v).get('phone_capture_accepted') is True)
                v=turn('选择 手机');check('initial phone self-service',v.get('route')=='self_service')
                v=turn(TEXTS[2]);candidate(v,{'phone_available':False,'papers_must_stay_home':True})
                check('old fact still pending confirmation',facts(v).get('phone_available') is True)
                v=turn('确认');check('phone invalidated',facts(v).get('phone_available') is False and 'phone' not in v.get('first',[]))
                v=turn(TEXTS[3]);candidate(v,{'existing_scanner_available':True,'existing_scanner_accepted':True,'research_declined':True})
                v=turn('确认');check('scanner confirmed',facts(v).get('existing_scanner_available') is True and facts(v).get('existing_scanner_accepted') is True)
                v=turn('优先 现有工具')
                v=turn(TEXTS[4]);check('natural language selection remains candidate',v.get('route')!='self_service' and (v.get('pending_action') or {}).get('key')=='existing_scanner')
                print('ACTION_VIEW',json.dumps(v,ensure_ascii=False),flush=True)
                v=turn('确认');check('natural language selection confirmed',v.get('route')=='self_service')
        elif mode=='other':
            v=turn(TEXTS[5]);check('non-document no invented facts',v.get('domain')=='other' and not v.get('proposals') and l.inspect(d.session.context.task_id)['snapshot']['facts']=={})
        elif mode=='unknown':
            v=turn(TEXTS[6]);candidate(v,{'household_scanning_recurs':True})
            check('unknown tools not guessed',not any(props(v).get(k) is True for k in ('phone_available','existing_scanner_available')))
            v=turn('确认');check('need clarification',bool(v.get('questions')))
        else:raise ValueError('unknown mode')
        status='PASS'
    except Exception as e:
        error=type(e).__name__+':'+str(e)[:250]
    report={'mode':mode,'status':status,'error':error,'root':str(root),'reserved_total_new':slots(),'native_attempts':len(observed),'checks':checks,'task':d.session.context.task_id,'ordinary_production_entry':False}
    save(root/'report.json',report);print(json.dumps(report,ensure_ascii=False),flush=True)
    return 0 if status=='PASS' else 1
if __name__=='__main__':sys.exit(main(sys.argv[1]))
