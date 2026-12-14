// Passive read of original completed native session. No prompt, resolve, or resume.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {finalTextRc5} from '../INTENT-DSH-NATIVE-FUNCTION-SMOKE-20261210/receipt-rc5.mjs';
export const name='intent-native-functional-smoke';
export const inject=['sessionController','tools','llm'];
export function apply(ctx){
 const cfg=JSON.parse(readFileSync(process.env.INTENT_DSH_PACKET,'utf8'));
 let modelAttempts=0,toolAttempts=0;
 ctx.effect(()=>ctx.tools.guard(()=>{toolAttempts++;return 'COLD_QUERY_NO_TOOLS'}));
 ctx.on('llm-pi-ai/request-headers',()=>{modelAttempts++;throw Error('COLD_QUERY_NO_MODEL')});
 const run=async()=>{
  let result={ok:false,status:'UNKNOWN',sessionId:cfg.session_id,requestId:cfg.request_id};
  try{
   assert.equal(cfg.subject,'synthetic:owner');assert.equal(cfg.goal,'synthetic:document');
   assert.deepEqual(ctx.llm.listProviders().map(p=>p.id),['lab-fixture']);
   const c=ctx.sessionController,sig=AbortSignal.timeout(12000),sessionId=cfg.session_id;
   const before=await c.state({sessionId},sig);
   const h=await c.events({address:{kind:'session',sessionId},maxMessages:32},sig);
   const projection=await c.projections({sessionId},sig);
   const after=await c.state({sessionId},sig);
   const view=s=>({active:s.active,running:s.running,queue:s.queue,pendingInput:s.pendingInput,cursor:s.cursor});
   result={...result,before:view(before),after:view(after),projection:{kind:projection?.kind,asOfSeq:projection?.asOfSeq,keys:Object.keys(projection?.values??{}),inbox:projection?.values?.inbox},hasMore:h.hasMore,events:h.records?.map(r=>({type:r.type,event:r.event?.type,seq:r.event?.seq,reason:r.event?.data?.reason?.kind,rpcId:r.event?.data?.source?.rpcId}))};
   assert.equal(before.active,false);assert.equal(after.active,false);
   assert.equal(before.running,false);assert.equal(after.running,false);
   assert.deepEqual(before.pendingInput,[]);assert.deepEqual(after.pendingInput,[]);
   assert.equal(before.cursor,after.cursor);assert.equal(h.hasMore,false);
   assert.equal(h.records[0].event.seq,0);
   const end=h.records.at(-1).event;assert.equal(end.seq,after.cursor);assert.equal(end.type,'turn/end');
   assert.equal(finalTextRc5(h.records,cfg.request_id,cfg.request),cfg.fixed_response);
   assert.equal(projection?.kind,'sequenced');assert.equal(projection.asOfSeq,after.cursor);
   assert.deepEqual(projection.values.inbox,{'next-turn':[],'next-step':[]});
   assert.equal(modelAttempts,0);assert.equal(toolAttempts,0);
   result={...result,ok:true,status:'OBSERVED_COMPLETE_NOT_APPLIED',terminalReason:end.data.reason.kind,turn:end.data.turn};
  }catch(e){result={...result,errorType:e.name,error:String(e.message).slice(0,400)}}
  writeFileSync(process.env.INTENT_DSH_RESULT,JSON.stringify({...result,modelAttempts,toolAttempts,requests:0,headers:0},null,2),{flag:'wx'});
 };
 const timer=setTimeout(()=>void run(),1500);
 ctx.effect(()=>()=>clearTimeout(timer));
}
