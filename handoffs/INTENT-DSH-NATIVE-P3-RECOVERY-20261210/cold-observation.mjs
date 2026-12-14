// Strict cold observation contract. Native events and sequenced projections supplied by trusted host.
import {isDeepStrictEqual} from 'node:util';
import {finalTextRc5} from '../INTENT-DSH-NATIVE-FUNCTION-SMOKE-20261210/receipt-rc5.mjs';
export function observeCompleted({before,after,history,projection,packet,modelAttempts,toolAttempts}){
 const result={status:'UNKNOWN',sessionId:packet.session_id,requestId:packet.request_id};
 try{
  const idle=s=>s?.active===false&&s.running===false&&(s.queue===null||isDeepStrictEqual(s.queue,[]))&&isDeepStrictEqual(s.pendingInput,[])&&Number.isSafeInteger(s.cursor);
  if(!idle(before)||!idle(after)||before.cursor!==after.cursor||history?.hasMore!==false||modelAttempts!==0||toolAttempts!==0)return result;
  const records=history.records;
  if(records?.[0]?.event?.seq!==0)return result;
  const end=records.at(-1)?.event;
  if(end?.type!=='turn/end'||end.seq!==after.cursor)return result;
  if(finalTextRc5(records,packet.request_id,packet.request)!==packet.fixed_response)return result;
  if(projection?.kind!=='sequenced'||projection.asOfSeq!==after.cursor||!isDeepStrictEqual(projection.values?.inbox,{'next-turn':[],'next-step':[]}))return result;
  return {...result,status:'OBSERVED_COMPLETE_NOT_APPLIED',terminalReason:end.data.reason.kind,turn:end.data.turn,cursor:end.seq};
 }catch{return result}
}
