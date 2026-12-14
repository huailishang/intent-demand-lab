// One owner-directed real-model smoke; synthetic text only, no retry or fallback.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,existsSync} from 'node:fs';
import {PRESET} from '../INTENT-DSH-NATIVE-P0-C02-20261209/native-session.mjs';
import {finalTextRc5} from '../INTENT-DSH-NATIVE-P4-REAL-SMOKE-20261210/receipt-live.mjs';
export const name='intent-native-functional-smoke';
export const inject=['sessionController','tools','llm'];
const provider='modelscope',model='Qwen/Qwen3.8-Flash-Next',base='https://api-inference.modelscope.cn/v1';
const texts=JSON.parse(readFileSync(new URL('./cases.json',import.meta.url),'utf8'));const grant=JSON.parse(readFileSync(new URL('./OWNER-GRANT.json',import.meta.url),'utf8'));
export function apply(ctx){
 const cfg=JSON.parse(readFileSync(process.env.INTENT_DSH_PACKET,'utf8'));
 let armed=false,headers=0,toolAttempts=0,stage='startup',evidence={};
 const finish=x=>writeFileSync(process.env.INTENT_DSH_RESULT,JSON.stringify({...x,stage,headers,toolAttempts,...evidence,scope:'one synthetic real-model request',strongIsolation:false},null,2),{flag:'wx'});
 ctx.effect(()=>ctx.tools.guard(()=>{toolAttempts++;return 'INTENT_LIVE_NO_TOOLS'}));
 ctx.on('llm-pi-ai/request-headers',(r,h)=>{
   if(!armed||r.provider!==provider||r.model!==model||r.baseURL!==base||headers!==0)throw Error('INTENT_LIVE_ROUTE_DENIED');
   headers++;return h;
 });
 const run=async()=>{
  try{
   stage='preflight';assert.equal(cfg.subject,'synthetic:owner');assert.equal(cfg.goal,'synthetic:document');assert.ok(texts.includes(cfg.request.text));assert.equal(grant.date,new Date().toISOString().slice(0,10));assert.equal(grant.newMax,10);assert.equal(grant.paidAllowed,false);assert.equal(grant.provider,provider);assert.equal(grant.model,model);assert.ok(Number.isInteger(cfg.slot)&&cfg.slot>=1&&cfg.slot<=10);
   assert.deepEqual(ctx.llm.listProviders().map(p=>p.id),[provider]);assert.ok(!existsSync(process.env.INTENT_DSH_RESERVATION));
   const c=ctx.sessionController,sig=AbortSignal.timeout(125000);
   const created=await c.create({sessionId:cfg.session_id,cwd:process.cwd(),agentPreset:PRESET});
   evidence.created={sessionId:created.sessionId,agentPreset:created.agentPreset};
   assert.equal(created.sessionId,cfg.session_id);assert.equal(created.agentPreset,PRESET);
   const resolved=await c.resolveAgent(created.sessionId);assert.ok(resolved?.agent&&!resolved.error);
   const agent=resolved.agent;assert.deepEqual(ctx.tools.schemas(agent),[]);assert.deepEqual(agent.ctx.tools.schemas(agent),[]);
   const before=await c.state({sessionId:created.sessionId},sig);assert.equal(before.running,false);assert.ok(!before.pendingInput?.length&&!before.queue?.length);
   const started=Date.now();
   const net=await fetch(base+'/models',{method:'HEAD',signal:AbortSignal.timeout(25000),redirect:'error'});
   evidence.net={status:net.status,elapsedMs:Date.now()-started};await net.body?.cancel();
   assert.ok(net.status<500&&net.status!==429,'provider precheck unavailable');
   assert.equal(toolAttempts,0);assert.equal(headers,0);
   stage='reservation';
   writeFileSync(process.env.INTENT_DSH_RESERVATION,JSON.stringify({provider,model,maxCalls:10,slot:cfg.slot,sessionId:cfg.session_id,requestId:cfg.request_id,paidAllowed:false,at:new Date().toISOString(),authorization:'owner authorization 2026-12-10 03:11:07 UTC; ten additional free-only calls'},null,2),{flag:'wx'});
   stage='prompt';armed=true;
   const ack=await c.prompt({sessionId:created.sessionId,requestId:cfg.request_id,mode:'queue',content:[{type:'text',text:JSON.stringify(cfg.request)}]},sig);
   evidence.ack={accepted:ack.accepted};assert.equal(ack.accepted,true);
   stage='wait';
   const waited=await c.wait({sessionId:created.sessionId,afterSeq:before.cursor,timeoutMs:105000,maxMessages:32},sig);
   evidence.wait={reason:waited.reason,running:waited.state?.running,truncated:waited.output?.truncated};
   stage='events';
   const history=await c.events({address:{kind:'session',sessionId:created.sessionId},maxMessages:32},sig);
   evidence.events=history.records?.map(r=>({type:r.type,event:r.event?.type,seq:r.event?.seq,turn:r.event?.data?.turn,reason:r.event?.data?.reason?.kind,rpcId:r.event?.data?.source?.rpcId,blocks:r.event?.data?.message?.content?.map(b=>b.type)}));
   assert.equal(waited.reason,'idle');assert.ok(!waited.output?.truncated&&!waited.state?.running&&!waited.state?.pendingInput?.length&&!waited.state?.queue?.length);
   assert.equal(history.hasMore,false);assert.equal(headers,1);assert.equal(toolAttempts,0);
   const answer=finalTextRc5(history.records,cfg.request_id,cfg.request);
   stage='complete';finish({ok:true,requestId:cfg.request_id,answer,requests:headers,realModel:true});
  }catch(e){finish({ok:false,errorType:e.name,code:typeof e.code==='string'&&/^[A-Z0-9_]{1,60}$/.test(e.code)?e.code:null,requests:headers,realModel:headers>0})}
  finally{armed=false}
 };
 const timer=setTimeout(()=>void run(),1500);
 ctx.effect(()=>()=>{clearTimeout(timer);armed=false});
}
