/** Loopback demo with a single transaction per ledger command. Node.js >= 22.18. */
import {createServer} from 'node:http';
import {DatabaseSync} from 'node:sqlite';
import {readFile,mkdir} from 'node:fs/promises';
import {resolve,dirname,extname,sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import {handle,runEvent,apiPath} from './protocol.mjs';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const base=resolve(root,'dist');
const folder=resolve(process.env.DEMO_DIR || resolve(root,'.local'));
await mkdir(folder,{recursive:true});
const db=new DatabaseSync(resolve(folder,'pawstamp.sqlite'));
db.exec('PRAGMA journal_mode=WAL; PRAGMA busy_timeout=5000; CREATE TABLE IF NOT EXISTS books (id TEXT PRIMARY KEY, ledger TEXT NOT NULL, modified INTEGER NOT NULL)');
const find=db.prepare('SELECT ledger FROM books WHERE id = ?');
const store=db.prepare('INSERT OR REPLACE INTO books VALUES (?, ?, ?)');
const sweep=db.prepare('DELETE FROM books WHERE modified < ?');
sweep.run(Date.now()-30*86400000);
function atomic(key,cmd){
  db.exec('BEGIN IMMEDIATE');
  try{
    const before=find.get(key);
    const result=runEvent(before?JSON.parse(before.ledger):null,cmd);
    if(cmd && result.ok && !result.replay)store.run(key,JSON.stringify(result.book),Date.now());
    db.exec('COMMIT');
    return result;
  }catch(error){db.exec('ROLLBACK');throw error;}
}
const types={'.html':'text/html;charset=utf-8','.css':'text/css;charset=utf-8','.js':'text/javascript;charset=utf-8','.mjs':'text/javascript;charset=utf-8','.wasm':'application/wasm','.webp':'image/webp','.woff2':'font/woff2','.svg':'image/svg+xml','.json':'application/json','.txt':'text/plain;charset=utf-8','.bin':'application/octet-stream','.onnx':'application/octet-stream'};
const port=Number(process.env.PORT||4189);
const server=createServer(async(req,res)=>{
  try{
    if(!['127.0.0.1:'+port,'localhost:'+port].includes(req.headers.host))return res.writeHead(400).end();
    const url=new URL(req.url,'http://'+req.headers.host);
    if(url.pathname===apiPath){
      const request=new Request(url,{method:req.method,headers:req.headers,
        ...(['GET','HEAD'].includes(req.method)?{}:{body:req,duplex:'half'})});
      const response=await handle(request,atomic);
      res.writeHead(response.status,Object.fromEntries(response.headers));
      res.end(Buffer.from(await response.arrayBuffer()));return;
    }
    if(!['GET','HEAD'].includes(req.method))return res.writeHead(405).end();
    const name=decodeURIComponent(url.pathname==='/'?'/index.html':url.pathname);
    const dest=resolve(base,'.'+name);
    const type=types[extname(dest)];
    if(!dest.startsWith(base+sep)||!type)return res.writeHead(404).end();
    const bytes=await readFile(dest);
    res.writeHead(200,{'Content-Type':type,'X-Content-Type-Options':'nosniff',
      'Cache-Control':name.startsWith('/assets/')?'public,max-age=31536000,immutable':'no-cache',
      'Referrer-Policy':'no-referrer','Permissions-Policy':'camera=(), microphone=(), geolocation=()',
      'Content-Length':bytes.length});
    res.end(req.method==='HEAD'?undefined:bytes);
  }catch{res.writeHead(404).end('Missing resource');}
});
server.listen(port,'127.0.0.1',()=>console.log('Pawstamp sandbox on http://127.0.0.1:'+port));
function close(){server.close(()=>{db.close();process.exit(0)});}
process.on('SIGINT',close);process.on('SIGTERM',close);
