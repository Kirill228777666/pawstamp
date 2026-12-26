import {useEffect,useRef,useState} from 'react';
import {ArrowRight,Check,Download,Image,Share2} from 'lucide-react';
import {quote,parseSen,ringgit,MATCH_CAP} from '../shared/ledger.mjs';
import {Stamp,Postcard,type ArtProps} from './Studio';
import {errorText,funds,type L} from './text';
import {shareURL,loopback,online} from './Campaign';
import {Avatar,CampaignLink,Dialog,Money} from './ui';
import {canvas,chatCopy,download,drawStamp,png,postcard} from './artwork';
import {album,type Receipt,type AlbumEntry} from './storage';
type GiftProps=ArtProps&{l:L,current:string,select:(id:string)=>void,open:()=>void,remaining:number,
  send:(amount:number,expected:number,decline:boolean)=>void,busy:boolean,ready:boolean,failed:boolean,error:string};
export function Give(props:GiftProps){
  const {kit,pet,d,l,current,select,open,remaining,send,busy,ready,failed,error}=props;
  const [picked,set]=useState(2000),[custom,edit]=useState('');
  const amount=picked||parseSen(custom);
  const q=amount?quote(amount,remaining):null;
  const help=remaining>=MATCH_CAP?l('A demo sponsor matches the first RM 10 per gift.','Penaja demo memadankan RM 10 pertama setiap sumbangan.'):
    remaining?l('The sponsor will match up to the remaining ','Baki padanan penaja ialah ')+ringgit(remaining)+'.':
    l('The demo sponsor pool is empty. The fund still receives your net gift.','Dana padanan demo habis. Sumbangan anda tetap membantu.');
  return <div className="two give">
    <div className="funds-side">
      <h1>{l('Choose a fund.','Pilih dana.')}</h1>
      <p>{l('Three sample funds. All gifts are simulated.','Tiga contoh dana. Semua sumbangan disimulasikan.')}</p>
      <fieldset className="fund-options" aria-label={l('Beneficiary','Penerima')}>
        {funds(l).map(f=><label key={f.key} className={'fund-line '+(f.key===current?'active':'')}>
          <input type="radio" name="fund" value={f.key} checked={f.key===current} disabled={busy} onChange={()=>select(f.key)}/>
          <Avatar n={f.photo}/>
          <span><b>{f.title}</b><small>{f.tag}</small></span>
        </label>)}
      </fieldset>
      <button className="link" onClick={open}>{l('View fund details','Lihat butiran dana')}<ArrowRight/></button>
    </div>
    <div className="gift-side">
      <div className="gift-heading"><h2>{l('Your gift','Sumbangan')}</h2><Stamp {...{kit,pet,d}} alt={d.name}/></div>
      <fieldset disabled={busy}>
        <legend className="sr">{l('Gift amount in ringgit','Nilai sumbangan dalam ringgit')}</legend>
        <div className="choice-row">
        {[1000,2000,4000].map(n=><button key={n} className="outline" aria-pressed={picked===n} onClick={()=>{set(n);edit('');}}>{ringgit(n,false)}</button>)}
        </div>
        <input aria-label={l('Other amount in ringgit','Jumlah lain dalam ringgit')} inputMode="decimal" autoComplete="off" maxLength={10} value={custom}
          placeholder={l('Other','Lain-lain')} onChange={e=>{edit(e.target.value);set(0);}}/>
      </fieldset>
      {q?<Money {...q} l={l}/>:<p className="notice" role="alert">{errorText('amount',l)}</p>}
      <p className="match" aria-live="polite">{help}</p>
      {failed&&<p role="status" className="notice">{l('Demo payment declined. No money or sponsor funds moved. You can try again.','Bayaran demo ditolak. Tiada dana dipindahkan. Sila cuba lagi.')}</p>}
      {error&&<p role="alert" className="notice">{errorText(error,l)}</p>}
      <button className="primary" disabled={!q||busy||!ready} onClick={()=>q&&send(q.amount,q.match,false)}>
        {busy?l('Recording…','Merekod…'):l('Simulate '+ringgit(amount||0,false)+' gift','Simulasi '+ringgit(amount||0,false))}<ArrowRight/></button>
      <button className="link decline" disabled={!q||busy||!ready} onClick={()=>q&&send(q.amount,q.match,true)}>{l('Test a declined payment','Uji bayaran ditolak')}</button>
    </div>
  </div>;
}
type DoneProps=ArtProps&{l:L,r:Receipt,open:()=>void,restart:()=>void};
export function Done({kit,pet,d,l,r,open,restart}:DoneProps){
  const [saved,setSaved]=useState(false),[share,showShare]=useState(false),[error,setError]=useState('');
  const [chat,setChat]=useState<Blob|null>(null);
  const [files,ready]=useState<AlbumEntry|null>(null);
  const [notice,setNotice]=useState('');
  const previous=useRef(r.id);
  const fund=funds(l).find(f=>f.key===r.fund)!;
  useEffect(()=>{
    let live=true;
    if(previous.current!==r.id){setSaved(false);previous.current=r.id;}
    const task=setTimeout(async()=>{
      try{
        const stamp=drawStamp(canvas(1,1),kit,pet,d,2);
        const card=postcard(kit,stamp,d.message,2);
        const [a,b,lite]=await Promise.all([png(stamp),png(card),chatCopy(card).catch(()=>null)]);
        stamp.width=1;card.width=1;
        if(live){setChat(lite);ready({id:r.id,created:r.at,card:b,stamp:a});}
      }catch{if(live)setError('art');}
    },30);
    return ()=>{live=false;clearTimeout(task);};
  },[kit,pet,d,r.id,r.at]);
  useEffect(()=>{
    if(!saved)return;
    const update=()=>album('list').then(v=>setSaved(v.some(it=>it.id===r.id))).catch(()=>{});
    window.addEventListener('pawstamp-album',update);
    return ()=>window.removeEventListener('pawstamp-album',update);
  },[saved,r.id]);
  function saveFile(stamp:boolean){
    if(!files)return;
    download(stamp?files.stamp:files.card,stamp?'pawstamp.png':'pawstamp-card.png');
    setNotice(stamp?l('Stamp download started.','Muat turun setem dimulakan.'):l('Postcard download started.','Muat turun poskad dimulakan.'));
  }
  async function shareFile(){
    if(!files)return;
    try{
      const data:ShareData={files:[chat?new File([chat],'pawstamp-card.jpg',{type:chat.type}):new File([files.card],'pawstamp-card.png',{type:'image/png'})],
        title:'Pawstamp',text:l('A little love from ','Sedikit kasih daripada ')+d.name+
          (online&&!loopback?' · '+shareURL(r.fund):'')};
      if(navigator.share&&navigator.canShare?.(data)){await navigator.share(data);return;}
    }catch(e){if((e as Error).name==='AbortError')return;}
    setNotice('');showShare(true);
  }
  async function saveAlbum(){
    if(!files)return;
    try{await album('save',files);setSaved(true);setError('');setNotice(l('Added to your album on this device.','Disimpan dalam album pada peranti ini.'));}
    catch{setError('storage');}
  }
  return <div className="two done">
    <div className="finished">
      <Postcard {...{kit,pet,d}} alt={l('Your postcard','Poskad anda')}/>
      <div className="inline file-buttons">
        <button className="link" disabled={!files} onClick={()=>saveFile(true)}><Download/>{l('Save stamp only','Simpan setem')}</button>
        <button className="link" disabled={!files||saved} onClick={saveAlbum}>{saved?<Check/>:<Image/>}{saved?l('Added to album','Dalam album'):l('Add to album','Simpan ke album')}</button>
      </div>
    </div>
    <div className="receipt">
      <h1>{l('Ready to send.','Sedia dikirim.')}</h1>
      {r.status==='refunded'?<p>{l('This demo gift was refunded. The postcard is still yours.','Sumbangan demo dipulangkan. Poskad ini masih milik anda.')}</p>:
       <p>{l('Your simulated gift would send','Sumbangan simulasi anda menyalurkan')}<em>{ringgit(r.net)}</em>{l('to ','kepada ')}{fund.title}.</p>}
      <button className="link" onClick={open}>{l('View demo receipt','Lihat resit demo')}</button>
      <div className="inline save-actions"><button className="primary" disabled={!files} onClick={()=>saveFile(false)}><Download/>{l('Save postcard','Simpan poskad')}</button>
        <button className="outline" disabled={!files} onClick={shareFile}><Share2/>{l('Share','Kongsi')}</button></div>
      <button className="link" onClick={restart}>{l('Make another','Buat lagi')}<ArrowRight/></button>
      <div role="status" className="subtle">{error?errorText(error,l):notice}</div>
    </div>
    {share&&<Dialog l={l} close={()=>showShare(false)} title={l('Share your postcard','Kongsi poskad anda')}>
      <div className="prose"><p>{l('Save the image and attach it in your favourite chat. The optional fund link contains no photo, message or gift amount.','Simpan imej dan lampirkan dalam aplikasi pilihan anda. Pautan dana tidak mengandungi foto, mesej atau jumlah sumbangan.')}</p>
      <div className="inline chat-actions">
      {chat&&<button className="primary small" onClick={()=>download(chat,'pawstamp-card.jpg')}><Download/>{l('Chat JPG','JPG sembang')} · {Math.ceil(chat.size/1000)} KB</button>}
      <button className={chat?'link':'primary small'} onClick={()=>saveFile(false)}><Download/>{l('Full PNG','PNG penuh')}</button>
      </div>
      <CampaignLink l={l} fund={r.fund}/><p className="subtle" role="status">{notice}</p></div>
    </Dialog>}
  </div>;
}
