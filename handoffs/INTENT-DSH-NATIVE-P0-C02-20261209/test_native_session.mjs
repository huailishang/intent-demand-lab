import assert from 'node:assert/strict';
import {test} from 'node:test';
import {finalText,submitNative,queryNative,cancelNative} from './native-session.mjs';
const p={session_id:'session-fixture',request_id:'req-fixture',request_digest:'a',observed_event:'b',subject:'synthetic:owner',goal:'synthetic:document',request:{text:'synthetic'}};
const ev=(seq,type,data)=>({type:'event',event:{seq,type,data}});
const records=[ev(1,'turn/start',{turn:1}),ev(2,'user/message',{source:{kind:'user',rpcId:p.request_id}}),ev(3,'assistant/message',{turn:1,message:{content:[{type:'text',text:'{}'}]}}),ev(4,'turn/end',{turn:1,reason:{kind:'completed'}})];
function host(options={}){
 const calls=[];
 const c={
  create:async x=>{calls.push(['create',x]);return {sessionId:x.sessionId,agentPreset:x.agentPreset}},
  resolveAgent:async()=>({agent:{}}),
  state:async()=>({running:false,queue:[],pendingInput:[],cursor:4}),
  prompt:async x=>{calls.push(['prompt',x]);return {accepted:true}},
  wait:async()=>({reason:'idle',state:{running:false,queue:[],pendingInput:[]},output:{truncated:false}}),
  events:async()=>({records,hasMore:false}),
  cancel:async x=>{calls.push(['cancel',x]);return {accepted:true}},
  ...options.controller
 };
 return {ctx:{sessionController:c,tools:{schemas:()=>options.tools??[]}},calls,gate:{scratchCwd:'synthetic',assertHost:async()=>true,assertRole:async()=>true,assertBinding:async()=>true,assertRevoked:async()=>true,assertIdleInbox:async()=>true}};
}
test('bound complete event sequence',()=>assert.equal(finalText(records,p.request_id),'{}'));
test('wrong request and extra user rejected',()=>{assert.throws(()=>finalText(records,'other'));assert.throws(()=>finalText([...records,ev(5,'user/message',{source:{rpcId:'other'}})],p.request_id))});
test('no tools or interrupted turn',()=>{assert.throws(()=>finalText([...records,ev(5,'tool/call',{})],p.request_id));assert.throws(()=>finalText(records.map(x=>x.event.type==='turn/end'?ev(4,'turn/end',{turn:1,reason:{kind:'aborted'}}):x),p.request_id))});
test('gate stops before host create',async()=>{const h=host();await assert.rejects(submitNative(h.ctx,p,null,new AbortController().signal),/HOST_GATE_BLOCKED/);assert.equal(h.calls.length,0)});
test('empty tool check prevents prompt',async()=>{const h=host({tools:['read']});await assert.rejects(submitNative(h.ctx,p,h.gate,new AbortController().signal),/nonempty tool/);assert.equal(h.calls.filter(x=>x[0]==='prompt').length,0)});
test('controller seam uses one prompt with expected IDs (fake controller)',async()=>{const h=host();const r=await submitNative(h.ctx,p,h.gate,new AbortController().signal);assert.equal(r.text,'{}');assert.equal(r.request_id,p.request_id);assert.equal(h.calls.filter(x=>x[0]==='prompt').length,1)});
test('unknown timeout does not resend',async()=>{const h=host({controller:{wait:async()=>({reason:'timeout'})}});await assert.rejects(submitNative(h.ctx,p,h.gate,new AbortController().signal),/UNKNOWN/);assert.equal(h.calls.filter(x=>x[0]==='prompt').length,1)});
test('passive query does not prompt',async()=>{const h=host();assert.deepEqual(await queryNative(h.ctx,p.session_id,p.request_id,h.gate,new AbortController().signal),{status:'OBSERVED_COMPLETE_NOT_APPLIED',session_id:p.session_id,request_id:p.request_id,turn:1,cursor:4,first_seq:1,last_seq:4,terminal_reason:'completed'});assert.equal(h.calls.length,0)});
test('cancel only requests cancellation',async()=>{const h=host();assert.deepEqual(await cancelNative(h.ctx,p.session_id,h.gate),{accepted:true});assert.equal(h.calls[0][0],'cancel')});
test('unbound session or unrevoked business blocks operations',async()=>{const h=host();h.gate.assertBinding=async()=>false;await assert.rejects(submitNative(h.ctx,p,h.gate,new AbortController().signal),/BINDING_GATE_BLOCKED/);await assert.rejects(queryNative(h.ctx,p.session_id,p.request_id,h.gate,new AbortController().signal),/BINDING_GATE_BLOCKED/);h.gate.assertBinding=async()=>true;h.gate.assertRevoked=async()=>false;await assert.rejects(cancelNative(h.ctx,p.session_id,h.gate),/BUSINESS_NOT_REVOKED/);assert.equal(h.calls.length,0)});

for(const [name,patch] of [['queued',{queue:[{}]}],['pending',{pendingInput:[{}]}],['cold null',{queue:null}],['missing cursor',{cursor:undefined}],['moving cursor',{cursor:5}]])test('query rejects '+name,async()=>{const h=host({controller:{state:async()=>({running:false,queue:[],pendingInput:[],cursor:4,...patch})}});assert.equal((await queryNative(h.ctx,p.session_id,p.request_id,h.gate)).status,'UNKNOWN');assert.equal(h.calls.length,0)});
test('query rejects missing inbox proof and truncated or gapped events',async()=>{const h=host();delete h.gate.assertIdleInbox;assert.equal((await queryNative(h.ctx,p.session_id,p.request_id,h.gate)).status,'UNKNOWN');h.gate.assertIdleInbox=async()=>true;h.ctx.sessionController.events=async()=>({records:records.filter(x=>x.event.seq!==2),hasMore:false});assert.equal((await queryNative(h.ctx,p.session_id,p.request_id,h.gate)).status,'UNKNOWN');h.ctx.sessionController.events=async()=>({records,hasMore:true});assert.equal((await queryNative(h.ctx,p.session_id,p.request_id,h.gate)).status,'UNKNOWN')});

test('wrong subject or goal fails before create and prompt',async()=>{for(const patch of [{subject:'synthetic:other'},{goal:'synthetic:other'}]){const h=host();await assert.rejects(submitNative(h.ctx,{...p,...patch},h.gate,new AbortController().signal),/synthetic only/);assert.equal(h.calls.length,0)}});
