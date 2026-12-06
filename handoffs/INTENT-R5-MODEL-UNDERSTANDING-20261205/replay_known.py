"""Replay prior known synthetic N1/N2/N3, before and after. No fresh holdout."""
import json
import sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from intent_demand.dialogue import Dialogue as Current
old=ModuleType("intent_demand._r5_baseline")
old.__package__="intent_demand"
old.__file__=str(ROOT/"intent_demand/dialogue.py")
sys.modules[old.__name__]=old
baseline=Path(__file__).parent/"evidence/baseline-dialogue.py"
exec(compile(baseline.read_bytes(),old.__file__,"exec"),old.__dict__)
cases={
"N1":["得把三张纸弄成PDF发给物业，手机就在我旁边，物业说照片也行，办完就不用了","只处理这一次，手边有手机，接收方接受手机，交电子文件","确认","选择 手机"],
"N2":["每周都要扫描，不需要交电子文件，优先研究设备","确认","选择 研究设备","购物答复 打印机","暂存演示结果","换品类 扫描仪","送达旧演示结果","演示结果","我现在不想研究设备了，预算500元","确认","选择 研究设备"],
"N3":["交电子文件，只有这一次，手边有手机，对方接受手机采集","确认","手机被同事拿走了，纸件不能外带","确认","选择 手机"]}
for mode,klass in (("baseline",old.Dialogue),("candidate",Current)):
    for case,turns in cases.items():
        d=klass(enable_shopping=True)
        for t in turns:
            try: out=d.turn(t); err=None
            except ValueError as e: out=d.show();err=str(e)
            print(json.dumps({"mode":mode,"case":case,"turn":t,"error":err,"state":out},ensure_ascii=False,default=str))
        print(json.dumps({"mode":mode,"case":case,"summary":{"route":d.route,"unknown":d.unknown,"actual_context":d.session.context.confirmed_facts(),"research_declined":d.research_declined,"clarifications":d.clarifications,"corrections":d.corrections,"active_draft":bool(d.session.active_draft)}},ensure_ascii=False,default=str))
