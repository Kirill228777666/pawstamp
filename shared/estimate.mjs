import {quote,POOL} from './ledger.mjs';
/** A separate campaign planning scenario. No stateful ledger writes. One completed gift per donor. */
export function estimate(gifts,amount,budget,overhead){
  const valid=(n,max)=>Number.isInteger(n)&&n>=0&&n<=max;
  if(!valid(gifts,1000)||!valid(budget,1000_00)||!valid(overhead,1000_00))throw new RangeError('scenario');
  const q=quote(amount,POOL);
  const fees=gifts*q.fee;
  const gross=gifts*amount;
  const match=Math.min(budget,q.match*gifts);
  const available=gross-fees+match;
  const balance=available-overhead;
  const breakEven=Math.ceil(overhead/(amount-q.fee));
  return {gross,fees,match,available,balance,breakEven};
}
