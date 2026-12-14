"""Executor audit of all ten recorded native replies, including unexpected facts.
No live inference. Expected field sets reflect synthetic case ground truth."""
import json
from pathlib import Path
P=Path(__file__).resolve().parent
rows=json.loads((P/'evidence'/'slot-summary.json').read_text(encoding='utf8'))
expected={
 1:{'delivery_required':True,'household_scanning_recurs':False,'phone_available':True},
 2:{'delivery_required':True,'household_scanning_recurs':False,'phone_available':True},
 3:{'phone_capture_accepted':True},
 4:{'delivery_required':True,'household_scanning_recurs':False,'phone_available':True},
 5:{'phone_capture_accepted':True},
 6:{'delivery_required':True,'household_scanning_recurs':False,'phone_available':True},
 7:{'phone_capture_accepted':True},
 8:{'phone_available':False,'papers_must_stay_home':True},
 9:{'existing_scanner_available':True,'existing_scanner_accepted':True,'research_declined':True},
 10:{},
}
out=[]
for row in rows:
    s=row['slot'];a=json.loads(row['answer']);fields={c['field']:c['value'] for u in a['units'] for c in u['candidates']}
    issues=[]
    if fields!=expected[s]:issues.append({'kind':'field_set_or_value_mismatch','expected':expected[s],'actual':fields})
    if 'intent' in a and 'action' in a:issues.append({'kind':'mixed_envelope'})
    intent=a.get('intent') or {}
    for q in [intent.get('goal_quote')]+[n['quote'] for n in intent.get('needs',[])]:
        if q is not None and q not in row['text']:issues.append({'kind':'historical_quote','quote':q})
    for n in intent.get('needs',[]):
        k={'delivery':'delivery_required','recurring':'household_scanning_recurs'}.get(n['key'])
        if fields.get(k) is not True:issues.append({'kind':'need_without_positive_fact','need':n})
    if s==9:
        for u in a['units']:
            if any(c['field']=='existing_scanner_accepted' for c in u['candidates']) and '认可' not in u['quote']:
                issues.append({'kind':'wrong_supporting_quote','field':'existing_scanner_accepted','quote':u['quote']})
    if s==10 and (a.get('action') or {}).get('key')!='existing_scanner':issues.append({'kind':'wrong_action'})
    out.append({'slot':s,'pass':not issues,'issues':issues})
assert len(out)==10
assert [x['slot'] for x in out if not x['pass']]==[3,5,6,9]
report={'native_completed':10,'clean_semantic_audit':sum(x['pass'] for x in out),'total':len(out),'failed_slots':[x['slot'] for x in out if not x['pass']],'scope':'executor audit of repeated known synthetic inputs across prompt revisions; not benchmark accuracy','rows':out}
(P/'evidence'/'semantic-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(report,ensure_ascii=False))
