import {useEffect,useRef,useState} from 'react';
import {ArrowRight,Check,Copy,Download,ExternalLink} from 'lucide-react';
import {Planner} from './Planner';
import QRCode from 'qrcode-generator';
import {download,png} from './artwork';
import {funds,occasions,type L} from './text';
import {FUNDS} from '../shared/ledger.mjs';

export const entryParams=new URL(location.href).searchParams;
export const online=['https:','http:'].includes(location.protocol);
export const loopback=['localhost','127.0.0.1','[::1]'].includes(location.hostname);
export function shareURL(fund:string,occasion?:string){
  if(!online)return '';
  const u=new URL(location.href);
  u.search='';u.hash='';u.username='';u.password='';
  if(FUNDS.includes(fund))u.searchParams.set('fund',fund);
  if(occasion&&['birthday','home','remember','thanks'].includes(occasion))u.searchParams.set('occasion',occasion);
  return u.href;
}
function makeQR(c:HTMLCanvasElement,url:string){
  const code=QRCode(0,'M');
  code.addData(url,'Byte');code.make();
  const n=code.getModuleCount(),pad=4,scale=14;
  c.width=c.height=(n+2*pad)*scale;
  const g=c.getContext('2d')!;
  g.fillStyle='#fff';g.fillRect(0,0,c.width,c.height);g.fillStyle='#112239';
  for(let y=0;y<n;y++)for(let x=0;x<n;x++)if(code.isDark(y,x))
    g.fillRect((x+pad)*scale,(y+pad)*scale,scale,scale);
}
type Props={l:L,initial:string,onSetup:(f:string,occasion:string)=>void,landing:boolean};
export function Campaign({l,initial,onSetup,landing}:Props){
  const [fund,setFund]=useState(initial),[theme,setTheme]=useState('birthday');
  const [feedback,say]=useState(''),[manual,copyByHand]=useState(false),[error,setError]=useState(false);
  const el=useRef<HTMLCanvasElement>(null);
  const f=funds(l).find(c=>c.key===fund)!,occ=occasions(l).find(c=>c.key===theme)!;
  const url=shareURL(fund,theme);
  const caption=l(`Create a ${occ.invite} postcard for ${f.title}. Try a demo gift in Pawstamp. No real charge.`,
    `Cipta poskad ${occ.invite} untuk ${f.title}. Cuba sumbangan demo Pawstamp. Tiada caj sebenar.`);
  useEffect(()=>{
    say('');copyByHand(false);setError(false);
    if(url&&el.current){try{makeQR(el.current,url);}catch{setError(true);}}
  },[url,fund,theme]);
  async function copy(){
    try{await navigator.clipboard.writeText(caption+'\n'+url);say(l('Invitation copied.','Jemputan disalin.'));}
    catch{copyByHand(true);}
  }
  async function qr(){
    if(!el.current)return;
    try{download(await png(el.current),'pawstamp-'+fund+'-'+theme+'.png');say(l('QR download started.','Muat turun QR dimulakan.'));}
    catch{setError(true);}
  }
  return <div className="kit">
    <p>{l('Pick an occasion for a shelter newsletter or group chat. Visitors can change the fund and message.','Pilih tema untuk surat berita atau sembang kumpulan. Pengunjung boleh menukar dana dan mesej.')}</p>
    <div className="kit-selects">
      <label>{l('Fund','Dana')}<select value={fund} onChange={e=>setFund(e.target.value)}>
        {funds(l).map(f=><option key={f.key} value={f.key}>{f.title}</option>)}
      </select></label>
      <label>{l('Occasion','Tema')}<select value={theme} onChange={e=>setTheme(e.target.value)}>
        {occasions(l).map(o=><option key={o.key} value={o.key}>{o.title}</option>)}
      </select></label>
    </div>
    <div className={'invitation '+(!url?'no-code':'')}>
      <div>
        <h3>{f.title}</h3>
        <p>{caption}</p>
        <p className="subtle">{l('Suggested greeting','Cadangan ucapan')} · “{occ.message}”</p>
      </div>
      {url&&<canvas role="img" aria-label={l('QR code for the demo invitation','Kod QR jemputan demo')} ref={el} hidden={error}/>}
    </div>
    {url?<><a className="outgoing" href={url} target="_blank" rel="noopener noreferrer">{url} <ExternalLink size={16}/></a>
      {loopback&&<p className="subtle">{l('Local test link. Deploy to HTTPS before sharing with another device.','Pautan ujian setempat. Lancarkan melalui HTTPS sebelum berkongsi dengan peranti lain.')}</p>}
      <div className="inline spread"><button className="link" onClick={copy}><Copy/>{l('Copy invitation','Salin jemputan')}</button>
      {!error&&<button className="link" onClick={qr}><Download/>{l('Save QR','Simpan QR')}</button>}</div>
      {manual&&<textarea readOnly value={caption+'\n'+url} rows={4} aria-label={l('Invitation text','Teks jemputan')} onFocus={e=>e.target.select()}/>}
      {error&&<p className="notice">{l('QR unavailable. Use the link above.','QR tidak tersedia. Gunakan pautan di atas.')}</p>}
      <p className="subtle">{l('Links contain only a fund and occasion. A visit never earns a match.','Pautan hanya mengandungi dana dan tema. Lawatan tidak mendapat padanan.')}</p></>:
      <p className="subtle">{l('This file runs offline. Web deployments also create links and QR codes.','Fail ini berfungsi di luar talian. Versi web juga menyediakan pautan dan kod QR.')}</p>}
    {landing?<button className="primary small" onClick={()=>onSetup(fund,theme)}>{l('Try this invitation','Cuba jemputan')}<ArrowRight/></button>:
      <p className="subtle">{l('Open the kit from the home screen to try an invitation here.','Buka kit dari halaman utama untuk mencuba jemputan di sini.')}</p>}
    <Planner l={l}/>
    <div className="subtle" role="status">{feedback&&<><Check size={16}/> {feedback}</>}</div>
  </div>;
}
