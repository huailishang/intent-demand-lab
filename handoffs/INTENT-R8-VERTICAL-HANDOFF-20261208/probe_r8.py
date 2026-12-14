"""R8 development evidence, subprocess consumer, synthetic only, no external actions."""
import json,sys,subprocess,tempfile,sqlite3,os,shutil,importlib.util
from pathlib import Path
from dataclasses import replace
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from intent_demand.vertical import Authority,Consumer,assemble
from intent_demand.context import TaskContext
from intent_demand.dialogue import Dialogue
from intent_demand.service import user_view

def emit(label,value):print(json.dumps({'check':label,'evidence':value},ensure_ascii=False,default=str),flush=True)
def deny(fn):
    try:fn()
    except (ValueError,PermissionError,sqlite3.Error) as e:return str(e)
    raise AssertionError('expected rejection')

def worker():
    p,task,op=sys.argv[2:5]; payload=json.loads(sys.argv[5]);c=Consumer(Authority(p),task,trusted=True)
    try:
        if op=='view':result=c.view()
        elif op=='receive':result=c.receive(payload)
        elif op=='answer':result=c.answer(payload)
        elif op=='category':result=c.change_category(payload)
        elif op=='result':result=c.receive_result(payload)
        elif op=='abort':result=c.receive_result(payload,abort=True)
        elif op=='select':result=c.select_result(payload,explicit=True)
        elif op=='feedback':result=c.feedback(payload['reason'],binding=payload['binding'])
        else:raise AssertionError(op)
        print(json.dumps({'ok':True,'result':result},ensure_ascii=False,default=str))
    except (ValueError,PermissionError,sqlite3.Error) as e:print(json.dumps({'ok':False,'error':str(e)},ensure_ascii=False))

def payment(selected):
    from datetime import datetime,timedelta,timezone
    from decimal import Decimal
    root=ROOT.parent/'agentic-payment-trust-lab'; p=root/'docs/05_任务交接/H109_GENERIC_PAYMENT_HANDOFF_CONTRACT_V1/handoff.py'
    with tempfile.TemporaryDirectory(prefix='r8-payment-') as tmp:
        base=Path(tmp);shutil.copytree(root/'src/agentic_payment_experiment',base/'agentic_payment_experiment',ignore=shutil.ignore_patterns('__pycache__'));shutil.copy2(p,base/'handoff.py');sys.path.insert(0,str(base))
        from agentic_payment_experiment import IntentMandate,Order,OrderItem,validate_request
        from agentic_payment_experiment.trusted_execution import create_confirmation_record
        spec=importlib.util.spec_from_file_location('r8_h109',base/'handoff.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        now=datetime(2026,11,28,12,0,tzinfo=timezone(timedelta(hours=8))); snapshots={};calls=[]
        def validate(*a,**kw):calls.append('native_pure_validation');return validate_request(*a,**kw)
        receiver=m.HandoffReceiver(snapshots.get,lambda:now,validate)
        task,rev,generation,selection_id,epoch=selected['binding'];payload={'schema_version':'1','intent_id':task,'intent_version':generation,'source_ref':selection_id+':'+selected['result_id']+':'+str(epoch),'selection_state':'selected','selected_ref':selected['selected_ref']}
        first=receiver.submit('r8-local-shopping',payload);assert first['status']=='WAIT_ORDER';ident=first['handoff_id'];emit('D-submit',{'payload':payload,'receipt':first})
        # Independent synthetic order fixture: identity is fixed, not derived from supplied selected_ref.
        o=Order('r8-independent-order','v1','merchant-r8','merchant-r8',(OrderItem('synthetic-printer-A','synthetic printer A','printer',1,Decimal('480.00')),),Decimal('480.00'),'CNY',now+timedelta(minutes=30),'synthetic delivery','r8-independent-mandate',authority_version_ref='v1')
        mandate=IntentMandate('r8-independent-mandate','synthetic-user',Decimal('550.00'),frozenset({'merchant-r8'}),frozenset({'printer'}),now+timedelta(hours=1),max_count=1,confirmation_above=Decimal('500.00'),expected_agent_id='r8-agent',currency='CNY',authority_version='v1')
        conf=create_confirmation_record(confirmation_id='r8-independent-confirmation',authority_id=mandate.mandate_id,authority_version='v1',order=o,confirmed_at=now-timedelta(minutes=1),expires_at=now+timedelta(minutes=10))
        for i,order,grant,confirmation,status in [(1,o,None,None,'WAIT_AUTHORIZATION'),(2,o,mandate,None,'NEEDS_CONFIRMATION'),(3,o,mandate,conf,'VALIDATED'),(4,replace(o,order_version='v2'),mandate,conf,'NEEDS_CONFIRMATION')]:
            snapshots[ident]={'revision':i,'source_class':'synthetic','order':order,'mandate':grant,'confirmation':confirmation,'agent_id':'r8-agent'};r=receiver.assess(ident);assert r['status']==status,(status,r);emit('D-'+str(i),r)
        assert r['reason']=='ORDER_VERSION_CHANGED' and len(calls)==1;emit('D-effects',{'native_validation':len(calls),'orders_placed':0,'payment_actions':0,'external_calls':0})

def run():
    with tempfile.TemporaryDirectory(prefix='r8-local-') as tmp:
        path=str(Path(tmp)/'state.db');a=Authority(path);sf,ef=assemble(path);d=Dialogue(enable_shopping=True,session_factory=sf,entry_factory=ef)
        def turn(t):
            v=d.turn(t);emit('A2-dialogue',{'input':t,'state':v});return v
        for t in ('长期扫描纸质材料，纸件不能外带，预算优先','确认','需求 长期','优先 预算'):v=turn(t)
        assert d.session.active_draft is None;v=turn('选择 研究设备');event=d.session.current_event();task=event['task_id'];assert v['shopping']['active'] and v['shopping']['field']=='category';assert event['draft']['priority']=='budget' and event['draft']['unknowns']['budget'] is None and event['draft']['success_check'];assert 'statement' not in event['draft'];emit('B1-projection',event)
        def remote(op,payload=None,ok=True,task_id=task):
            r=subprocess.run([sys.executable,'-B','-X','utf8',str(Path(__file__).resolve()),'worker',path,task_id,op,json.dumps(payload,ensure_ascii=False)],capture_output=True,text=True,encoding='utf8',timeout=30);emit('process-'+op,{'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
            if op=='abort':assert r.returncode==91;return
            assert r.returncode==0,r.stderr;obj=json.loads(r.stdout);assert obj['ok']==ok,obj;return obj.get('result')
        first_receipt=v['shopping']['receipt'];assert remote('receive',event)==first_receipt;assert remote('receive',event)==first_receipt;remote('receive',event,False,'wrong-task');remote('receive',{**event,'scope':'payment'},False);remote('receive',{**event,'selection_id':None},False);emit('B2-unbound-caller',deny(lambda:Consumer(a,task)))
        assert remote('answer','打印机')['field']=='usage';v=remote('answer','在家扫描和打印纸质材料');assert v['confirmed']['category']=='printer';
        result={'binding':v['binding'],'research_id':v['research_id'],'result_id':'r8-result-1','synthetic_research':'本地合成具体商品，非真实商品证据','candidate_refs':['synthetic-printer-A']};
        remote('abort',result);assert remote('view')['research_result'] is None;result_receipt=remote('result',result);assert result_receipt['status']=='accepted';assert remote('result',result)==result_receipt;remote('result',{**result,'synthetic_research':'conflict'},False);assert remote('view')['research_result']==result
        with a.tx() as db:assert db.execute('SELECT count(*) FROM receipts WHERE key=?',('r8-result-1',)).fetchone()[0]==1
        selection=remote('select','synthetic-printer-A');assert selection['selected_ref']=='synthetic-printer-A';payment(selection)
        remote('category','手机');remote('result',result,False);assert remote('view')['research_result'] is None
        binding=remote('view')['binding'];report=remote('feedback',{'reason':'HARD_CONSTRAINT_CONFLICT','binding':binding});assert report['next_actor']=='user' and report['binding'][0]==task;assert remote('feedback',{'reason':'HARD_CONSTRAINT_CONFLICT','binding':binding})==report;assert not remote('view')['active'];remote('receive',event,False);turn('保持原要求')
        # Authoritative upstream correction and self-service; consumer is a fresh process for every request.
        for t in ('家里有扫描仪，接受扫描仪输出，不研究设备','确认','优先 现有工具','选择 扫描仪'):v=turn(t)
        assert v['route']=='self_service' and d.session.active_draft is None;assert remote('view')['active'] is False;remote('receive',event,False);remote('result',result,False)
        with a.tx() as db:
            current=a.current(db,task);assert current['route']=='self_service';emit('C1-authority',{'current':current,'historical_receipts':db.execute('SELECT count(*) FROM receipts').fetchone()[0]})
        # Separate hard budget and explicit withdrawal case, with no research before selection.
        s=a.session(TaskContext('hard-budget',1,'synthetic',household_scanning_recurs=True,budget='不超过800元'));c=s.compare('recurring');s.select(c,'device');e=Consumer(a,'hard-budget',trusted=True);e.receive(s.current_event());e.answer('打印机');emit('B2-hard-budget',deny(lambda:e.change_condition('budget_max_cny','900')));old=s.current_event();s.withdraw();assert not e.view()['active'];emit('C1-withdraw',deny(lambda:e.receive(old)))
        emit('summary',{'status':'PASS','mode':'offline structured/known rule, not auto model','external_calls':0,'payment_actions':0,'order_actions':0,'cost':0})
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='worker':worker()
    else:run()
