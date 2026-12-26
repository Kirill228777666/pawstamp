/**
 * Pawstamp's bounded demo ledger. All money is integer sen.
 * No contact, name, message, image or raw payment data enters this module.
 */
export const POOL = 3000;
export const MATCH_CAP = 1000;
export const MIN_GIFT = 500;
export const MAX_GIFT = 50000;
export const FUNDS = ['kopi', 'luna', 'network'];
export const EVENT_LIMIT = 90;
export const WINDOW_MS = 60_000;
export const MAX_EVENTS_PER_WINDOW = 12;
const uuid = /^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/;
export function isId(id) { return typeof id==='string' && uuid.test(id); }
export function newBook() { return { v: 1, events: [] }; }
export function parseSen(text) {
  if(typeof text !== 'string') return null;
  const m = /^(0|[1-9]\d{0,2})(?:[.,](\d{1,2}))?$/.exec(text.trim());
  if(!m) return null;
  const value = Number(m[1])*100 + Number((m[2]||'').padEnd(2,'0'));
  return value >= MIN_GIFT && value <= MAX_GIFT ? value : null;
}
export function ringgit(n, full=true) {
  if(!Number.isSafeInteger(n)) return '—';
  return `RM ${(n/100).toFixed(full||n%100?2:0)}`;
}
export function quote(amount, remaining) {
  if(!Number.isSafeInteger(amount) || amount<MIN_GIFT || amount>MAX_GIFT ||
    !Number.isSafeInteger(remaining) || remaining<0 || remaining>POOL) throw new RangeError('amount');
  const match = Math.min(amount, MATCH_CAP, remaining);
  // Domestic card planning tariff, rounded half-up to one sen.
  const fee = 100 + Math.floor((amount*3 + 50)/100);
  return {amount, fee, match, net: amount - fee + match};
}
export function balances(book) {
  const receipts = new Map();
  let paid=0, matched=0, fees=0, reversedFees=0, pending=0, sent=0, declines=0;
  const funds = Object.fromEntries(FUNDS.map(k=>[k,{pending:0, sent:0, gifts:0}]));
  for(const e of book.events) {
    if(e.action==='decline'){ declines++; continue; }
    if(e.action==='gift'){
      const q=quote(e.amount,POOL-matched);
      if(q.match!==e.expected || receipts.has(e.id)) throw new Error('inconsistent');
      receipts.set(e.id,{...q,id:e.id,at:e.at,fund:e.fund,status:'held'});
      paid+=q.amount;matched+=q.match;fees+=q.fee;
      pending+=q.net;funds[e.fund].pending+=q.net;funds[e.fund].gifts++;
      continue;
    }
    const r=receipts.get(e.target);
    if(!r || r.status!=='held') throw new Error('inconsistent');
    pending-=r.net;
    funds[r.fund].pending-=r.net;
    if(e.action==='refund'){
      paid-=r.amount; matched-=r.match;
      reversedFees+=r.fee;
      funds[r.fund].gifts--;
      r.status='refunded';
    }else if(e.action==='pay'){
      sent+=r.net;funds[r.fund].sent+=r.net;
      r.status='sent';
    }else throw new Error('unknown');
    r.updated=e.at;
  }
  if(matched>POOL || matched<0 || pending<0 || paid+matched+reversedFees!==pending+sent+fees)
    throw new Error('unbalanced');
  return {funds,paid,matched,fees,reversedFees,pending,sent,declines,remaining:POOL-matched,receipts:[...receipts.values()].reverse()};
}
export function apply(book, command, now=Date.now()) {
  const fail=(reason,status=400)=>({ok:false,reason,status,book,replay:false});
  if(!command || Array.isArray(command) || !isId(command.id)) return fail('invalid');
  const {id,action}=command;
  const charge=action==='gift'||action==='decline';
  if(!charge && action!=='refund' && action!=='pay') return fail('invalid');
  const keys=charge?['action','id','fund','amount','expected']:['action','id','target'];
  if(Object.keys(command).length!==keys.length || keys.some(k=>!Object.hasOwn(command,k)))return fail('invalid');
  const previous=book.events.find(e=>e.id===id);
  if(previous) {
    if(keys.some(k=>previous[k]!==command[k]))return fail('conflict',409);
    return {ok:true,status:200,book,replay:true,reason:''};
  }
  if(book.events.length>=EVENT_LIMIT || (charge && book.events.length>=EVENT_LIMIT/2))return fail('full',429);
  if(book.events.filter(e=>now-e.at<WINDOW_MS).length>=MAX_EVENTS_PER_WINDOW)return fail('rate',429);
  const state=balances(book);
  if(charge){
    if(!FUNDS.includes(command.fund))return fail('invalid');
    let q;
    try{q=quote(command.amount,state.remaining);}catch{return fail('amount');}
    if(q.match!==command.expected)return fail('requote',409);
  }else{
    const r=state.receipts.find(e=>e.id===command.target);
    if(!r || r.status!=='held')return fail('closed',409);
  }
  const next={v:1,events:[...book.events,{...command,at:now}]};
  balances(next);
  return {ok:true,status:200,book:next,replay:false,reason:''};
}
export function exportRows(book){
  const header='demo_event_utc,event_id,action,gift_id,fund,donor_delta_sen,sponsor_delta_sen,fee_sen,held_delta_sen,settled_delta_sen,operator_loss_sen';
  const all=balances(book).receipts;
  return [header,...book.events.map(e=>{
    const r=all.find(g=>g.id===(e.target||e.id));
    const v=e.action==='decline'?[0,0,0,0,0,0]:e.action==='gift'?[r.amount,r.match,r.fee,r.net,0,0]:
        e.action==='refund'?[-r.amount,-r.match,0,-r.net,0,r.fee]:[0,0,0,-r.net,r.net,0];
    return [new Date(e.at).toISOString(),e.id,e.action,e.target||e.id,r?.fund||e.fund,...v].join(',');
  })].join('\r\n')+'\r\n';
}
