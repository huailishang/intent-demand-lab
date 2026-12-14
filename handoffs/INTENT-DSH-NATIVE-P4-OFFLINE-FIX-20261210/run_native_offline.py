"""Actual native loopback protocol + repaired candidate gate; zero external calls."""
import json,sys,subprocess
from pathlib import Path
from uuid import uuid4
from review_pilot import assemble_review_pilot
from test_offline_fix import response,receipt,command,OLD
HERE=Path(__file__).resolve().parent
def save(path,x):path.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
def main():
    bad=next(x for f in OLD.glob('*native-observations.json') for x in json.loads(f.read_text(encoding='utf8')) if x['slot']==9)
    out=[]
    for case in ('valid','recorded_slot9'):
        root=HERE/'runs'/('intent-fixture-'+uuid4().hex);root.mkdir()
        observed={}
        def transport(p):
            if case=='valid':
                raw=response(p['request'],[('家里的扫描仪工作正常','existing_scanner_available',True),('收件方接受扫描件','existing_scanner_accepted',True)])
            else:
                x=json.loads(bad['result']['answer']);x.update({k:p['request'][k] for k in ('task_id','revision','turn')});raw=json.dumps(x,ensure_ascii=False)
            save(root/'packet.json',{**p,'fixed_response':raw})
            proc=subprocess.run(['D:/SoftWare/nodejs/install/node.exe',str(HERE/'launch.cjs'),str(root)],capture_output=True,encoding='utf8',errors='replace',timeout=55)
            (root/'launcher.log').write_text(proc.stdout+proc.stderr,encoding='utf8')
            x=json.loads((root/'result.json').read_text(encoding='utf8'));h=json.loads((root/'host.json').read_text(encoding='utf8'))
            observed.update(native=x,host=h)
            assert proc.returncode==0 and x['ok'] and h['ownedHostClosed']
            assert x['created']['sessionId']==p['session_id'] and x['requestId']==p['request_id']
            assert x['requests']==x['headers']==1 and x['toolAttempts']==0 and x['externalModelCalls']==0 and x['answer']==raw
            return receipt(p,x['answer'])
        d,l=assemble_review_pilot(root/'intent.db',transport)
        v=d.turn('家里的扫描仪工作正常，收件方接受扫描件' if case=='valid' else bad['request']['text'])
        task=d.session.context.task_id
        before=l.inspect(task);rows=l.recover(task)
        assert before['snapshot']['facts']=={} and len(rows)==1
        if case=='valid':
            assert rows[0]['status']=='CANDIDATE' and len(v['fact_review']['items'])==2
            d.turn(command(v))
            assert l.inspect(task)['snapshot']['facts']=={'existing_scanner_available':True,'existing_scanner_accepted':True}
        else:
            assert rows[0]['status']=='REJECTED' and not v.get('proposals') and 'fact_review' not in v
        assert observed['native']['ok']
        row={'case':case,'native':observed['native'],'host':observed['host'],'binding':rows[0]['status'],'before_facts':before['snapshot']['facts'],'after_facts':l.inspect(task)['snapshot']['facts'],'run':str(root)}
        out.append(row);print(case,row['binding'],row['after_facts'],flush=True)
    save(HERE/'evidence'/'native-offline.json',out)
    print('actual native loopback 2/2; external inference 0',flush=True)
if __name__=='__main__':main()
