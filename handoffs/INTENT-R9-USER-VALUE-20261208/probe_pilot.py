"""Scripted process smoke only, not user evidence."""
import json,subprocess,sys
from pathlib import Path
from uuid import uuid4
P=Path(__file__).resolve().parent
OUT=P/'evidence'/('smoke-'+uuid4().hex[:8]);OUT.mkdir()
def run(name,mode,kind,inputs,order='first'):
    dest=OUT/name
    cmd=[sys.executable,'-B','-X','utf8',str(P/'pilot.py'),'--mode',mode,'--kind',kind,'--pair','synthetic-'+name,'--case','匿名合成任务','--order',order,'--out',str(dest)]
    r=subprocess.run(cmd,input='\n'.join(inputs)+'\n',capture_output=True,text=True,encoding='utf8',timeout=90)
    (OUT/(name+'.stdout')).write_text(r.stdout,encoding='utf8')
    (OUT/(name+'.stderr')).write_text(r.stderr,encoding='utf8')
    assert r.returncode==0,(name,r.returncode,r.stderr[-1000:])
    return [json.loads(x) for x in (dest/'trial.jsonl').read_text(encoding='utf8').splitlines()] if dest.exists() else []
blank=['']*8
a=run('self','joint','synthetic',['交电子文件，只有这一次，手边有手机，对方接受手机采集','确认','优先 现有工具','选择 手机','退出',*blank])
s=a[-2]['state'];assert s['route']=='self_service' and not s['shopping']['active'] and not s['event'].get('draft'),s
b=run('research-revise','joint','synthetic',['长期扫描纸质材料，纸件不能外带，预算优先','确认','需求 长期','优先 预算','选择 研究设备','购物答复 打印机','购物答复 在家扫描和打印纸质材料','演示结果','研究约束冲突','保持原要求','家里有扫描仪，接受扫描仪输出，不研究设备','确认','优先 现有工具','选择 扫描仪','退出',*blank])
turns=[x['state'] for x in b if x['type']=='turn']
assert any(x['shopping']['active'] and x['shopping']['field']=='category' for x in turns),turns
assert any(x['shopping']['research_result'] for x in turns)
assert any(x['research_feedback'] for x in turns)
s=b[-2]['state'];assert s['route']=='self_service' and not s['shopping']['active'] and s['facts']['existing_scanner_available'],s
assert len({x['task_id'] for x in turns})==1
assert all(not any((x['shopping']['safe'] or {}).values()) for x in turns)
e=run('professional','joint','synthetic',['长期扫描纸质材料，纸件不能外带，预算优先','确认','需求 长期','优先 预算','选择 研究设备','购物答复 打印机','购物答复 在家扫描和打印纸质材料','购物答复 是','购物答复 否','购物答复 中国大陆','购物答复 0-50','查看研究证据','撤回','退出',*blank])
views=[x['state'] for x in e if x['type']=='view_research'];assert len(views)==1 and views[0]['shopping']['facts'] and views[0]['shopping']['public_decision'];assert not any(views[0]['shopping']['safe'].values());assert not e[-2]['state']['shopping']['active'];assert 'HP M232dw' in (OUT/'professional.stdout').read_text(encoding='utf8');assert '非实时核验' in (OUT/'professional.stdout').read_text(encoding='utf8')
c=run('manual','manual','synthetic',['',*blank],order='second')
assert c[-1]['self_report']['decision'] is None and c[0]['kind']=='synthetic'
assert run('decline','joint','participant',['不同意'])==[]
summary={'self_service':'PASS','research_feedback_revision':'PASS','professional_evidence_view_and_withdraw':'PASS','manual_record_schema':'PASS','consent_decline_no_files':'PASS','real_user_count':0,'api_calls':0,'cost':0,'output':str(OUT)}
(OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(summary,ensure_ascii=False))
