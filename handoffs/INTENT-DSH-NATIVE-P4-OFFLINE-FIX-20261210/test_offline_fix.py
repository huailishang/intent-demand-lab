import json,unittest,tempfile,sys
from pathlib import Path
from review_pilot import assemble_review_pilot,render_review
from semantic_review import validate_candidate,evidence_issue
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'INTENT-DSH-NATIVE-P4-REAL-MULTITURN-20261210'/'evidence'
def response(req,items,intent=None):
    r={**{k:req[k] for k in ('task_id','revision','turn')},'units':[{'quote':q,'status':'understood','candidates':[{'field':f,'value':v}]} for q,f,v in items]}
    if intent is not None:r['intent']=intent
    return json.dumps(r,ensure_ascii=False)
def receipt(p,text):
    return {**{k:p[k] for k in ('subject','goal','session_id','request_id','request_digest','observed_event')},'status':'COMPLETED','tool_calls':0,'text':text}
def command(v,votes=None):
    x=v['fact_review'];return '核对 '+x['token']+' '+' '.join(str(i['id'])+'='+((votes or {}).get(i['id'],'对')) for i in x['items'])
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def assemble(self,items):
        return assemble_review_pilot(self.root/'db.sqlite',lambda p:receipt(p,response(p['request'],items)))
    def test_recorded_all_ten(self):
        observed=[]
        for p in OLD.glob('*native-observations.json'):
            observed.extend(json.loads(p.read_text(encoding='utf8')))
        self.assertEqual(sorted(x['slot'] for x in observed),list(range(1,11)))
        accepted=[];rejected=[]
        for x in sorted(observed,key=lambda x:x['slot']):
            with self.subTest(slot=x['slot']):
                try:validate_candidate(x['request'],x['result']['answer']);accepted.append(x['slot'])
                except ValueError:rejected.append(x['slot'])
        self.assertEqual(rejected,[3,5,6,9]);self.assertEqual(accepted,[1,2,4,7,8,10])
    def test_known_slot9_not_committed(self):
        x=next(x for p in OLD.glob('*native-observations.json') for x in json.loads(p.read_text(encoding='utf8')) if x['slot']==9)
        def transport(p):
            a=json.loads(x['result']['answer']);a.update({k:p['request'][k] for k in ('task_id','revision','turn')})
            return receipt(p,json.dumps(a,ensure_ascii=False))
        d,l=assemble_review_pilot(self.root/'db.sqlite',transport)
        v=d.turn(x['request']['text']);self.assertFalse(v.get('proposals'))
        self.assertEqual(l.recover(d.session.context.task_id)[0]['status'],'REJECTED')
        self.assertEqual(l.inspect(d.session.context.task_id)['snapshot']['facts'],{})
        self.assertNotIn('fact_review',v)
    def test_review_all_then_commit(self):
        d,l=self.assemble([('家中扫描仪能用','existing_scanner_available',True),('接收方接受扫描件','existing_scanner_accepted',True)])
        v=d.turn('家中扫描仪能用，接收方接受扫描件')
        self.assertEqual(len(v['fact_review']['items']),2)
        self.assertIn('对/错/待核',render_review(v));self.assertIn('依据：',render_review(v))
        with self.assertRaises(ValueError):d.turn('确认')
        with self.assertRaises(ValueError):d.turn('核对 '+v['fact_review']['token']+' 1=对')
        self.assertEqual(l.inspect(d.session.context.task_id)['snapshot']['facts'],{})
        v2=d.turn('刷新');self.assertEqual(v2['fact_review']['token'],v['fact_review']['token'])
        d.turn(command(v2))
        self.assertEqual(l.inspect(d.session.context.task_id)['snapshot']['facts'],{'existing_scanner_available':True,'existing_scanner_accepted':True})
        with self.assertRaises(ValueError):d.turn(command(v2))
    def test_review_reject_or_unknown_no_partial(self):
        for vote in ('错','待核'):
            with self.subTest(vote=vote):
                d,l=self.assemble([('家中扫描仪能用','existing_scanner_available',True),('接收方接受扫描件','existing_scanner_accepted',True)])
                v=d.turn('家中扫描仪能用，接收方接受扫描件')
                after=d.turn(command(v,{2:vote}))
                self.assertFalse(after.get('proposals'));self.assertIn('unparsed',after['unknown'])
                self.assertEqual(l.inspect(d.session.context.task_id)['snapshot']['facts'],{})
                self.assertFalse(after.get('first'))
                with self.assertRaises(ValueError):d.turn(command(v))
    def test_new_input_invalidates_review_token(self):
        d,l=self.assemble([('扫描仪坏了','existing_scanner_available',False)])
        v=d.turn('扫描仪坏了');v2=d.turn('扫描仪坏了')
        self.assertNotEqual(v['fact_review']['token'],v2['fact_review']['token'])
        with self.assertRaises(ValueError):d.turn(command(v))
        self.assertEqual(l.inspect(d.session.context.task_id)['snapshot']['facts'],{})
    def test_new_positive_negative_ambiguous(self):
        cases=[
          ('隔壁图文店确认能扫成PDF','store_service_confirmed',True,None,True),
          ('打印店回复不能提供扫描服务','store_service_confirmed',False,None,True),
          ('老师明确拒绝手机拍摄文件','phone_capture_accepted',False,None,True),
          ('单位接受扫描设备输出','existing_scanner_accepted',True,None,True),
          ('扫描仪故障无法使用','existing_scanner_available',False,None,True),
          ('对方不认扫描件','existing_scanner_accepted',False,None,True),
          ('对方认可扫描件','store_service_confirmed',True,None,False),
          ('扫描设备正常可用','existing_scanner_accepted',True,None,False),
          ('我有手机','phone_capture_accepted',True,None,False),
          ('接收方接受手机文件','existing_scanner_accepted',True,None,False),
          ('门店离家很近','store_service_confirmed',True,None,False),
          ('可以','store_service_confirmed',True,None,False),
          ('可以','store_service_confirmed',True,'store_service_confirmed',True),
          ('不行','phone_capture_accepted',False,'phone_capture_accepted',True),
          ('可以','existing_scanner_accepted',True,'phone_capture_accepted',False),
          ('不行','existing_scanner_accepted',True,'existing_scanner_accepted',False),
          ('没有','existing_scanner_available',None,None,True),
        ]
        for q,f,v,question,ok in cases:
            with self.subTest(q=q,field=f,question=question):
                self.assertEqual(evidence_issue({'question':question},f,v,q) is None,ok)
if __name__=='__main__':unittest.main(verbosity=2)
