import {useEffect,useRef,useState} from 'react';
import {createRoot} from 'react-dom/client';
import {ArrowLeft,Image,ImagePlus,LockKeyhole,Menu,X} from 'lucide-react';
import {balances,newBook,FUNDS} from '../shared/ledger.mjs';
import {decodeFile,portrait,paperKit,resetPose,sample,type Design,type Kit,type Portrait} from './artwork';
import {byLanguage,defaults,errorText,funds,names,occasions} from './text';
import {readLedger,transact,asReceipt,uuid,type Book,type Channel,type Command} from './storage';
import {Studio} from './Studio';
import {Campaign,entryParams} from './Campaign';
import {Give,Done} from './Give';
import {Album,Audit,Avatar,Dialog,FundPanel,How} from './ui';
import mark from './art/mark.webp';
import hero from './art/hero.webp';
import './style.css';
import './compact.css';
import './campaign.css';

type Stage='home'|'studio'|'give'|'done';
type Panel='how'|'funds'|'album'|'menu'|'audit'|'discard'|'campaign'|null;
document.querySelector<HTMLLinkElement>('link[rel="icon"]')!.href=mark;
const ref=entryParams.get('fund')||'';
const occasionLink=entryParams.get('occasion')||'';
const indicated=FUNDS.includes(ref)?ref:'kopi';
function language(){
  try{return localStorage.getItem('pawstamp-language')==='ms';}catch{return false;}
}
const loadML=()=>import('./ml/inference');
function App(){
  const [ms,setMS]=useState(language),l=byLanguage(ms);
  const [stage,setStage]=useState<Stage>('home'),[panel,setPanel]=useState<Panel>(null);
  const [busy,setBusy]=useState(false),[busyPhoto,choosing]=useState(false);
  const [error,setError]=useState(''),[loadError,showError]=useState(''),[declined,fail]=useState(false);
  const [channel,setChannel]=useState<Channel|null>(null),[book,sync]=useState<Book>(newBook);
  const [occasion,setOccasion]=useState(occasions(l).some(o=>o.key===occasionLink)?occasionLink:'');
  const [invite,changeInvite]=useState(FUNDS.includes(ref)?ref:'');
  const [fund,pick]=useState(indicated),[receipt,setReceipt]=useState(''),[detail,show]=useState('');
  const [kit,setKit]=useState<Kit|null>(null),[pet,setPet]=useState<Portrait|null>(null);
  const [d,design]=useState<Design>({name:'',theme:0,message:defaults(l,occasion),pose:resetPose(false)});
  const picker=useRef<HTMLInputElement>(null),main=useRef<HTMLElement>(null);
  const skip=useRef<null|(()=>void)>(null),[canSkip,offer]=useState(false),readId=useRef(0);
  const changing=useRef(false),pending=useRef<Command|null>(null),hasStarted=useRef(false);
  const b=balances(book),r=asReceipt(book,receipt),a=asReceipt(book,detail);
  const full=kit&&pet?{kit,pet,d}:null;
  const dialog=(p:Panel)=>{setPanel(p);setError('');};
  function fetchBook(){
    const tick=++readId.current;
    readLedger().then(result=>{
      if(tick!==readId.current)return;
      setChannel(result.mode);sync(result.book);
      setError('');
    }).catch(()=>{if(tick===readId.current)setError('unavailable');});
  }
  useEffect(()=>{
    fetchBook();
    const update=()=>{if(!document.hidden&&!changing.current)fetchBook();};
    document.addEventListener('visibilitychange',update);
    return ()=>document.removeEventListener('visibilitychange',update);
  },[]);
  useEffect(()=>{
    document.documentElement.lang=ms?'ms':'en';
    document.title=l('Pawstamp · Digital postcards for animal care','Pawstamp · Poskad digital untuk haiwan');
    try{localStorage.setItem('pawstamp-language',ms?'ms':'en');}catch{}
  },[ms]);
  useEffect(()=>{
    if(!hasStarted.current){hasStarted.current=true;return;}
    window.scrollTo({top:0,behavior:'instant'});main.current?.focus({preventScroll:true});
  },[stage]);
  function next(v:Stage){setStage(v);setPanel(null);fail(false);showError('');setError('');}
  function restart(){
    if(changing.current)return;
    next('home');setPet(null);setKit(null);pick(invite||indicated);setReceipt('');pending.current=null;
    design({name:'',theme:0,message:defaults(l,occasion),pose:resetPose(false)});
  }
  function toggle(){
    if(d.message===defaults(l,occasion))design({...d,message:defaults(byLanguage(!ms),occasion)});
    setMS(!ms);
  }
  async function create(item:number|File){
    if(changing.current)return;
    changing.current=true;choosing(true);showError('');
    try{
      const ml=loadML().catch(()=>null);
      const [photo,art]=await Promise.all([
        typeof item==='number'?sample(item):decodeFile(item),
        paperKit().catch(()=>{throw Error('art');})
      ]);
      const canProceed=new Promise<null>(resolve=>{skip.current=()=>resolve(null);});
      const wait=setTimeout(()=>offer(true),2200);
      const limit=setTimeout(()=>skip.current?.(),60000);
      const result=await Promise.race([ml.then(m=>m?m.predict(photo):null).catch(()=>null),canProceed]);
      clearTimeout(wait);clearTimeout(limit);skip.current=null;offer(false);
      const newPet=portrait(photo,result);
      setPet(newPet);setKit(art);
      const replace=stage==='studio';
      design({pose:newPet.initial,name:typeof item==='number'?names[item]:(replace?d.name:''),
        theme:replace?d.theme:(typeof item==='number'?item:0),message:replace?d.message:defaults(l,occasion)});
      next('studio');
    }catch(e){const reason=(e as Error).message;showError(['size','type','dimensions','art'].includes(reason)?reason:'type');}
    finally{changing.current=false;choosing(false);}
  }
  async function execute(cmd:Command){
    if(changing.current)return;
    changing.current=true;readId.current++;setBusy(true);setError('');fail(false);
    const prev=pending.current;
    if(prev&&prev.fund===cmd.fund&&prev.target===cmd.target&&cmd.amount===prev.amount&&cmd.action===prev.action)cmd=prev;
    pending.current=cmd;
    try{
      const result=await transact(cmd);
      pending.current=null;readId.current++;sync(result.book);
      if(!result.ok){setError(result.reason);return;}
      if(cmd.action==='gift'){setReceipt(cmd.id);next('done');}
      if(cmd.action==='decline')fail(true);
    }catch(e){setError((e as Error).message);}
    finally{setBusy(false);changing.current=false;}
  }
  async function openLedger(){dialog('funds');fetchBook();}
  function inspect(id:string){show(id);dialog('audit');}
  function closePanel(){
    if(panel==='album')window.dispatchEvent(new Event('pawstamp-album'));
    setPanel(null);
  }
  const nav=<><button onClick={()=>dialog('how')}>{l('How it works','Cara guna')}</button><button onClick={openLedger}>{l('Funds','Dana')}</button>
    <button onClick={()=>dialog('album')}><Image/>{l('My album','Album saya')}</button></>;
  const labels={campaign:l('Campaign kit','Kit kempen'),menu:l('Menu','Menu'),how:l('How it works','Cara guna'),funds:l('Funds','Dana'),album:l('My album','Album saya'),audit:l('Demo receipt','Resit demo'),discard:l('Leave this card?','Tinggalkan kad ini?')};
  return <div className={'page '+(ms?'ms ':'en ')+stage}>
    <input type="file" className="sr" tabIndex={-1} aria-label={l('Photo file','Fail foto')} ref={picker}
      accept="image/png,image/jpeg,image/webp,.jpeg,.jpg,.webp,.png" onChange={e=>{
        const file=e.target.files?.[0];e.target.value='';if(file)create(file);
      }}/>
    <header>
      <button className="brand" aria-label="Pawstamp" onClick={()=>stage==='studio'||stage==='give'?dialog('discard'):restart()}>
        <img src={mark} alt=""/>Pawstamp</button>
      <nav className="desktop-nav" aria-label={l('Main','Utama')}>{nav}</nav>
      <button className="language" onClick={toggle} aria-label={'EN / BM — '+l('Tukar ke Bahasa Melayu','Switch to English')}>
        <span className={!ms?'active':''}>EN</span> / <span className={ms?'active':''}>BM</span></button>
      <button className="mobile-menu iconbtn" aria-label="Menu" onClick={()=>dialog('menu')}><Menu/></button>
    </header>
    <main ref={main} tabIndex={-1} aria-busy={busy||busyPhoto}>
      {(stage==='studio'||stage==='give')&&<button className="back" disabled={busy||busyPhoto}
        onClick={()=>stage==='studio'?dialog('discard'):next('studio')}><ArrowLeft/>{l('Back','Kembali')}</button>}
      {stage==='home'&&<div className="two start" onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();const f=e.dataTransfer.files[0];if(f)create(f);}}>
        <div className="intro">
          <h1>{l('Put your pet','Jadikan si')}<br/>{l('on a stamp.','comel setem.')}<br/><em>{l('Help a rescue.','Bantu haiwan.')}</em></h1>
          <p>{l('Make a digital postcard from a pet photo.','Cipta poskad digital daripada foto haiwan.')}<br className="break"/>{' '}{l('Your gift supports animal care in Malaysia.','Sumbangan anda membantu haiwan di Malaysia.')}</p>
          <button disabled={busyPhoto} className="primary photo" onClick={()=>picker.current?.click()}><ImagePlus/>{l('Choose a photo','Pilih foto')}</button>
          <div className="samples">
            <span>{l('Or try a sample','Atau cuba contoh')}</span>
            <div>{names.map((n,i)=><button key={i} disabled={busyPhoto} onClick={()=>create(i)}
              aria-label={l('Try ','Cuba ')+n} title={n}><Avatar n={i}/></button>)}</div>
          </div>
          {invite&&<p className="referral">{l('Invited to support ','Jemputan membantu ')}{funds(l).find(f=>f.key===invite)?.title}
            {occasion&&' · '+occasions(l).find(o=>o.key===occasion)?.title}</p>}
        </div>
        <div className="hero"><img fetchPriority="high" src={hero} alt={l('Golden retriever and Milo the ginger cat on Malaysian digital stamps','Anjing retriever dan Milo si kucing jingga di atas setem digital Malaysia')}/></div>
      </div>}
      {stage==='studio'&&full&&<Studio {...full} l={l} disabled={busyPhoto} setDesign={design} replace={setPet} choose={()=>picker.current?.click()} next={()=>{next('give');fetchBook();}}/>}
      {stage==='give'&&full&&<Give {...full} l={l} current={fund} select={v=>{pick(v);fail(false);setError('');}}
        open={openLedger} remaining={b.remaining} busy={busy} ready={!!channel} failed={declined} error={error}
        send={(amount,expected,decline)=>execute({id:uuid(),action:decline?'decline':'gift',amount,expected,fund})}/>}
      {stage==='done'&&full&&r&&<Done {...full} r={r} l={l} restart={restart} open={()=>inspect(receipt)}/>}
      {stage==='give'&&!channel&&<button className="link" onClick={fetchBook}>{l('Reconnect to demo','Sambung semula')}</button>}
      {busyPhoto&&<div role="status" className="loading"><span className="spinner"/>{l('Preparing your portrait on this device…','Menyediakan potret pada peranti ini…')}
        {canSkip&&<button className="skip" onClick={()=>skip.current?.()}>{l('Use frame now','Guna bingkai')}</button>}</div>}
      {loadError&&<div className="loading err" role="alert">{errorText(loadError,l)}
        <button aria-label={l('Dismiss','Tutup')} onClick={()=>showError('')}><X/></button></div>}
    </main>
    <footer><span><LockKeyhole/>{l('Photos stay on your device','Foto kekal pada peranti anda')}</span><button onClick={()=>dialog('how')}><i/>{l('Demo mode · No real charges','Mod demo · Tiada caj sebenar')}</button></footer>
    <div className="airmail" aria-hidden/>
    {panel&&<Dialog key={panel} close={closePanel} l={l} title={labels[panel]} wide={panel==='album'||panel==='campaign'}>
      {panel==='menu'&&<nav className="menu-list">{nav}</nav>}
      {panel==='how'&&<How l={l}/>}
      {panel==='album'&&<Album l={l} close={closePanel}/>}
      {panel==='funds'&&<FundPanel l={l} book={book} channel={channel} onOpen={inspect} build={()=>dialog('campaign')}/>}
      {panel==='campaign'&&<Campaign l={l} initial={fund} landing={stage==='home'&&!busyPhoto} onSetup={(f,t)=>{
        changeInvite(f);pick(f);setOccasion(t);closePanel();main.current?.focus();
      }}/>}
      {panel==='audit'&&a&&<Audit r={a} l={l} disabled={busy} showAll={openLedger} change={(target,action)=>execute({target,id:uuid(),action})}/>}
      {panel==='discard'&&<div className="prose"><p>{l('The current draft will close. Your album and demo receipts will stay.','Draf ini akan ditutup. Album dan resit demo anda akan kekal.')}</p><div className="inline spread"><button className="link" onClick={closePanel}>{l('Keep editing','Teruskan')}</button><button className="primary small" onClick={restart}>{l('Start over','Mula semula')}</button></div></div>}
      {error&&(panel==='funds'||panel==='audit')&&<p role="alert" className="notice">{errorText(error,l)}</p>}
    </Dialog>}
  </div>;
}
createRoot(document.getElementById('root')!).render(<App/>);
