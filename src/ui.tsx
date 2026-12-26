import {useEffect,useId,useRef,useState,type ReactNode} from 'react';
import {ArrowRight,Check,Copy,Download,FileDown,Trash2,X} from 'lucide-react';
import {balances,exportRows,ringgit} from '../shared/ledger.mjs';
import {funds,type L,errorText} from './text';
import {album,type AlbumEntry,type Book,type Channel,type Receipt} from './storage';
import {download} from './artwork';
import {shareURL,loopback} from './Campaign';
import policy from './ml/policy.json';
import notices from './notices.txt?url';

export function Dialog({title,l,children,close,wide=false}:{title:string,l:L,children:ReactNode,close:()=>void,wide?:boolean}){
  const el=useRef<HTMLDialogElement>(null),id=useId();
  useEffect(()=>{
    const d=el.current!,before=document.body.style.overflow;
    d.showModal();document.body.style.overflow='hidden';
    return ()=>{d.close();document.body.style.overflow=before;};
  },[]);
  return <dialog ref={el} className={wide?'wide':''} aria-labelledby={id}
    onCancel={e=>{e.preventDefault();close();}} onClick={e=>{if(e.target===e.currentTarget)close();}}>
    <div className="dialog-inner">
      <div className="dialog-heading"><h2 id={id}>{title}</h2><button className="iconbtn" aria-label={l('Close','Tutup')} onClick={close}><X/></button></div>
      {children}
    </div>
  </dialog>;
}
export function Avatar({n}:{n:number}){return <span aria-hidden className={'avatar a'+n}/>;}
export function Money({amount,match,fee,net,l}:{amount:number,match:number,fee:number,net:number,l:L}){
  return <dl className="money">
    <div><dt>{l('Your gift','Sumbangan anda')}</dt><dd>{ringgit(amount)}</dd></div>
    <div><dt>{l('Sponsor match','Padanan penaja')}</dt><dd className="plus">+ {ringgit(match)}</dd></div>
    <div><dt>{l('Estimated card fee','Anggaran fi kad')}</dt><dd>− {ringgit(fee)}</dd></div>
    <div className="net"><dt>{l('To the fund','Untuk dana')}</dt><dd>{ringgit(net)}</dd></div>
  </dl>;
}
export function How({l}:{l:L}){
  return <div className="prose">
    <h3>{l('Choose a favourite photo.','Pilih foto kegemaran.')}</h3>
    <p>{l('Try one cat or dog in good light. The model cuts out your pet inside this browser. To isolate a smaller pet, open Adjust and choose Focus on a pet.','Cuba foto seekor kucing atau anjing dalam cahaya terang. Model memisahkan haiwan daripada latar dalam pelayar. Untuk memilih haiwan kecil, tekan Laras dan pilih Fokus pada haiwan.')}</p>
    <h3>{l('Dedicate a gift.','Beri sumbangan.')}</h3>
    <p>{l('Pick a Malaysian cause. A simulated sponsor matches up to RM 10 per successful gift while a RM 30 demo pool lasts. No clicks, views or downloads release funds.','Pilih dana di Malaysia. Penaja simulasi memadankan sehingga RM 10 bagi setiap sumbangan berjaya daripada dana demo RM 30. Klik, tontonan dan muat turun tidak menjana dana.')}</p>
    <h3>{l('Send it yourself.','Kirim sendiri.')}</h3>
    <p>{l('Download a high-resolution digital postcard or share it in your own messaging app. Your message and photo never go to our ledger. Saving to the album is optional and local to this browser.','Muat turun poskad digital beresolusi tinggi atau kongsi melalui aplikasi anda. Mesej dan foto tidak dihantar ke lejar. Album disimpan dalam pelayar ini sahaja jika anda memilihnya.')}</p>
    <details className="detail"><summary>{l('How the cutout works','Cara model berfungsi')}</summary>
      <p>{l('A MobileNetV3 encoder and a small decoder predict pet pixels. A second check compares the mask with its mirrored prediction before choosing a cutout or a frame. Small, obscured or multiple animals can be difficult.','Pengekod MobileNetV3 dan penyahkod kecil menganggar piksel haiwan. Semakan kedua membandingkan hasil dengan versi cermin sebelum memilih potongan atau bingkai. Haiwan kecil, terlindung atau berkumpulan lebih mencabar.')}</p>
      {policy.ready&&<p>{l(policy.facts,policy.factsMs)}</p>}
      <p>{l('Training uses Open Images with CC BY metadata and timm weights. Demo pictures and art are synthetic. Unaffiliated prototype for the PetFinder.my AI Fur Good challenge.','Latihan menggunakan Open Images dengan metadata CC BY dan pemberat timm. Foto demo dan ilustrasi adalah sintetik. Prototaip bebas untuk cabaran PetFinder.my AI Fur Good.')}</p>
      <a className="link" href={notices} download="pawstamp-notices.txt"><FileDown/>{l('Credits and licenses','Kredit dan lesen')}</a>
    </details>
    <details className="detail"><summary>{l('What is simulated?','Apa yang disimulasikan?')}</summary>
      <p>{l('All recipients, charges, matches, disbursements and refunds are demonstrations. The postcards are digital keepsakes only. Each browser has an independent ledger. No payment details, accounts, API keys or tax receipts are needed.','Semua penerima, caj, padanan, pengeluaran dan bayaran balik ialah demonstrasi. Poskad ini cenderamata digital sahaja. Setiap pelayar mempunyai lejar sendiri. Tiada maklumat pembayaran atau akaun diperlukan.')}</p>
    </details>
  </div>;
}
export function CampaignLink({l,fund}:{l:L,fund:string}){
  const [copied,set]=useState(false),[manual,setManual]=useState(false);
  if(location.protocol==='file:'||loopback)return <p className="subtle">{l('Online campaign links are available on a web deployment.','Pautan kempen tersedia dalam versi dalam talian.')}</p>;
  const url=shareURL(fund);
  return <div><button className="link" onClick={async()=>{try{await navigator.clipboard.writeText(url);set(true);}catch{setManual(true);}}}>
    {copied?<Check/>:<Copy/>}{copied?l('Fund link copied','Pautan disalin'):l('Copy fund link','Salin pautan dana')}</button>
    {manual&&<input aria-label={l('Fund link','Pautan dana')} readOnly value={url} onFocus={e=>e.target.select()}/>}</div>;
}
export function FundPanel({l,book,channel,onOpen,build}:{l:L,book:Book,channel:Channel|null,onOpen:(id:string)=>void,build:()=>void}){
  const b=balances(book);
  return <div className="prose">
    <p>{l('Illustrative funds only. This sandbox has its own RM 30 sponsor budget.','Contoh dana sahaja. Bajet penaja demo ini RM 30.')}</p>
    <button className="link kit-link" onClick={build}>{l('Create a campaign invitation','Cipta jemputan kempen')}<ArrowRight/></button>
    <div className="balance"><b>{l('Match remaining','Baki padanan')}</b><strong>{ringgit(b.remaining)}</strong></div>
    <progress max={3000} value={b.remaining} aria-label={l('Match remaining','Baki padanan')}/>
    {funds(l).map(f=><details className="fund-info" key={f.key}>
      <summary><Avatar n={f.photo}/><span><b>{f.title}</b><small>{f.tag}</small></span><strong>{ringgit(b.funds[f.key].pending+b.funds[f.key].sent)}</strong></summary>
      <p>{f.about}</p><CampaignLink l={l} fund={f.key}/>
    </details>)}
    <details className="detail"><summary>{l('Where would the money go?','Bagaimanakah dana disalurkan?')}</summary>
      <p>{l('A verified beneficiary or shelter partner would host checkout in its own account. A pre-funded sponsor adds up to RM 10 per confirmed gift. Card fees are modelled at 3% + RM 1. No platform cut. The partner checks expenses before releasing money to an individual rescuer.','Penerima atau rakan perlindungan yang disahkan akan mengendalikan bayaran melalui akaun sendiri. Penaja menambah sehingga RM 10 bagi setiap sumbangan yang disahkan. Anggaran fi kad ialah 3% + RM 1. Tiada fi platform. Rakan menyemak perbelanjaan sebelum membayar penyelamat.')}</p>
    </details>
    <h3>{l('Demo ledger','Lejar demo')}</h3>
    <p className="subtle">{!channel?l('Connecting to the ledger…','Menyambung ke lejar…'):channel==='server'?l('Server ledger for this browser. Inactive demo balances expire after 30 days.','Lejar pelayan bagi pelayar ini. Baki demo tidak aktif luput selepas 30 hari.'):channel==='memory'?l('Temporary ledger. It clears on refresh.','Lejar sementara. Hilang apabila dimuat semula.'):l('Local simulation on this device.','Simulasi setempat dalam peranti ini.')}</p>
    <dl className="money compact">
    {[[l('Gifts after refunds','Sumbangan bersih'),b.paid],[l('Sponsor used','Padanan digunakan'),b.matched],[l('Card fees','Fi kad'),b.fees],
      [l('Held for review','Menunggu semakan'),b.pending],[l('Paid out','Disalurkan'),b.sent],[l('Fee losses on refunds','Kos bayaran balik'),b.reversedFees]].map(([k,v])=>
        <div key={k}><dt>{k}</dt><dd>{ringgit(v)}</dd></div>)}
    </dl>
    <p className="subtle">{l('Declined payments','Bayaran ditolak')} · {b.declines}</p>
    {b.receipts.length===0&&<p>{l('No gifts yet. Start with a photo.','Belum ada sumbangan. Mulakan dengan foto.')}</p>}
    {b.receipts.map((r:Receipt)=><button className="receipt-row" key={r.id} onClick={()=>onOpen(r.id)}>
      <span>{funds(l).find(f=>f.key===r.fund)?.title}<small>{statusText(r.status,l)} · {r.id.slice(0,8)}</small></span>
      <b>{ringgit(r.status==='refunded'?0:r.net)}</b><ArrowRight/>
    </button>)}
    {book.events.length>0&&<button className="link export" onClick={()=>download(new Blob([exportRows(book)],{type:'text/csv'}),'pawstamp-demo-sen.csv')}><FileDown/>{l('Export ledger (CSV, sen)','Eksport lejar (CSV, sen)')}</button>}
  </div>;
}
function statusText(status:string,l:L){
  return status==='sent'?l('Paid out','Disalurkan'):status==='refunded'?l('Refunded','Dibayar balik'):l('Held for review','Menunggu semakan');
}
export function Audit({r,l,change,disabled,showAll}:{r:Receipt,l:L,change:(id:string,action:string)=>void,disabled:boolean,showAll:()=>void}){
  const [action,set]=useState('');
  return <div className="prose">
    <h3>{funds(l).find(f=>f.key===r.fund)?.title}</h3>
    <p className="subtle">{new Date(r.at).toLocaleString('en-MY')} · {r.id.slice(0,8)}</p>
    <div className="balance"><strong>{statusText(r.status,l)}</strong><span>{l('Simulation','Simulasi')}</span></div>
    {r.status==='refunded'?<p>{l('The gift and sponsor match were reversed. The operator absorbs the original card fee of ','Sumbangan dan padanan dibatalkan. Pengendali menanggung fi kad asal ')}{ringgit(r.fee)}.</p>:<Money {...r} l={l}/>}
    <p className="subtle">{l('Demo only. No payment was taken. This is not a tax receipt.','Demo sahaja. Tiada caj sebenar. Ini bukan resit cukai.')}</p>
    {r.status==='held'&&<details className="detail"><summary>{l('Test settlement or refund','Uji pengeluaran atau bayaran balik')}</summary>
      <p>{l('In a pilot only an authorized reviewer would release funds. A refund returns the match and leaves the original fee as an operator cost.','Dalam percubaan sebenar hanya penyemak sah boleh menyalurkan dana. Padanan dikembalikan apabila bayaran balik dibuat. Pengendali menanggung fi asal.')}</p>
      {action?<div className="inline spread"><button className="link" onClick={()=>set('')}>{l('Cancel','Batal')}</button>
        <button className="primary small" disabled={disabled} onClick={()=>change(r.id,action)}>{action==='pay'?l('Confirm demo payout','Sahkan pengeluaran demo'):l('Confirm demo refund','Sahkan bayaran balik demo')}</button></div>:
        <div className="inline spread">
          <button className="outline" onClick={()=>set('refund')}>{l('Demo refund','Bayaran balik demo')}</button>
          <button className="outline" onClick={()=>set('pay')}>{l('Demo payout','Bayaran demo')}</button>
        </div>}
    </details>}
    <button className="link export" onClick={showAll}>{l('All funds and entries','Semua dana dan rekod')}<ArrowRight/></button>
  </div>;
}
function MemoryImage({item,l,remove}:{item:AlbumEntry,l:L,remove:()=>void}){
  const [src,set]=useState(''),[asked,ask]=useState(false);
  useEffect(()=>{const u=URL.createObjectURL(item.card);set(u);return ()=>URL.revokeObjectURL(u);},[item]);
  return <article>{src&&<img src={src} alt={l('Saved postcard','Poskad tersimpan')}/>}
    <p className="subtle">{new Date(item.created).toLocaleDateString('en-MY',{dateStyle:'long'})}</p>
    <div className="inline spread">{asked?<><button className="link" onClick={()=>ask(false)}>{l('Cancel','Batal')}</button><button className="link" onClick={remove}>{l('Delete from album','Padam dari album')}</button></>:<>
    <button className="link" onClick={()=>download(item.card,'pawstamp-card.png')}><Download/>{l('Card','Kad')}</button>
    <button className="link" onClick={()=>download(item.stamp,'pawstamp.png')}>{l('Stamp','Setem')}</button>
    <button className="iconbtn" aria-label={l('Delete','Padam')} onClick={()=>ask(true)}><Trash2/></button></>}</div>
  </article>;
}
export function Album({l,close}:{l:L,close:()=>void}){
  const [entries,set]=useState<AlbumEntry[]|null>(null),[error,fail]=useState(false);
  useEffect(()=>{album('list').then(set).catch(()=>fail(true));},[]);
  if(error)return <p role="alert">{errorText('storage',l)}</p>;
  return <div className="prose">
    <p>{l('Saved in this browser only. Clearing site data removes these cards.','Hanya disimpan dalam pelayar ini. Memadam data laman akan memadam kad ini.')}</p>
    {!entries?<p>{l('Opening album…','Membuka album…')}</p>:
     entries.length?<div className="album-grid">{entries.map(item=><MemoryImage key={item.id} {...{item,l}} remove={()=>album('delete',item).then(set).catch(()=>fail(true))}/>)}</div>:
       <><h3>{l('Your album is empty.','Album masih kosong.')}</h3><p>{l('After a demo gift, choose “Add to album” to keep a card here.','Selepas sumbangan demo, pilih “Simpan ke album” untuk menyimpan kad.')}</p><button className="primary small" onClick={close}>{l('Back','Kembali')}</button></>}
  </div>;
}
