import test from 'node:test';
import assert from 'node:assert/strict';
import {estimate} from '../shared/estimate.mjs';
test('The campaign planner agrees with the notebook in sen, including losses and caps',()=>{
  const base=estimate(20,2000,0,4000);
  assert.deepEqual(base,{gross:40000,fees:3200,match:0,available:36800,balance:32800,breakEven:3});
  assert.equal(estimate(20,2000,10000,4000).available,46800);
  assert.equal(estimate(0,2000,10000,4000).balance,-4000);
  assert.equal(estimate(5,2000,10000,4000).match,5000);
  assert.equal(estimate(2,500,10000,4000).match,1000);
  for(const amount of [500,1000,2000,2199,4000,50000])for(const cap of [0,1550,10000]){
    let last=-1;
    for(let n=0;n<=1000;n++){
      const d=estimate(n,amount,cap,7000);
      assert.ok(d.match<=cap && d.available>last);
      assert.equal(d.balance,d.gross-d.fees+d.match-7000);
      if(!cap)assert.equal(d.balance>=0,n>=d.breakEven);
      last=d.available;
    }
  }
  for(const bad of [2.4,-5,'10',Infinity,NaN,1001])assert.throws(()=>estimate(bad,2000,0,4000));
});
