// Passive cold read of exact original synthetic Session; never create/prompt/resume.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
export const name='intent-native-functional-smoke';
export const inject=['sessionController','tools','llm'];
export function apply(ctx){
 const cfg=JSON.parse(readFileSync(process.env.INTENT_DSH_PACKET,'utf8'));
 let modelAttempts=0,toolAttempts=0;
 ctx.effect(()=>ctx.tools.guard(()=>{toolAttempts++;return 'COLD_QUERY_NO_TOOLS'}));
 ctx.on('llm-pi-ai/request-headers',()=>{modelAttempts++;throw Error('COLD_QUERY_NO_MODEL')});
 const run=async()=>{
  let result;
  try{
   assert.equal(cfg.subject,'synthetic:owner');assert.equal(cfg.goal,'synthetic:document');
   assert.deepEqual(ctx.llm.listProviders().map(p=>p.id),['lab-fixture']);
   const c=ctx.sessionController,sig=AbortSignal.timeout(12000),sessionId=cfg.session_id;
   const before=await c.state({sessionId},sig);
   const h=await c.events({address:{kind:'session',sessionId},maxMessages:32},sig);
   const after=await c.state({sessionId},sig);
   const view=s=>({active:s.active,running:s.running,queue:s.queue,pendingInput:s.pendingInput,cursor:s.cursor});
   const events=h.records?.map(r=>({type:r.type,event:r.event?.type,seq:r.event?.seq,turn:r.event?.data?.turn,reason:r.event?.data?.reason?.kind,rpcId:r.event?.data?.source?.rpcId}));
   const matches=events?.filter(e=>e.event==='user/message'&&e.rpcId===cfg.request_id)??[];
   assert.ok(matches.length<=1);
   const terminal=events?.filter(e=>e.event==='turn/end')??[];
   // Never infer completion from cold idle or incomplete event history.
   assert.equal(terminal.filter(x=>x.reason==='completed').length,0);
   assert.equal(modelAttempts,0);assert.equal(toolAttempts,0);
   result={ok:true,status:'UNKNOWN',sessionId,requestId:cfg.request_id,matchedUserEvents:matches.length,before:view(before),after:view(after),events,hasMore:h.hasMore,modelAttempts,toolAttempts,requests:0,headers:0};
  }catch(e){result={ok:false,errorType:e.name,error:String(e.message).slice(0,250),modelAttempts,toolAttempts}}
  writeFileSync(process.env.INTENT_DSH_RESULT,JSON.stringify(result,null,2),{flag:'wx'});
 };
 const timer=setTimeout(()=>void run(),1500);
 ctx.effect(()=>()=>clearTimeout(timer));
}
