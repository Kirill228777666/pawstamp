import { newBook, apply, isId } from '../shared/ledger.mjs';
export const apiPath='/api/demo';
export function reply(result,status=result.status||200){
  return Response.json(result,{status,headers:{
    'Cache-Control':'no-store, private', 'X-Content-Type-Options':'nosniff',
    'Referrer-Policy':'no-referrer', 'X-Pawstamp-Demo':'1'
  }});
}
export function runEvent(before,cmd){
  const book=before||newBook();
  return cmd===null ? {book,ok:true,reason:'',status:200,replay:false} : apply(book,cmd);
}
export async function handle(request,transact) {
  const fail=(reason,status)=>reply({ok:false,reason},status);
  const url=new URL(request.url);
  if(url.pathname!==apiPath||url.search)return fail('missing',404);
  if(request.method!=='GET'&&request.method!=='POST')return fail('method',405);
  const key=request.headers.get('x-pawstamp-book');
  if(!isId(key))return fail('invalid',400);
  const source=request.headers.get('sec-fetch-site');
  if(source && !['same-origin','none'].includes(source))return fail('origin',403);
  let command=null;
  if(request.method==='POST') {
    if(request.headers.get('origin') && request.headers.get('origin')!==url.origin)return fail('origin',403);
    if(request.headers.get('content-type')!=='application/json')return fail('format',415);
    if(Number(request.headers.get('content-length'))>768)return fail('size',413);
    try {
      const reader=request.body.getReader();
      let bytes=0,raw='';
      const decoder=new TextDecoder('utf-8',{fatal:true});
      for(;;){
        const {done,value}=await reader.read();
        if(done)break;
        bytes+=value.length;
        if(bytes>768){await reader.cancel();return fail('size',413);}
        raw+=decoder.decode(value,{stream:true});
      }
      command=JSON.parse(raw+decoder.decode());
      if(!command || Array.isArray(command) || typeof command!=='object')return fail('invalid',400);
    }catch{return fail('invalid',400);}
  }
  try{
    const result=await transact(key,command);
    return reply(result);
  }catch{return fail('unavailable',503);}
}
