"""R9 local trial adapter: reuse R8. No live source or model calls."""
import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from intent_demand.dialogue import Dialogue,LABELS,ROUTES
from intent_demand.service import menu,value
from intent_demand.vertical import assemble
SYNTHETIC={'演示结果','暂存演示结果','送达旧演示结果','研究无合格结果','研究约束冲突'}

def append(path,row):
    with path.open('a',encoding='utf8') as f:
        f.write(json.dumps(row,ensure_ascii=False,default=str)+'\n')

def snapshot(d,v):
    s=v.get('shopping') or {}
    return {'task_id':d.session.context.task_id,'event':d.session.current_event(),
            **{k:v.get(k) for k in ('facts','sources','need','priority','route','next_step','questions','unknown','proposals','pending_action','research_feedback','feedback_unavailable','stale_session')},
            'shopping':{k:s.get(k) for k in ('active','binding','confirmed','field','question','receipt','safe','research_result','facts','public_decision','result','choices')},
            'source_gate':'BLOCKED_LIVE_SOURCE','auto_model':'BLOCKED_AUTO_MODEL'}

def render(v):
    if v.get('stale_session'):return '旧窗口已失效，请退出。'
    s=v.get('shopping') or {}
    needs=[n['outcome'] for n in v.get('needs',[]) if n['key']==v.get('need')]
    lines=['—— 当前任务 ——','目标：'+('；'.join(needs) or v.get('goal_candidate') or v.get('original') or '请描述问题')]
    lines.append('已确认：'+('；'.join(LABELS.get(k,k)+'='+str(value(x)) for k,x in v.get('facts',{}).items()) or '暂无'))
    if v.get('priority'):lines.append('优先项：'+str(value(v['priority'])))
    if v.get('proposals'):lines.append('待本人确认：'+'；'.join(LABELS.get(p['field'],p['field'])+'='+str(value(p['value'])) for p in v['proposals']))
    if v.get('pending_action'):lines.append('待本人确认操作：'+v['pending_action']['quote'])
    if v.get('unknown'):lines.append('待核：'+'；'.join(LABELS.get(k,k)+':'+str(x) for k,x in v['unknown'].items()))
    if v.get('route'):lines.append('当前选择：'+ROUTES.get(v['route'],v['route'])+'；'+str(v.get('next_step') or ''))
    if v.get('research_feedback'):
        f=v['research_feedback'];lines.append('研究暂停：'+f['reason']+'；'+f['question'])
    elif v.get('feedback_unavailable'):lines.append('研究状态无法核实，已暂停。')
    elif s.get('active'):
        lines.append('购物已承接本次选择（隔离旧入口，非正式接入）。')
        from shopping_decision.chat_bridge import LABELS as SHOP_LABELS
        lines.append('专业已确认：'+('；'.join(SHOP_LABELS.get(k,k)+'='+str(value(x)) for k,x in (s.get('confirmed') or {}).items()) or '暂无'))
        if s.get('question'):lines.append(('当前专业问题：' if s.get('field') else '专业下一步：')+s['question'])
        if s.get('public_decision') and s.get('facts'):
            lines.append('已有本地资料支持部分维度，输入「查看研究证据」查看当前比较及来源（非实时核验）。')
        lines.append('商品原页、身份和实际报价尚未核验；不能给出购买结论。')
        if s.get('research_result'):lines.append('合成演示：'+s['research_result']['synthetic_research'])
    elif not v.get('proposals') and not v.get('pending_action'):
        if v.get('explanation'):lines.append(v['explanation'])
        for x in v.get('directions',[]):
            if v.get('route'):continue
            tag='不可选：' if x['status']=='conflict' else '待核：' if x['status']=='conditional' else '首选：' if x['key'] in v.get('first',[]) else '备选：'
            lines.append(tag+x['title']+'｜'+x['reason'])
        for q in v.get('questions',[])[:1]:lines.append('当前待核问题：'+q)
    return '\n'.join(lines)

def controls(d,v,synthetic):
    opts=[(l,c) for l,c in menu(d,v) if synthetic or c not in SYNTHETIC]
    shop=v.get('shopping') or {}
    if shop.get('active') and shop.get('result'):
        opts.insert(0,('查看当前专业研究与来源（非实时）','查看研究证据'))
    if shop.get('active') and not shop.get('field'):
        opts=[(l,c) for l,c in opts if c!='@shop_answer']
    return opts

def metrics():
    out={}
    for k,label in [('repeat_confirmations','重复确认次数'),('irrelevant_questions','无效追问次数'),('key_omissions','关键遗漏次数'),('rework','返工次数')]:
        while True:
            x=input(label+'（非负整数/留空）> ').strip()
            if not x:out[k]=None;break
            if x.isdecimal():out[k]=int(x);break
    for k,label in [('decision','最终决定'),('why','理由'),('remaining','还缺什么证据或下一步'),('help','哪一点有帮助/没有帮助')]:
        out[k]=input(label+'（留空允许）> ').strip() or None
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--mode',choices=['manual','joint'],required=True)
    p.add_argument('--kind',choices=['synthetic','participant'],required=True)
    p.add_argument('--pair',required=True)
    p.add_argument('--case',default=None,help='同一配对的匿名任务说明（真人必填）')
    p.add_argument('--order',choices=['first','second'],required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.kind=='participant':
        if not a.case or not a.case.strip():p.error('真人试点必须填写匿名任务说明 --case')
        print('仅匿名、非敏感文印描述；不上传、不查商品、不交易。输入、选择及自评保存到本地。')
        if input('同意本地记录并参与？输入“同意”继续> ').strip()!='同意':
            print('未同意，不创建记录。');return 0
    a.out.mkdir(parents=True,exist_ok=False);log=a.out/'trial.jsonl'
    append(log,{'type':'start','pair':a.pair,'case':a.case,'order':a.order,'mode':a.mode,'kind':a.kind,'consent':'explicit_local_trial' if a.kind=='participant' else 'not_real_user','model':'bounded_offline_rules','source_gate':'BLOCKED_LIVE_SOURCE'})
    print('本轮配对任务：'+str(a.case or '合成回放'))
    start=time.monotonic()
    try:
        if a.mode=='manual':
            input('请用平时的方法完成同难度匿名文印决策，不交易。完成后回车> ')
            elapsed=time.monotonic()-start
        else:
            sf,ef=assemble(a.out/'state.db')
            d=Dialogue(enable_shopping=True,session_factory=sf,entry_factory=ef)
            while True:
                v=d.show();displayed=snapshot(d,v);print(render(v),flush=True)
                opts=controls(d,v,a.kind=='synthetic')
                for i,(l,_) in enumerate(opts,1):print(f'{i}. {l}')
                raw=input('你（描述/选序号）> ').strip()
                if raw=='退出':break
                if displayed!=snapshot(d,d.show()):print('状态变化，请重新选择。');continue
                if raw.isdecimal():
                    i=int(raw)
                    if not 1<=i<=len(opts):print('无效序号');continue
                    raw=opts[i-1][1]
                if raw=='退出':break
                if raw=='查看研究证据':
                    current=d.show();shop=current.get('shopping') or {}
                    if not shop.get('active') or not shop.get('result'):
                        print('没有当前研究证据。');continue
                    print('本地历史研究资料，不代表当前报价、原页可达或购买批准。\n'+shop['result'],flush=True)
                    append(log,{'type':'view_research','state':snapshot(d,current)})
                    continue
                if raw=='@shop_answer':raw='购物答复 '+input('专业问题答复> ').strip()
                if raw.startswith('购物答复 ') and not (d.show().get('shopping') or {}).get('field'):
                    print('当前没有待答专业字段，请查看证据或修改需求。');continue
                if a.kind=='participant' and raw in SYNTHETIC:print('真人试点禁止注入合成结果。');continue
                try:
                    after=d.turn(raw);append(log,{'type':'turn','input':raw,'state':snapshot(d,after)})
                except (ValueError,PermissionError) as e:
                    append(log,{'type':'rejected','input':raw,'error':str(e),'state':snapshot(d,d.show())});print('未执行：'+str(e))
            elapsed=time.monotonic()-start
            append(log,{'type':'terminal','state':snapshot(d,d.show())})
        print('仅记录实际体验，不自动认定有改善。')
        append(log,{'type':'outcome','seconds':round(elapsed,3),'self_report':metrics()})
        print('记录位置：'+str(log))
    except (EOFError,KeyboardInterrupt):
        append(log,{'type':'incomplete','seconds':round(time.monotonic()-start,3)});return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
