import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';import {observeCompleted} from './cold-observation.mjs';
const f=JSON.parse(readFileSync(new URL('./evidence/cold-native-fixture.json',import.meta.url),'utf8'));
test('actual native cold inbox at exact cursor proves completed not applied',()=>assert.equal(observeCompleted(f).status,'OBSERVED_COMPLETE_NOT_APPLIED'));
const cases=[
 ['queued projection',x=>x.projection.values.inbox['next-turn'].push({id:'queued'})],
 ['steering projection',x=>x.projection.values.inbox['next-step'].push({id:'steer'})],
 ['pending question',x=>x.after.pendingInput=['question']],
 ['live queue not empty',x=>x.after.queue=[{id:'queued'}]],
 ['missing projection',x=>delete x.projection],
 ['projection stale',x=>x.projection.asOfSeq--],
 ['migration hint',x=>x.projection.kind='migration-required'],
 ['moving cursor',x=>x.after.cursor++],
 ['truncated events',x=>x.history.hasMore=true],
 ['missing first event',x=>x.history.records.shift()],
 ['missing middle event',x=>x.history.records.splice(5,1)],
 ['wrong request',x=>x.packet.request_id='bad'],
 ['wrong request content',x=>x.packet.request.text='bad'],
 ['interrupted',x=>x.history.records.at(-1).event.data.reason.kind='interrupted'],
 ['unexpected model call',x=>x.modelAttempts=1],
 ['unexpected tool call',x=>x.toolAttempts=1],
 ['active session',x=>x.before.active=true],
 ['running session',x=>x.before.running=true]
];
for(const [name,mutate] of cases)test(name,()=>{const x=structuredClone(f);mutate(x);assert.equal(observeCompleted(x).status,'UNKNOWN')});
