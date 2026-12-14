"""Paired local trial; reports participant observations, never grants acceptance."""
import argparse,json,subprocess,sys
from pathlib import Path
from uuid import uuid4
PACK=Path(__file__).resolve().parent
METRICS=('seconds','repeat_confirmations','irrelevant_questions','key_omissions','rework')
def load(path):
    rows=[json.loads(l) for l in path.read_text(encoding='utf8').splitlines()]
    if not rows or rows[0].get('type')!='start' or rows[-1].get('type')!='outcome':
        raise ValueError('本轮记录不完整')
    return rows[0],rows[-1],rows
def compare(manual,joint):
    a,b,ar=load(manual);c,d,cr=load(joint)
    if (a.get('mode'),c.get('mode'))!=('manual','joint') or any(a.get(k)!=c.get(k) for k in ('pair','case','kind')):
        raise ValueError('不同任务或不同试验类型，禁止配对')
    if {a.get('order'),c.get('order')}!={'first','second'}:raise ValueError('缺少配对顺序')
    if a.get('kind')!='participant' or any(x.get('consent')!='explicit_local_trial' for x in (a,c)):
        raise ValueError('合成记录或缺少参与同意，不计真人收益')
    terminal=[x for x in cr if x.get('type')=='terminal']
    if len(terminal)!=1:raise ValueError('缺少联合流程的最终状态')
    def vals(r):
        q=r['self_report']
        return {'seconds':r['seconds'],**{k:q.get(k) for k in METRICS[1:]}}
    m,j=vals(b),vals(d)
    diffs={k:round(m[k]-j[k],3) if isinstance(m[k],(int,float)) and isinstance(j[k],(int,float)) else None for k in METRICS}
    return {'pair':a['pair'],'case':a['case'],'order':{'manual':a['order'],'joint':c['order']},
            'manual':m,'joint':j,'manual_minus_joint':diffs,
            'manual_feedback':b['self_report'],'joint_feedback':d['self_report'],
            'joint_terminal':terminal[0]['state'],
            'status':'OBSERVATION_ONLY_PENDING_EVALUATOR',
            'limitations':['单人单次配对，存在顺序和学习效应','次数和决策质量为参与者自评，需结合逐轮证据复核','不以时间差证明因果或真人收益通过','本地历史资料不能证明商品当前可买','未验证自动模型']}
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--path',choices=['self','research'],required=True)
    p.add_argument('--root',type=Path,default=PACK/'participant-local')
    a=p.parse_args()
    print('本机配对试点：不上传、不交易，仅匿名非敏感任务。可以随时退出。')
    case=input('请输入同一配对的匿名文印任务描述（留空退出）> ').strip()
    if not case:return 0
    pair=a.path+'-'+uuid4().hex[:10];folder=a.root/pair
    order=('manual','joint') if a.path=='self' else ('joint','manual')
    for idx,mode in enumerate(order):
        print('\n第'+str(idx+1)+'轮：'+('自行决策' if mode=='manual' else '联合智能体'),flush=True)
        cmd=[sys.executable,'-B','-X','utf8',str(PACK/'pilot.py'),'--mode',mode,'--kind','participant','--pair',pair,'--case',case,'--order',('first','second')[idx],'--out',str(folder/mode)]
        r=subprocess.run(cmd)
        if r.returncode or not (folder/mode/'trial.jsonl').is_file():
            print('配对未完成或未同意；不计算收益。');return 2
    try:report=compare(folder/'manual'/'trial.jsonl',folder/'joint'/'trial.jsonl')
    except (ValueError,KeyError) as e:print('不生成对照：'+str(e));return 2
    (folder/'comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print('配对观察已保存：'+str(folder/'comparison.json'))
    print('仅供评估者复核；不自动判定真人收益。')
    return 0
if __name__=='__main__':raise SystemExit(main())
