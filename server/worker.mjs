/** Cloudflare Workers + SQLite Durable Objects. Only the sandbox book is persisted. */
import { DurableObject } from 'cloudflare:workers';
import { handle,runEvent,reply } from './protocol.mjs';

export class DemoBook extends DurableObject {
  transact(command){
    const sql=this.ctx.storage.sql;
    return this.ctx.storage.transactionSync(()=>{
      sql.exec('CREATE TABLE IF NOT EXISTS book(id INTEGER PRIMARY KEY, doc TEXT NOT NULL, modified INTEGER NOT NULL)');
      const row=sql.exec('SELECT doc,modified FROM book WHERE id=1').toArray()[0];
      const expired=row && Date.now()-row.modified>30*86400000;
      if(expired)sql.exec('DELETE FROM book WHERE id=1');
      const result=runEvent(row&&!expired?JSON.parse(row.doc):null,command);
      if(command && result.ok && !result.replay)
        sql.exec('INSERT OR REPLACE INTO book VALUES (1,?,?)',JSON.stringify(result.book),Date.now());
      return result;
    });
  }
}
export default {
  async fetch(request,env){
    if(!new URL(request.url).pathname.startsWith('/api/'))return env.ASSETS.fetch(request);
    if(env.BURST){
      const key=request.headers.get('cf-connecting-ip')||'demo';
      const {success}=await env.BURST.limit({key});
      if(!success)return reply({ok:false,reason:'rate'},429);
    }
    return handle(request,(key,command)=>env.BOOKS.getByName(key).transact(command));
  }
};
