/** Optional black-box service tests. Run only on a fresh instance of the local demonstration. */
import assert from 'node:assert/strict';
import {randomUUID as uid} from 'node:crypto';
import {balances,exportRows} from '../shared/ledger.mjs';
const port=process.argv[2]||'4189';
assert(/^\d{4,5}$/.test(port));
const endpoint='http://127.0.0.1:'+port;
const key=uid();
async function request(command,book=key){
  const res=await fetch(endpoint+'/api/demo',{
    headers:{origin:endpoint,'x-pawstamp-book':book,...(command?{'content-type':'application/json'}:{})},
    method:command?'POST':'GET',body:command?JSON.stringify(command):undefined,
    signal:AbortSignal.timeout(12000),redirect:'error'
  });
  assert.equal(res.headers.get('x-pawstamp-demo'),'1','A demo API is required');
  assert.match(res.headers.get('Cache-Control'),/no-store/);
  const x=await res.json();
  if(![200,409].includes(res.status))throw Error(JSON.stringify([res.status,x.reason]));
  return x;
}
const gift=()=>({id:uid(),action:'gift',amount:2000,fund:'kopi',expected:1000});
const blank=await request(null);
assert.deepEqual(blank.book.events,[]);
const first=gift();
const repeated=await Promise.all(Array.from({length:6},()=>request(first)));
assert.equal(repeated.filter(v=>v.ok&&!v.replay).length,1);
assert.ok(repeated.every(v=>v.book.events.length===1));
const competing=await Promise.all(Array.from({length:4},()=>request(gift())));
assert.equal(competing.filter(x=>x.ok).length,2);
assert.equal(competing.filter(x=>x.reason==='requote').length,2);
const secondBook=await request(null,uid());
assert.equal(secondBook.book.events.length,0);
const b=await request(null);
assert.equal(balances(b.book).remaining,0);
assert.equal(balances(b.book).pending,8520);
const closes=await Promise.all(['pay','refund'].map(action=>request({id:uid(),action,target:first.id})));
assert.equal(closes.filter(v=>v.ok).length,1);
assert.equal(closes.filter(v=>v.reason==='closed').length,1);
const newState=(await request(null)).book;
const bal=balances(newState);
assert.equal(bal.pending,5680);
assert.equal(bal.receipts.length,3);
assert.equal(bal.receipts.find(e=>e.id===first.id).status,closes[0].ok?'sent':'refunded');
assert.equal((await request(first)).replay,true);
const csv=exportRows(newState);
assert.equal(csv.trim().split('\r\n').length,5);
const result={port:Number(port),sameCommandDeliveries:6,uniqueCredits:1,competingGifts:4,
  confirmed:2,requotes:2,competingPayoutRefund:2,closedOnce:true,bookIsolation:true,finalEvents:newState.events.length};
console.log(JSON.stringify(result));
