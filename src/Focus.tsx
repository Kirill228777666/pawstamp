import {useLayoutEffect,useRef,useState} from 'react';
import {ArrowLeft,Check,Scan,Undo2} from 'lucide-react';
import {cropbox} from '../shared/focus.mjs';
import {canvas,portrait,resetPose,type Portrait,type Design,type Kit} from './artwork';
import {Dialog} from './ui';
import type {L} from './text';
import './focus.css';

type Props={pet:Portrait,d:Design,kit:Kit,l:L,close:()=>void,choose:(p:Portrait)=>void,
  renderStamp:(p:Portrait)=>React.ReactNode};
export function Focus({pet,l,close,choose,renderStamp}:Props){
  const first=pet.original||pet;
  const image=first.image;
  const ref=useRef<HTMLCanvasElement>(null);
  const [zoom,setZoom]=useState(2);
  const [centre,move]=useState({x:.5,y:.5});
  const [working,run]=useState(false),[candidate,set]=useState<Portrait|null>(null);
  const {x,y,width,height}=cropbox(image.width,image.height,centre.x,centre.y,zoom);
  useLayoutEffect(()=>{
    const c=ref.current;
    if(!c||candidate)return;
    const k=Math.min(1,1120/Math.max(image.width,image.height));
    c.width=Math.round(k*image.width);c.height=Math.round(k*image.height);
    const g=c.getContext('2d')!;
    const scale=c.width/image.width;
    g.scale(scale,c.height/image.height);
    g.drawImage(image,0,0);
    g.fillStyle='rgba(12,26,38,.51)';
    g.beginPath();g.rect(0,0,image.width,image.height);g.rect(x,y,width,height);g.fill('evenodd');
    const line=2.3*Math.max(c.width,c.height)/445/scale;
    g.strokeStyle='white';g.lineWidth=line;g.strokeRect(x+line/2,y+line/2,width-line,height-line);
    g.strokeStyle='#ffcb6b';g.lineWidth=line*2.15;
    for(const sx of [-1,1]) for(const sy of [-1,1]){
      const px=sx===1?x+line:x+width-line,py=sy===1?y+line:y+height-line;
      const arm=Math.min(width,height)*.125;
      g.beginPath();g.moveTo(px+arm*sx,py);g.lineTo(px,py);g.lineTo(px,py+arm*sy);g.stroke();
    }
  },[image,x,y,width,height,candidate]);
  function tap(e:React.PointerEvent<HTMLCanvasElement>){
    if(working)return;
    const b=e.currentTarget.getBoundingClientRect();
    const bound=(n:number)=>Math.max(0,Math.min(1,n));
    move({x:bound((e.clientX-b.left)/b.width),y:bound((e.clientY-b.top)/b.height)});
  }
  async function check(){
    if(working)return;
    run(true);
    try{
      const area=canvas(width,height);
      area.getContext('2d')!.drawImage(image,x,y,width,height,0,0,width,height);
      let result=null;
      if(pet.report||first.report){
        try{result=await (await import('./ml/inference')).predict(area);}catch{}
      }
      const next=portrait(area,result);
      set({...next,original:first});
    }finally{run(false);}
  }
  const info=candidate?.report;
  const canCut=!!info&&info.features[3]>.05;
  return <Dialog wide l={l} close={close} title={l('Focus on a pet','Fokus pada haiwan')}>
    <div className="focus-grid">
      <div className="focus-photo">
      {candidate?renderStamp(candidate):<canvas ref={ref} onPointerDown={e=>{e.currentTarget.setPointerCapture(e.pointerId);tap(e);}}
        onPointerMove={e=>{if(e.currentTarget.hasPointerCapture(e.pointerId))tap(e);}}
        role="img" aria-label={l('Original photo with selected crop','Foto asal dengan kawasan pilihan')}/>}
      </div>
      {candidate?<div className="focus-result">
        <h3>{l('Check the edges','Semak tepi imej')}</h3>
        <p role="status">{info?(info.auto?l('Check ears, paws and any other pets before applying.','Semak telinga, kaki dan haiwan lain sebelum guna.'):
          l('The model is unsure. Compare this with the original before you choose.','Model kurang pasti. Bandingkan dengan foto asal sebelum memilih.')):
          l('The frame works without the model.','Bingkai boleh digunakan tanpa model.')}</p>
        <div className="choice-row">
        <button className="outline" aria-pressed={candidate.initial.mode==='frame'} onClick={()=>set({...candidate,initial:resetPose(false)})}>{l('Fit photo','Foto penuh')}</button>
        <button className="outline" disabled={!canCut} aria-pressed={candidate.initial.mode==='cut'} onClick={()=>set({...candidate,initial:resetPose(true)})}>{l('Cutout','Potongan')}</button>
        </div>
        <button className="primary small" onClick={()=>choose(candidate)}>{l('Use this stamp','Guna setem ini')}<Check/></button>
        <button className="link" onClick={()=>set(null)}><ArrowLeft/>{l('Change area','Tukar kawasan')}</button>
      </div>:<div className="focus-pick">
        <p>{l('Tap the pet or move the sliders. Only the bright area stays in the new stamp.','Ketik haiwan atau laraskan peluncur. Hanya bahagian cerah akan kekal pada setem baharu.')}</p>
        <fieldset disabled={working}>
          <label className="range"><span>{l('Zoom','Zum')} {zoom.toFixed(1)}×</span>
            <input type="range" min={1.1} max={5} step={.1} value={zoom} onChange={e=>setZoom(Number(e.target.value))}/></label>
          {(['x','y'] as const).map(key=><label key={key} className="range">
           <span>{key==='x'?l('Horizontal','Mendatar'):l('Vertical','Menegak')}</span>
           <input type="range" min={0} max={100} step={1} value={Math.round(centre[key]*100)}
            onChange={e=>move({...centre,[key]:Number(e.target.value)/100})}/></label>)}
          <button className="primary small" onClick={check} disabled={working}>
            {working?l('Checking…','Menyemak…'):l('Preview area','Pratonton pilihan')}<Scan/></button>
        </fieldset>
        <p className="subtle">{l('Nothing changes until you confirm. Your photo stays here.','Tiada perubahan sebelum anda sahkan. Foto kekal di sini.')}</p>
      </div>}
    </div>
    {pet.original&&<button className="link restore" onClick={()=>choose(first)}><Undo2/>{l('Restore original photo','Pulihkan foto asal')}</button>}
  </Dialog>;
}
