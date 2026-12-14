// Passive read of original completed native session. No prompt, resolve, or resume.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {observeCompleted} from './cold-observation.mjs';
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
   const observed=observeCompleted({before,after,history:h,projection,packet:cfg,modelAttempts,toolAttempts});
   assert.equal(observed.status,'OBSERVED_COMPLETE_NOT_APPLIED');
   result={...result,...observed,ok:true};
   const records=h.records.map(({type,event:e})=>{const event={type:e.type,seq:e.seq}; const d=e.data;if(e.type==='user/message')event.data={source:d.source,content:d.content}; if(e.type==='turn/start')event.data={turn:d.turn};if(e.type==='turn/end')event.data={turn:d.turn,reason:d.reason};if(e.type==='assistant/message')event.data={turn:d.turn,interrupted:d.interrupted,message:{source:{kind:d.message.source.kind,provider:d.message.source.provider,model:d.message.source.model},content:d.message.content}};return {type,event}});
   writeFileSync(process.env.INTENT_DSH_RESULT+'.fixture',JSON.stringify({before:view(before),after:view(after),history:{hasMore:h.hasMore,records},projection:{kind:projection.kind,asOfSeq:projection.asOfSeq,values:{inbox:projection.values.inbox}},packet:{session_id:cfg.session_id,request_id:cfg.request_id,request:cfg.request,fixed_response:cfg.fixed_response},modelAttempts,toolAttempts},null,2),{flag:'wx'});
  }catch(e){result={...result,errorType:e.name,error:String(e.message).slice(0,400)}}
  writeFileSync(process.env.INTENT_DSH_RESULT,JSON.stringify({...result,modelAttempts,toolAttempts,requests:0,headers:0},null,2),{flag:'wx'});
 };
 const timer=setTimeout(()=>void run(),1500);
 ctx.effect(()=>()=>clearTimeout(timer));
}
