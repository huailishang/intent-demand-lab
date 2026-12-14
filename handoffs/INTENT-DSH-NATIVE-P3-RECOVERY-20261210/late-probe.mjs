// Owner-directed functional smoke only: not a host isolation or production admission test.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync,existsSync} from 'node:fs';
import {PRESET} from '../INTENT-DSH-NATIVE-P0-C02-20261209/native-session.mjs';
import {finalTextRc5} from '../INTENT-DSH-NATIVE-FUNCTION-SMOKE-20261210/receipt-rc5.mjs';
export const name='intent-native-functional-smoke';
export const inject=['sessionController','tools','llm'];
export function apply(ctx){
 const cfg=JSON.parse(readFileSync(process.env.INTENT_DSH_PACKET,'utf8'));
 const provider='lab-fixture',model='fixture-text-v1',url='http://127.0.0.1:3099/v1';
 let armed=false,server,requests=0,headers=0,toolAttempts=0,stage='startup',evidence={};
 const finish=x=>writeFileSync(process.env.INTENT_DSH_RESULT,JSON.stringify({...x,stage,requests,headers,toolAttempts,...evidence,strongIsolation:false,externalModelCalls:0},null,2),{flag:'wx'});
 ctx.effect(()=>ctx.tools.guard(()=>{toolAttempts++;return 'FUNCTION_SMOKE_NO_TOOLS'}));
 ctx.on('llm-pi-ai/request-headers',(r,h)=>{if(!armed||r.provider!==provider||r.model!==model||r.baseURL!==url||++headers!==1)throw Error('FIXTURE_ROUTE_DENIED');return h});
 const run=async()=>{
  try{
   stage='provider';assert.equal(cfg.subject,'synthetic:owner');assert.equal(cfg.goal,'synthetic:document');
   assert.ok(["纸件得扫成电子版，只有这一次，手边有手机，大概下周", "可以", "手机被同事拿走了，纸件不能外带", "家里有扫描仪，接受扫描仪输出，不研究设备"].includes(cfg.request.text),'synthetic fixture only');
   assert.deepEqual(ctx.llm.listProviders().map(p=>p.id),[provider]);
   const c=ctx.sessionController,signal=AbortSignal.timeout(18000);
   stage='create';const created=await c.create({sessionId:cfg.session_id,cwd:process.cwd(),agentPreset:PRESET});
   evidence.created={sessionId:created.sessionId,agentPreset:created.agentPreset};
   assert.equal(created.sessionId,cfg.session_id);assert.equal(created.agentPreset,PRESET);
   stage='resolve';const resolved=await c.resolveAgent(created.sessionId);assert.ok(resolved?.agent&&!resolved.error);
   const agent=resolved.agent;
   evidence.tools=ctx.tools.schemas(agent).map(x=>x.name);evidence.agentTools=agent.ctx.tools.schemas(agent).map(x=>x.name);
   assert.deepEqual(evidence.tools,[]);assert.deepEqual(evidence.agentTools,[]);
   stage='state';const before=await c.state({sessionId:created.sessionId},signal);
   assert.equal(before.running,false);assert.ok(!before.pendingInput?.length&&!before.queue?.length);
   const prompt=JSON.stringify(cfg.request);
   server=createServer((req,res)=>{
    let body='';req.on('data',d=>{body+=d;if(body.length>262144)req.destroy()});
    req.on('end',async()=>{
     requests++;let b;try{b=JSON.parse(body)}catch{}
     const has=(m,s)=>typeof m?.content==='string'?m.content.includes(s):JSON.stringify(m?.content??'').includes(s);
     const userMatch=(b?.messages??[]).some(m=>m.role==='user'&&has(m,JSON.stringify(cfg.request)));
     const persona=(b?.messages??[]).some(m=>m.role==='system'&&has(m,'你只负责从合成家庭文印对话'));
     const valid=armed&&requests===1&&req.method==='POST'&&req.url==='/v1/chat/completions'&&req.headers.authorization==='Bearer synthetic-local-only-fixture-key'&&b?.model===model&&userMatch&&persona&&!b?.tools?.length;
     evidence.wire={valid,userMatch,persona,tools:b?.tools?.length??0};
     if(!valid){res.writeHead(400);res.end();return}
     writeFileSync(process.env.INTENT_DSH_RESULT+'.inflight',JSON.stringify({sessionId:cfg.session_id,requestId:cfg.request_id,requests,headers}),{flag:'wx'});
     const release=process.env.INTENT_DSH_RESULT+'.release',until=Date.now()+8000;
     while(!existsSync(release)&&Date.now()<until)await new Promise(r=>setTimeout(r,50));
     if(!existsSync(release)){res.writeHead(408);res.end();return}
     const proof=JSON.parse(readFileSync(release,'utf8'));
     if(proof.sessionId!==cfg.session_id||proof.requestId!==cfg.request_id||!['UNKNOWN','CANCELLED'].includes(proof.status)){res.writeHead(400);res.end();return}
     evidence.releaseStatus=proof.status;
     res.writeHead(200,{'content-type':'text/event-stream','cache-control':'no-cache'});
     const base={id:'chatcmpl-intent-role-fixture',object:'chat.completion.chunk',created:1,model};
     for(const choice of [{index:0,delta:{role:'assistant',content:cfg.fixed_response},finish_reason:null},{index:0,delta:{},finish_reason:'stop'}])res.write('data: '+JSON.stringify({...base,choices:[choice]})+'\n\n');
     res.end('data: [DONE]\n\n');
    });
   });
   await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(3099,'127.0.0.1',resolve)});
   stage='prompt';armed=true;
   const ack=await c.prompt({sessionId:created.sessionId,requestId:cfg.request_id,mode:'queue',content:[{type:'text',text:prompt}]},signal);
   evidence.ack={accepted:ack.accepted};assert.equal(ack.accepted,true);
   stage='wait';const waited=await c.wait({sessionId:created.sessionId,afterSeq:before.cursor,timeoutMs:12000,maxMessages:32},signal);
   evidence.wait={reason:waited.reason,running:waited.state?.running,truncated:waited.output?.truncated};
   stage='events';const history=await c.events({address:{kind:'session',sessionId:created.sessionId},maxMessages:32},signal);
   evidence.events=history.records?.map(r=>({type:r.type,event:r.event?.type,seq:r.event?.seq,turn:r.event?.data?.turn,reason:r.event?.data?.reason?.kind,rpcId:r.event?.data?.source?.rpcId}));
   assert.equal(waited.reason,'idle');assert.ok(!waited.output?.truncated&&!waited.state?.running&&!waited.state?.pendingInput?.length&&!waited.state?.queue?.length);
   assert.equal(history.hasMore,false);
   const answer=finalTextRc5(history.records,cfg.request_id,cfg.request);
   assert.equal(answer,cfg.fixed_response);assert.equal(requests,1);assert.equal(headers,1);assert.equal(toolAttempts,0);assert.ok(evidence.wire.valid);
   stage='complete';finish({ok:true,answer,requestId:cfg.request_id});
  }catch(e){finish({ok:false,errorType:e.name,error:String(e.message).slice(0,300)})}
  finally{armed=false;server?.close()}
 };
 const timer=setTimeout(()=>void run(),1500);
 ctx.effect(()=>()=>{clearTimeout(timer);armed=false;server?.close()});
}
