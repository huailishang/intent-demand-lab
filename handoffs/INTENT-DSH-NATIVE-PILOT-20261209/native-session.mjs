// rc.5 native Session controller seam. No host bootstrap, no provider credentials,
// no server/listener, no direct model call. Only invoked by separately approved host.
// Gate must be implemented and independently accepted by host owner; absent gate -> stop.
export const PRESET='intent-semantic-pilot';
function requireTrue(x,msg){if(x!==true)throw Error(msg)}
function keys(p){return Object.fromEntries(['session_id','request_id','request_digest','observed_event'].map(k=>[k,p[k]]))}
export function finalText(records,requestId){
  const events=records.map(x=>{if(x?.type!=='event'||!x.event)throw Error('unknown event record');return x.event});
  if(events.some((e,i)=>i>0&&e.seq<=events[i-1].seq))throw Error('nonmonotonic history');
  if(events.some(e=>['tool/call','tool/result'].includes(e.type)))throw Error('tool event');
  const users=events.filter(e=>e.type==='user/message');
  if(users.length!==1||users[0].data?.source?.rpcId!==requestId)throw Error('request not uniquely bound');
  const starts=events.filter(e=>e.type==='turn/start'), ends=events.filter(e=>e.type==='turn/end');
  const replies=events.filter(e=>e.type==='assistant/message');
  if(starts.length!==1||ends.length!==1||replies.length!==1)throw Error('not one complete turn');
  const s=starts[0],a=replies[0],end=ends[0];
  if(!(s.seq<users[0].seq&&users[0].seq<a.seq&&a.seq<end.seq)||a.data?.turn!==s.data?.turn||end.data?.turn!==s.data?.turn||end.data?.reason?.kind!=='completed'||a.data?.interrupted)throw Error('not a bound completed turn');
  const content=a.data?.message?.content;
  if(!Array.isArray(content)||content.length!==1||content[0]?.type!=='text'||typeof content[0].text!=='string')throw Error('non-text response');
  const text=content[0].text;
  if(!text||Buffer.byteLength(text,'utf8')>131072)throw Error('response size');
  return text;
}
export async function submitNative(ctx,packet,gate,signal){
  // Gate is a trusted host precondition, not a field in the model/request payload.
  if(typeof gate?.assertHost!=='function'||typeof gate?.assertRole!=='function'||typeof gate?.assertBinding!=='function')throw Error('HOST_GATE_BLOCKED');
  requireTrue(await gate.assertHost(),'HOST_GATE_BLOCKED');
  if(packet.subject!=='synthetic:owner'||packet.goal!=='synthetic:document')throw Error('synthetic only');
  requireTrue(await gate.assertBinding(packet,'submit'),'BINDING_GATE_BLOCKED');
  const c=ctx.sessionController;
  const created=await c.create({sessionId:packet.session_id,cwd:gate.scratchCwd,agentPreset:PRESET});
  if(created.sessionId!==packet.session_id||created.agentPreset!==PRESET)throw Error('preset mismatch');
  const resolved=await c.resolveAgent(created.sessionId);
  if(!resolved?.agent||resolved.error)throw Error('agent missing');
  requireTrue(await gate.assertRole(resolved.agent),'ROLE_GATE_BLOCKED');
  if(ctx.tools.schemas(resolved.agent).length!==0)throw Error('nonempty tool surface');
  const before=await c.state({sessionId:created.sessionId},signal);
  if(before.running||before.pendingInput?.length||before.queue?.length)throw Error('not fresh idle session');
  // Existing user request only; role instruction is in preset, not an arbitrary tool payload.
  const ack=await c.prompt({sessionId:created.sessionId,requestId:packet.request_id,mode:'queue',content:[{type:'text',text:JSON.stringify(packet.request)}]},signal);
  if(ack.accepted!==true)throw Error('no admission');
  const waited=await c.wait({sessionId:created.sessionId,afterSeq:before.cursor,timeoutMs:180000,maxMessages:32},signal);
  if(waited.reason!=='idle'||waited.output?.truncated||waited.state?.running||waited.state?.pendingInput?.length||waited.state?.queue?.length)throw Error('UNKNOWN');
  const history=await c.events({address:{kind:'session',sessionId:created.sessionId},maxMessages:32},signal);
  if(history.hasMore)throw Error('truncated history');
  requireTrue(await gate.assertRole(resolved.agent),'ROLE_GATE_BLOCKED');
  if(ctx.tools.schemas(resolved.agent).length!==0)throw Error('nonempty tool surface');
  const text=finalText(history.records,packet.request_id);
  return {...keys(packet),status:'COMPLETED',tool_calls:0,text};
}
export async function queryNative(ctx,sessionId,requestId,gate,signal){
  if(typeof gate?.assertHost!=='function'||typeof gate?.assertBinding!=='function')throw Error('HOST_GATE_BLOCKED');
  requireTrue(await gate.assertHost(),'HOST_GATE_BLOCKED');
  requireTrue(await gate.assertBinding({session_id:sessionId,request_id:requestId},'query'),'BINDING_GATE_BLOCKED');
  // Passive only; no prompt, resume or follow activation.
  const c=ctx.sessionController;
  const history=await c.events({address:{kind:'session',sessionId},maxMessages:32},signal);
  if(history.hasMore)return 'UNKNOWN';
  const state=await c.state({sessionId},signal);
  try{finalText(history.records,requestId);return state.running?'UNKNOWN':'OBSERVED_COMPLETE_NOT_APPLIED'}catch{return 'UNKNOWN'}
}
export async function cancelNative(ctx,sessionId,gate){
  if(typeof gate?.assertHost!=='function'||typeof gate?.assertBinding!=='function'||typeof gate?.assertRevoked!=='function')throw Error('HOST_GATE_BLOCKED');
  requireTrue(await gate.assertHost(),'HOST_GATE_BLOCKED');
  requireTrue(await gate.assertBinding({session_id:sessionId},'cancel'),'BINDING_GATE_BLOCKED');
  requireTrue(await gate.assertRevoked(sessionId),'BUSINESS_NOT_REVOKED');
  // accepted != terminal.
  return ctx.sessionController.cancel({sessionId});
}
