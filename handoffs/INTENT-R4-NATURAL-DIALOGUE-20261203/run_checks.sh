#!/usr/bin/env bash
d=handoffs/INTENT-R4-NATURAL-DIALOGUE-20261203
r=handoffs/INTENT-PRINT-R3-HANDOFF-20261202
py=/mnt/d/SoftWare/Anaconda/install/python.exe
phase=${1:-before}
run(){ n="$1"; shift; "$@" > "$d/evidence/$phase-$n.log" 2>&1; echo "$n:$?" >> "$d/evidence/$phase-exits.txt"; }
run regression "$py" -B -X utf8 -m unittest discover -s tests -v
run gates "$py" -B -X utf8 "$r/test_r3.py"
run public "$py" -B -X utf8 "$r/public_replay.py"
for c in self-service device-research undecided revise; do run "$c" "$py" -B -X utf8 -m intent_demand "$c"; done
if [ "$phase" = before ]; then
run counterexample "$py" -B -X utf8 -c "import sys;sys.path.insert(0,'$r');from test_r3 import session,grant,Entry,result;s=session();e=Entry(s);e.receive(grant(s));e.answer('打印机');old=result(e);print(e.receive_result(old));e.change_category('扫描仪');print(e.view()['research_result'],e.receive_result(old));assert e.view()['research_result'] is None"
else
run r4 "$py" -B -X utf8 "$d/test_r4.py"
fi
cat "$d/evidence/$phase-exits.txt"
