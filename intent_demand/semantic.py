"""R5 bounded offline coverage + schema validation for an injected synthetic adapter.
No provider, credentials, network, automatic confirmation, or dispatch here.
"""
import re

def review_rule_units(text, pending, parse, rules, preferences):
    units=[]
    for clause in re.split(r"[，。；！？,;\n]|但是|不过|而且|并且|同时|另外",text):
        clause=clause.strip()
        if not clause: continue
        candidates=parse(clause,pending)
        covered=[False]*len(clause)
        patterns=[p for pair in rules.values() for p in pair]+[p for _,p in preferences]
        # Existing acceptance cue can include a trailing capture noun.
        patterns += [r"(?:" + "|".join(rules["phone_capture_accepted"]) + r")(?:扫描|采集)?\Z"]
        # Complete the already-supported existing-tool preference, without adding semantic fields.
        patterns += [r"先用(?:现有|手边)工具\Z"]
        patterns += [r"今天|明天|后天|下周|月底|今晚|尽快",r"[0-9一二两三四五六七八九十百]+[页张份]",r"(?:预算|最多|上限|不超过)[^，。；]{0,8}?[0-9]+(?:元|块)?"]
        for pattern in patterns:
            for m in re.finditer(pattern,clause):
                for i in range(m.start(),m.end()): covered[i]=True
        if pending in rules and clause in ("是","对","可以","有","不是","否","不行","没有","不知道","不确定"):
            covered=[True]*len(clause)
        residual="".join(ch for i,ch in enumerate(clause) if not covered[i])
        residual=re.sub(r"(?:纸质材料|纸件|这次|本次|大概|可能|需要|必须|请|得|要|了|的|啊|呢|吧|\s)+","",residual)
        social=clause in ("你好","谢谢","好的","明白了")
        status="non_decision" if social else ("unresolved" if not candidates or residual else ("uncertain" if any(p.status!="candidate" for p in candidates) else "understood"))
        units.append({"quote":clause,"source":"本人原话/离线规则候选","status":status,
                      "fields":[p.field for p in candidates],"impact":"unknown" if status=="unresolved" else [p.field for p in candidates],
                      "residual":residual if status=="unresolved" else ""})
    return units

def validate_model_units(request,response,labels,rules,priorities):
    """Strict version/quote/type/coverage checks; only unconfirmed candidates.
    Semantic correctness cannot be established by a schema alone.
    """
    if type(response) is not dict or set(response) not in ({"task_id","revision","turn","units"},{"task_id","revision","turn","units","intent"}):
        raise ValueError("invalid adapter response")
    if any(type(response[k]) is not type(request[k]) or response[k]!=request[k] for k in ("task_id","revision","turn")):
        raise ValueError("stale adapter response")
    text=request["text"]; units=response["units"]
    if not isinstance(units,list) or not units or len(units)>100: raise ValueError("invalid units")
    result=[]; grouped={}; end=0
    for u in units:
        if type(u) is not dict or set(u)!={"start","end","status","candidates"}: raise ValueError("invalid unit")
        a,b=u["start"],u["end"]
        if type(a) is not int or type(b) is not int or not end<=a<b<=len(text): raise ValueError("invalid span")
        if re.search(r"[^，。；！？,;\s]",text[end:a]): raise ValueError("uncovered content")
        end=b; quote=text[a:b]; status=u["status"]; cs=u["candidates"]
        if status not in ("understood","uncertain","unresolved","non_decision") or type(cs) is not list: raise ValueError("invalid status")
        if status in ("understood","uncertain") and not cs: raise ValueError("empty candidate")
        if status in ("unresolved","non_decision") and cs: raise ValueError("unexpected candidate")
        # Model's non-decision label alone cannot silently erase a correction.
        if status=="non_decision" and quote.strip() not in ("你好","谢谢","好的","明白了"): status="unresolved"
        fields=[]
        for c in cs:
            if type(c) is not dict or set(c)!={"field","value"}: raise ValueError("invalid candidate")
            key,value=c["field"],c["value"]
            if key not in labels: raise ValueError("unknown field")
            if value is not None:
                ok=type(value) is bool if key in rules else (isinstance(value,str) and (value in priorities if key=="priority" else 0<len(value)<=100 and value in quote))
                if not ok: raise ValueError("invalid field value")
            if status=="uncertain": value=None
            p={"field":key,"value":value,"quote":quote,"status":"candidate" if value is not None else "unknown"}
            old=grouped.get(key)
            if old and (old["status"]=="conflict" or old["value"]!=value):
                p.update(value=None,status="conflict",quote=old["quote"]+"；"+quote)
            grouped[key]=p; fields.append(key)
        result.append({"quote":quote,"status":status,"fields":fields,"source":"synthetic adapter candidate","impact":"unknown" if status=="unresolved" else fields})
    if re.search(r"[^，。；！？,;\s]",text[end:]): raise ValueError("uncovered tail")
    return result,list(grouped.values())


def validate_intent(request,response,raw,labels):
    """Validate model domain/goal metadata as proposals, never authority."""
    if "intent" not in response:
        return {"domain":"document" if raw else "unknown","goal_quote":None,"needs":[],"clarify":[],"legacy":True}
    m=response["intent"]; text=request["text"]
    if type(m) is not dict or set(m)!={"domain","goal_quote","needs","clarify"} or m["domain"] not in ("document","other","unknown"):
        raise ValueError("invalid intent metadata")
    q=m["goal_quote"]
    if q is not None and (type(q) is not str or not q.strip() or q not in text):
        raise ValueError("invalid goal evidence")
    if type(m["needs"]) is not list or len(m["needs"])>2 or type(m["clarify"]) is not list or len(m["clarify"])>2:
        raise ValueError("invalid intent proposals")
    if any(type(x) is not str or x not in labels for x in m["clarify"]) or len(set(m["clarify"]))!=len(m["clarify"]):
        raise ValueError("invalid clarification field")
    if m["domain"]!="document" and (raw or m["needs"] or m["clarify"]):
        raise ValueError("out of scope document fields")
    seen=set(); need_fields={"delivery":"delivery_required","recurring":"household_scanning_recurs"}
    for n in m["needs"]:
        if type(n) is not dict or set(n)!={"key","quote"} or type(n["key"]) is not str or n["key"] not in need_fields or n["key"] in seen:
            raise ValueError("invalid need candidate")
        seen.add(n["key"])
        if type(n["quote"]) is not str or not n["quote"].strip() or n["quote"] not in text:
            raise ValueError("invalid need evidence")
        if not any(p["field"]==need_fields[n["key"]] and p["value"] is True and p["status"]=="candidate" and n["quote"] in p["quote"] for p in raw):
            raise ValueError("need candidate lacks evidence")
    return {**m,"legacy":False}


def validate_action(request,response):
    """Action-only candidate, bound to a trusted local comparison snapshot.
    Model cannot perform, confirm, or supply a new authority.
    """
    if type(response) is not dict or set(response)!={"task_id","revision","turn","units","action"}:
        raise ValueError("invalid action envelope")
    if any(type(response[k]) is not type(request[k]) or response[k]!=request[k] for k in ("task_id","revision","turn")):
        raise ValueError("stale action response")
    if type(response["units"]) is not list or response["units"]:
        raise ValueError("mixed action and facts")
    a=response["action"]
    if type(a) is not dict or set(a)!={"kind","key","quote","binding"}:
        raise ValueError("invalid action candidate")
    if a["quote"]!=request["text"] or type(a["quote"]) is not str:
        raise ValueError("invalid action evidence")
    if type(a["binding"]) is not str or not a["binding"] or a["binding"]!=request.get("action_binding"):
        raise ValueError("stale action binding")
    options=request.get("action_options",{})
    if type(a["kind"]) is not str or a["kind"] not in options or (a["key"] is not None and type(a["key"]) is not str) or a["key"] not in options[a["kind"]]:
        raise ValueError("action outside current options")
    return dict(a)
