import {apply,balances,newBook,isId} from '../shared/ledger.mjs';
export const CODE='pawstamp-v1';
export type Book={v:number,events:any[]};
export type Receipt={id:string,at:number,fund:string,status:string,amount:number,fee:number,match:number,net:number,updated?:number};
export type Outcome={ok:boolean,reason:string,book:Book,replay:boolean};
export type Command={id:string,action:string,fund?:string,amount?:number,expected?:number,target?:string};
export type AlbumEntry={id:string,created:number,card:Blob,stamp:Blob};
export type Channel='server'|'local'|'memory';
export function uuid(){
  if(crypto.randomUUID) return crypto.randomUUID();
  const hex=Array.from(crypto.getRandomValues(new Uint8Array(16)),z=>z.toString(16).padStart(2,'0')).join('');
  return [hex.slice(0,8),hex.slice(8,12),hex.slice(12,16),hex.slice(16,20),hex.slice(20)].join('-');
}
let fallback:string|undefined;
export function bookKey(){
  try{
    let id=localStorage.getItem(CODE);
    if(!id||!isId(id)){id=uuid();localStorage.setItem(CODE,id);}
    return id;
  }catch{return fallback??=uuid();}
}
let pending:Promise<IDBDatabase>|null=null;
function db(){
  if(!pending){
    pending=new Promise<IDBDatabase>((ok,no)=>{
      const req=indexedDB.open(CODE,1);
      req.onupgradeneeded=()=>{
        req.result.createObjectStore('books');
        req.result.createObjectStore('album',{keyPath:'id'});
      };
      req.onsuccess=()=>{req.result.onversionchange=()=>{req.result.close();pending=null;};ok(req.result);};
      req.onerror=()=>no(req.error);req.onblocked=()=>no(Error('blocked'));
    }).catch(e=>{pending=null;throw e;});
  }
  return pending;
}
export async function album(action:'save'|'list'|'delete',item?:AlbumEntry){
  const database=await db();
  return new Promise<AlbumEntry[]>((resolve,reject)=>{
    const tx=database.transaction('album',action==='list'?'readonly':'readwrite');
    const store=tx.objectStore('album');
    if(action==='save'&&item)store.put(item);
    if(action==='delete'&&item)store.delete(item.id);
    const list=store.getAll();
    tx.oncomplete=()=>resolve((list.result as AlbumEntry[]).sort((a,b)=>b.created-a.created));
    tx.onerror=tx.onabort=()=>reject(Error('storage'));
  });
}
let volatileBook:Book=newBook();
async function localBook(cmd:Command|null,mem=false):Promise<Outcome>{
  if(mem){
    const res=cmd?apply(volatileBook,cmd):{ok:true,reason:'',replay:false,book:volatileBook};
    volatileBook=res.book;return res;
  }
  const database=await db(),key=bookKey();
  return new Promise((ok,no)=>{
    const tx=database.transaction('books','readwrite');
    let result:Outcome;
    const store=tx.objectStore('books');
    const req=store.get(key);
    req.onsuccess=()=>{
      const before=req.result||newBook();
      result=cmd?apply(before,cmd):{ok:true,book:before,replay:false,reason:''};
      if(cmd&&result.ok&&!result.replay)store.put(result.book,key);
    };
    tx.oncomplete=()=>ok(result);
    tx.onerror=tx.onabort=()=>no(Error('storage'));
  });
}
async function requestBook(cmd:Command|null):Promise<Outcome>{
  const response=await fetch(new URL('./api/demo',location.href),{
    method:cmd?'POST':'GET',credentials:'omit',
    ...(cmd?{body:JSON.stringify(cmd)}:{}),
    headers:{'X-Pawstamp-Book':bookKey(),...(cmd?{'Content-Type':'application/json'}:{})},
    cache:'no-store',signal:AbortSignal.timeout(9000)
  });
  if(response.headers.get('x-pawstamp-demo')!=='1')throw Error('static');
  const res=await response.json();
  if(!res.book)throw Error(res.reason||'unavailable');
  balances(res.book);
  return res;
}
let chosen:Channel|null=null;
let start:Promise<{mode:Channel,book:Book}>|null=null;
export async function begin(){
  if(!start)start=(async()=>{
    if(!__PORTABLE__&&!import.meta.env.DEV&&location.protocol!=='file:'){
      try{
        const r=await requestBook(null);
        chosen='server';
        return {book:r.book,mode:chosen};
      }catch(e){
        if((e as Error).message!=='static')throw e;
      }
    }
    try{
      const r=await localBook(null);
      chosen='local';
      return {book:r.book,mode:chosen};
    }catch{
      chosen='memory';
      return {book:volatileBook,mode:chosen};
    }
  })().catch(e=>{start=null;throw e;});
  return start;
}
export async function readLedger(){
  const initial=!start;
  const init=await begin();
  return {mode:init.mode,book:initial?init.book:(await transact(null)).book};
}
export async function transact(cmd:Command|null){
  await begin();
  return chosen==='server'?requestBook(cmd):localBook(cmd,chosen==='memory');
}
export const asReceipt=(book:Book,id:string)=>balances(book).receipts.find(r=>r.id===id) as Receipt|undefined;
