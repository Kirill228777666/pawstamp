import {test} from 'node:test';
import assert from 'node:assert/strict';
import {POOL,apply,newBook,balances,quote,parseSen,exportRows} from '../shared/ledger.mjs';
import {handle,runEvent} from '../server/protocol.mjs';
const id=()=>crypto.randomUUID();
const gift=(patch={})=>({id:id(),action:'gift',amount:2000,expected:1000,fund:'kopi',...patch});
const reverse=(target,action='refund')=>({id:id(),target,action});
test('Every sen from RM 5 to RM 500 balances with full, partial and empty subsidy',()=>{
  for(let amount=500;amount<=50000;amount++)for(const r of [0,319,821,3000]){
    const q=quote(amount,r);
    assert.equal(q.fee,100+Number((BigInt(amount)*3n+50n)/100n));
    assert.equal(q.match,Math.min(amount,1000,r));
    assert.equal(amount+q.match,q.fee+q.net);
    assert.ok(q.net>0);
  }
  assert.deepEqual(quote(2000,3000),{amount:2000,fee:160,match:1000,net:2840});
});
test('Precise amounts only, valid decimal comma or point and no number coercion',()=>{
  for(const s of ['20e1','-10','0.01','5.555','1.8','5.','20..','501','500.01','4.99','RM 20',NaN,Infinity,'','+7','0012','.']) assert.equal(parseSen(s),null);
  for(const [x,y] of [['12.34',1234],[' 7 ',700],['5,1',510],['500',50000]])assert.equal(parseSen(x),y);
});
test('Only completed gifts count, even after 1,000 repeated deliveries',()=>{
  const cmd=gift(),a=apply(newBook(),cmd).book;
  for(let j=0;j<1000;j++)assert.equal(apply(a,cmd).book,a);
  assert.equal(apply(a,{...cmd,amount:4000}).reason,'conflict');
  const b=apply(a,gift({action:'decline'})).book;
  assert.equal(balances(b).matched,1000);
  assert.equal(balances(b).declines,1);
  assert.equal(balances(b).pending,2840);
});
test('Budget ceiling, stale quote, partial match and sponsor replenishment',()=>{
  let book=newBook();
  for(const amount of [2000,2000,570])book=apply(book,gift({amount,expected:Math.min(1000,amount)})).book;
  assert.equal(balances(book).remaining,430);
  assert.equal(apply(book,gift()).reason,'requote');
  book=apply(book,gift({expected:430})).book;
  assert.equal(balances(book).remaining,0);
  book=apply(book,gift({expected:0})).book;
  assert.equal(balances(book).matched,POOL);
  const a=apply(book,reverse(book.events[0].id)).book;
  assert.equal(balances(a).remaining,1000);
  assert.equal(balances(a).reversedFees,160);
  assert.equal(apply(a,reverse(a.events[0].id)).reason,'closed');
});
test('Payout cannot double count, refund only before demo settlement',()=>{
  const c=gift({fund:'luna'}),a=apply(newBook(),c).book;
  const pay=reverse(c.id,'pay'),b=apply(a,pay).book;
  assert.equal(balances(b).sent,2840); assert.equal(balances(b).pending,0);
  assert.equal(balances(b).funds.luna.sent,2840);
  assert.equal(apply(b,pay).replay,true);
  assert.equal(apply(b,reverse(c.id)).reason,'closed');
  assert.equal(apply(b,reverse(c.id,'pay')).reason,'closed');
});
test('Event limit and rejection before mutation',()=>{
  let book=newBook();
  for(const args of [{fund:'closed'}, {net:7},{amount:100.01},{amount:'1500'},{amount:null},{expected:0},{email:'ignored'},{action:'unknown'},{id:''}])
    assert.equal(apply(book,gift(args)).ok,false);
  for(let i=0;i<12;i++)book=apply(book,gift({action:'decline'}),0).book;
  assert.equal(apply(book,gift(),10).reason,'rate');
  assert.equal(balances(book).paid,0);
  assert.equal(apply(book,gift(),60010).ok,true);
});
test('10,000 mixed, reproducible demo events reconcile with the CSV and per-fund balances',()=>{
  let seed=147;
  const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  for(let j=0;j<250;j++){
    let b=newBook();
    for(let i=0;i<40;i++){
      const before=balances(b);
      const open=before.receipts.filter(r=>r.status==='held');
      const amount=500+Math.floor(rand()*49501);
      const c=rand()<.4&&open.length?reverse(open[Math.floor(rand()*open.length)].id,rand()<.5?'pay':'refund'):
        gift({amount,fund:['kopi','luna','network'][Math.floor(rand()*3)],action:rand()<.15?'decline':'gift',expected:Math.min(before.remaining,amount,1000)});
      const next=apply(b,c,i*8000);
      assert.equal(next.ok,true);
      b=next.book;
      assert.equal(apply(b,c,i*8000).replay,true);
    }
    const a=balances(b),v=exportRows(b).trim().split('\r\n').slice(1).map(r=>r.split(',').slice(5).map(Number));
    assert.deepEqual(v.reduce((t,line)=>line.map((n,k)=>t[k]+n),Array(6).fill(0)),[a.paid,a.matched,a.fees,a.pending,a.sent,a.reversedFees]);
    assert.equal(a.sent+a.pending,Object.values(a.funds).reduce((s,f)=>s+f.sent+f.pending,0));
    assert.ok(a.remaining>=0);
  }
});
test('HTTP JSON contract rejects oversized payloads and private fields',async()=>{
  const req=(body)=>new Request('https://localhost/api/demo',{method:'POST',headers:{'content-type':'application/json','x-pawstamp-book':id()},body});
  const tx=(_,cmd)=>runEvent(null,cmd);
  assert.equal((await handle(req(JSON.stringify(gift())),tx)).status,200);
  assert.equal((await handle(req(JSON.stringify(gift({photo:'x'}))),tx)).status,400);
  assert.equal((await handle(req('x'.repeat(800)),tx)).status,413);
});
