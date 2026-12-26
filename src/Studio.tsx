import {useEffect,useLayoutEffect,useRef,useState} from 'react';
import {ArrowRight,Check,Eye,ImagePlus,Mail,Scan,SlidersHorizontal,Undo2} from 'lucide-react';
import {canvas,drawStamp,graphemes,postcard,resetPose,shorten,type Design,type Kit,type Pose,type Portrait} from './artwork';
import {themes,type L} from './text';
import {Dialog} from './ui';
import {Focus} from './Focus';

export type ArtProps={kit:Kit,pet:Portrait,d:Design};
export function Stamp({kit,pet,d,alt,source=false}:ArtProps&{alt:string,source?:boolean}){
  const ref=useRef<HTMLCanvasElement>(null);
  useLayoutEffect(()=>{
    const c=ref.current!;
    if(source){
      const f=pet.original?.image||pet.image;
      c.width=f.width;c.height=f.height;
      c.getContext('2d')!.drawImage(f,0,0);
    }else drawStamp(c,kit,pet,d,1.5);
  },[kit,pet,d.name,d.theme,d.pose,source]);
  return <canvas className={source?'original':'stamp'} ref={ref} aria-label={alt} role="img"/>;
}
export function Postcard({kit,pet,d,alt}:ArtProps&{alt:string}){
  const ref=useRef<HTMLCanvasElement>(null);
  useLayoutEffect(()=>{
    const image=postcard(kit,drawStamp(canvas(1,1),kit,pet,d,2),d.message);
    const c=ref.current!;
    // Downsample once to the rendered pixel grid instead of rotating a full-size canvas on a small screen.
    const paint=()=>{
      const width=Math.max(300,Math.min(image.width,Math.round(c.clientWidth*(devicePixelRatio||1))));
      c.width=width;c.height=Math.round(width*image.height/image.width);
      const g=c.getContext('2d')!;g.imageSmoothingQuality='high';g.drawImage(image,0,0,width,c.height);
    };
    paint();
    const observer=new ResizeObserver(()=>{if(c.clientWidth>0)paint();});
    observer.observe(c);
    return ()=>observer.disconnect();
  },[kit,pet,d]);
  return <canvas className="card-art" ref={ref} role="img" aria-label={alt+' '+d.name+' — '+d.message}/>;
}
function Tune({kit,pet,d,l,close,choose,focus}:ArtProps&{l:L,close:()=>void,choose:(pose:Pose)=>void,focus:()=>void}){
  const [pose,set]=useState(d.pose);
  const el=useRef<HTMLDivElement>(null);
  const drag=useRef<{px:number,py:number,x:number,y:number}|null>(null);
  const clamp=(n:number)=>Math.min(100,Math.max(-100,n));
  const usable=!!pet.report&&pet.report.features[3]>.05;
  return <Dialog wide l={l} title={l('Adjust portrait','Laras potret')} close={close}>
   <div className="adjust-body">
    <div ref={el} className="move-stamp" onPointerDown={e=>{
      e.currentTarget.setPointerCapture(e.pointerId);
      drag.current={px:e.clientX,py:e.clientY,x:pose.dx,y:pose.dy};
    }} onPointerMove={e=>{
      if(!drag.current||!el.current)return;
      const {x,y,px,py}=drag.current;
      const rect=el.current.querySelector('canvas')!.getBoundingClientRect();
      set({...pose,dx:clamp(x+(e.clientX-px)*680/rect.width/2.7),dy:clamp(y+(e.clientY-py)*980/rect.height/3.1)});
    }} onLostPointerCapture={()=>{drag.current=null;}}>
      <Stamp {...{kit,pet}} d={{...d,pose}} alt={d.name||l('Pet stamp','Setem haiwan')}/>
    </div>
    <div className="adjust-sliders">
      <div className="choice-row">
        {(['cut','frame','oval'] as const).map(m=><button key={m} className="outline" aria-pressed={pose.mode===m}
          disabled={m==='cut'&&!usable} onClick={()=>set({...resetPose(false),mode:m})}>
          {m==='cut'?l('Cutout','Potongan'):m==='frame'?l('Fit photo','Foto penuh'):l('Oval','Bujur')}
        </button>)}
      </div>
      <p className="subtle">{l('Drag the portrait or use the controls.','Seret potret atau gunakan kawalan.')}</p>
      {(['zoom','dx','dy'] as const).map((key,i)=>
        <label key={key} className="range"><span>{[l('Zoom','Zum'),l('Horizontal','Mendatar'),l('Vertical','Menegak')][i]}</span>
        <input type="range" min={i?-100:(pose.mode==='oval'?1:.45)} max={i?100:2.5} step={i?1:.01}
          value={pose[key]} onChange={e=>set({...pose,[key]:Number(e.target.value)})}/></label>
      )}
      <div className="inline spread"><button className="link" onClick={()=>set(pet.initial)}><Undo2/>{l('Reset','Tetap semula')}</button>
      <button className="primary small" onClick={()=>choose(pose)}>{l('Done','Siap')}<Check/></button></div>
      <button className="link focus-link" onClick={focus}><Scan/>{l('Focus on a pet','Fokus pada haiwan')}</button>
      {pet.original&&<p className="subtle">{l('You can restore your original photo in Focus.','Pulihkan foto asal di bahagian Fokus.')}</p>}
      <details className="detail"><summary>{l('Model details','Butiran model')}</summary>
        {pet.report?<p>{pet.report.version} · {pet.report.ms} ms · {l('quality estimate','anggaran kualiti')} {Math.round(pet.report.score*100)}%. {l('Estimates the chance of at least 0.70 mask IoU with a labelled silhouette. Backgrounds, fur and multiple pets can confuse it.','Anggaran kebarangkalian topeng mencapai IoU 0.70 atau lebih dengan siluet berlabel. Bulu, latar dan kumpulan haiwan boleh mengelirukan model.')}</p>:<p>{l('Using your photo without a cutout. No inference was available.','Foto asal digunakan. Model tidak tersedia.')}</p>}
      </details>
    </div>
   </div>
  </Dialog>;
}
type Props=ArtProps&{l:L,disabled:boolean,setDesign:(v:Design)=>void,replace:(p:Portrait)=>void,choose:()=>void,next:()=>void};
export function Studio({kit,pet,d,l,disabled,setDesign,replace,choose,next}:Props){
  const [source,setSource]=useState(false),[pane,setPane]=useState(''),[error,setError]=useState(false);
  useEffect(()=>{setSource(false);},[pet]);
  const options=themes(l);
  const valid=d.message.trim()&&d.name.trim();
  return <div className="two studio" inert={disabled}>
    <div className="visual">
      <div className="stamp-wrap">
        <Stamp {...{kit,pet,d,source}} alt={source?l('Original photo','Foto asal'):d.name+' · '+options[d.theme]}/>
      </div>
      <div className="toolbar">
        <button onClick={()=>{setPane('adjust');setSource(false);}}><SlidersHorizontal/>{l('Adjust','Laras')}</button>
        <button onClick={()=>setSource(v=>!v)} aria-pressed={source}><Eye/>{source?l('Show stamp','Lihat setem'):l('Show original','Lihat asal')}</button>
        <button onClick={choose}><ImagePlus/>{l('Change photo','Tukar foto')}</button>
      </div>
    </div>
    <form className="edit-fields" onSubmit={e=>{e.preventDefault();if(!valid)setError(true);else next();}}>
      <h1>{l('Make it yours.','Hias setem anda.')}</h1>
      {!pet.report?.auto&&<div role="status" className="notice">
        {pet.report?(d.pose.mode==='frame'?l('Using a frame to keep the scene.','Bingkai mengekalkan foto pilihan.'):l('Check the edges of your portrait.','Semak tepi potret anda.')):
        l('The model was skipped or unavailable. The photo frame still works offline.','Model dilangkau atau tidak tersedia. Bingkai masih boleh digunakan.')}
        <button type="button" className="link refine" onClick={()=>{setSource(false);setPane('focus');}}>
          {l('Focus on a pet','Fokus pada haiwan')}</button>
      </div>}
      <label className="field">{l('Pet’s name','Nama haiwan')}<input maxLength={256} type="text" autoComplete="off" value={d.name} placeholder={l('Your pet’s name','Nama haiwan anda')}
        onChange={e=>{setSource(false);setDesign({...d,name:shorten(e.target.value,22)});}}/></label>
      <fieldset><legend>{l('Stamp design','Reka bentuk')}</legend>
        <div className="swatches">{options.map((opt,i)=><button type="button" className="swatch" key={i} aria-pressed={d.theme===i}
         onClick={()=>{setSource(false);setDesign({...d,theme:i});}}><span className={'palette p'+i}/>{opt}</button>)}</div>
      </fieldset>
      <label className="field message">{l('Message','Mesej')}
        <textarea maxLength={1200} value={d.message} rows={2} onChange={e=>setDesign({...d,message:shorten(e.target.value,100).split('\n').slice(0,5).join('\n')})}/>
        <small>{graphemes(d.message).length}/100</small></label>
      {error&&!valid&&<p className="notice" role="alert">{l('Add a name and a message to continue.','Masukkan nama dan mesej untuk teruskan.')}</p>}
      <button type="button" className="link preview" onClick={()=>{if(!valid)setError(true);else setPane('preview');}}><Mail/>{l('Preview postcard','Pratonton poskad')}</button>
      <button className="primary">{l('Choose a fund','Pilih dana')}<ArrowRight/></button>
    </form>
    {pane==='adjust'&&<Tune {...{kit,pet,d,l}} focus={()=>setPane('focus')} close={()=>setPane('')} choose={pose=>{setDesign({...d,pose});setPane('');}}/>}
    {pane==='focus'&&<Focus {...{kit,pet,d,l}} close={()=>setPane('')} choose={candidate=>{
      replace(candidate);setDesign({...d,pose:candidate.initial});setSource(false);setPane('');
    }} renderStamp={candidate=><Stamp kit={kit} pet={candidate} d={{...d,pose:candidate.initial}} alt={l('Stamp preview','Pratonton setem')}/>}/>}
    {pane==='preview'&&<Dialog title={l('Your postcard','Poskad anda')} wide l={l} close={()=>setPane('')}>
      <div className="preview-card"><Postcard {...{kit,pet,d}} alt={l('Digital postcard','Poskad digital')}/></div>
      <button className="primary small" onClick={next}>{l('Choose a fund','Pilih dana')}<ArrowRight/></button>
    </Dialog>}
  </div>;
}
