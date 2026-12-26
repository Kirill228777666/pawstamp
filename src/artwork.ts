import type {Prediction} from './ml/quality';
import backdrop from './art/frames.webp';
import sampleSheet from './art/samples.webp';
import cancellation from './art/cancel.webp';
import stationery from './art/paper.webp';
import policy from './ml/policy.json';
type Canvas=HTMLCanvasElement;
export type Pose={zoom:number,dx:number,dy:number,mode:'cut'|'frame'|'oval'};
export type Portrait={image:Canvas,subject:Canvas,report:Prediction|null,initial:Pose,original?:Portrait};
export type Design={name:string,message:string,theme:number,pose:Pose};
export const resetPose=(canCut:boolean):Pose=>({zoom:1,dx:0,dy:0,mode:canCut?'cut':'frame'});
const fonts='Fraunces,Georgia,serif';
const assets=new Map<string,Promise<HTMLImageElement>>();
function img(url:string){
  let promise=assets.get(url);
  if(!promise){
    const im=new Image();im.src=url;
    promise=im.decode().then(()=>im).catch(e=>{assets.delete(url);throw e;});
    assets.set(url,promise);
  }
  return promise;
}
export async function paperKit(){
  const [frames,paper,mark]=await Promise.all([img(backdrop),img(stationery),img(cancellation),
    document.fonts.load('italic 700 60px Fraunces'),document.fonts.load('bold 60px Fraunces'),document.fonts.ready]);
  return {frames,paper,mark};
}
export type Kit=Awaited<ReturnType<typeof paperKit>>;
export function canvas(w:number,h:number){
  const c=document.createElement('canvas');c.width=w;c.height=h;return c;
}
export async function sample(k:number){
  const photos=await img(sampleSheet);
  const w=Math.round(photos.width/3);
  const c=canvas(w-2,photos.height);
  c.getContext('2d')!.drawImage(photos,w*k+1,0,w-2,photos.height,0,0,w-2,photos.height);
  return c;
}
export async function decodeFile(file:File){
  if(!file.size||file.size>16*1024*1024)throw Error('size');
  const bytes=new Uint8Array(await file.slice(0,12).arrayBuffer());
  const isPng=bytes[0]===137&&bytes[1]===80&&bytes[2]===78&&bytes[3]===71;
  const isWebp=String.fromCharCode(...bytes.slice(0,4))==='RIFF'&&String.fromCharCode(...bytes.slice(8,12))==='WEBP';
  if(!(bytes[0]===255&&bytes[1]===216)&&!isPng&&!isWebp)throw Error('type');
  const im=new Image();
  const url=URL.createObjectURL(file);
  try{
    im.src=url;
    await im.decode().catch(()=>{throw Error('type');});
    const {naturalHeight:h,naturalWidth:w}=im;
    if(w*h>40_000_000||w<40||h<40||Math.max(w/h,h/w)>10)throw Error('dimensions');
    const k=Math.min(1,1800/Math.max(w,h)),c=canvas(Math.round(k*w),Math.round(k*h));
    const g=c.getContext('2d')!;
    g.imageSmoothingQuality='high';
    g.fillStyle='#fffcf6';g.fillRect(0,0,c.width,c.height);
    g.drawImage(im,0,0,c.width,c.height);
    return c;
  }finally{URL.revokeObjectURL(url);}
}
export function portrait(image:Canvas,report:Prediction|null):Portrait{
  const initial=resetPose(!!report?.auto);
  if(!report)return {image,subject:image,report,initial};
  const {w,h}=report.fit,matte=canvas(w,h),m=matte.getContext('2d')!,alpha=m.createImageData(w,h);
  for(let i=0;i<report.alpha.length;i++){
    const u=Math.max(0,Math.min(1,(report.alpha[i]-policy.pixel+.285)/.57));
    alpha.data[4*i+3]=Math.round(255*u*u*(3-2*u));
  }
  m.putImageData(alpha,0,0);
  const subject=canvas(image.width,image.height);
  const g=subject.getContext('2d')!;
  g.drawImage(image,0,0);
  g.globalCompositeOperation='destination-in';
  g.imageSmoothingQuality='high';
  g.drawImage(matte,0,0,image.width,image.height);
  return {image,subject,report,initial};
}
type C=CanvasRenderingContext2D;
function fit(g:C,txt:string,max:number,weight:number,base:number,ital=true){
  let size=base;
  const font=()=>`${ital?'italic ':''}${weight} ${size}px ${fonts}`;
  g.font=font();let width=g.measureText(txt).width;
  if(width>max){size*=max/width;g.font=font();}
  return size;
}
function heart(g:C,x:number,y:number,r:number,color:string){
  g.save();g.fillStyle=color;g.translate(x,y);g.scale(r,r);
  g.beginPath();g.moveTo(0,.92);g.bezierCurveTo(-.08,.76,-1,.16,-1,-.38);
  g.bezierCurveTo(-1,-1.03,-.33,-1.19,0,-.58);
  g.bezierCurveTo(.33,-1.19,1,-1.03,1,-.38);
  g.bezierCurveTo(1,.16,.08,.76,0,.92);g.fill();g.restore();
}
export function drawStamp(c:Canvas,kit:Kit,p:Portrait,d:Design,quality=1){
  const W=680,H=980;
  c.width=W*quality;c.height=H*quality;
  const g=c.getContext('2d')!;
  g.scale(quality,quality);
  g.imageSmoothingQuality='high';
  g.drawImage(kit.paper,0,0,W,H);
  g.save();
  g.globalCompositeOperation='destination-out';
  const holes=(length:number,n:number,side:boolean)=>{
    for(let i=0;i<n;i++)for(const end of [0,side?W:H]){
      const x=(i+.5)*length/n;
      g.beginPath();g.arc(side?end:x,side?x:end,12,0,2*Math.PI);g.fill();
    }
  };
  holes(W,15,false);holes(H,22,true);g.restore();
  g.translate(40,40);
  const w=kit.frames.width/3;
  g.drawImage(kit.frames,w*d.theme+2,0,w-4,kit.frames.height,0,0,600,900);
  const {mode,dx,dy,zoom}=d.pose,cut=!!p.report&&mode==='cut';
  const photo=cut?p.subject:p.image;
  const box=cut&&p.report?p.report.box:{x:0,y:0,w:1,h:1};
  const base=(cut?Math.min(580/Math.max(1,box.w*photo.width),663/Math.max(1,box.h*photo.height)):
    Math.max(510/photo.width,610/photo.height));
  const k=base*zoom;
  const pw=photo.width*k,ph=photo.height*k;
  const tx=300-(box.x+box.w/2)*pw+dx*2.7;
  const ty=416-(box.y+box.h/2)*ph+dy*3.1;
  g.save();
  if(mode==='frame'){
    // A fitted print retains both edges of a wide photo, particularly a group portrait.
    const iw=486,ih=570;
    const r=Math.min(iw/photo.width,ih/photo.height)*zoom;
    const w=photo.width*r,h=photo.height*r;
    const bound=(a:number,b:number)=>Math.max(-Math.abs(a)/2,Math.min(Math.abs(a)/2,b));
    const mx=bound(iw-w,dx*2.7),my=bound(ih-h,dy*3.1);
    const cw=Math.min(w,iw),ch=Math.min(h,ih);
    const x=300-cw/2+(w>iw?0:mx),y=413-ch/2+(h>ih?0:my);
    g.shadowColor='#50291355';g.shadowBlur=16;g.shadowOffsetY=6;
    g.fillStyle='#fffbec';g.fillRect(x-13,y-13,cw+26,ch+26);
    g.shadowColor='transparent';
    g.strokeStyle='#a08550';g.lineWidth=1.5;g.strokeRect(x-5,y-5,cw+10,ch+10);
    g.beginPath();g.rect(x,y,cw,ch);g.clip();
    g.drawImage(photo,300-w/2+mx,413-h/2+my,w,h);
  }else if(!cut){
    g.beginPath();g.ellipse(300,411,253,301,0,0,Math.PI*2);
    g.strokeStyle='#ffefcb';g.lineWidth=15;g.stroke();g.clip();
    g.fillStyle='#eadcc3';g.fillRect(0,0,600,900);
    g.drawImage(photo,Math.min(47,Math.max(553-pw,tx)),Math.min(110,Math.max(712-ph,ty)),pw,ph);
  }else{
    // A soft bottom crop leaves the illustrated floral frame in the foreground.
    const layer=canvas(600*quality,900*quality);
    const l=layer.getContext('2d')!;l.scale(quality,quality);
    l.imageSmoothingQuality='high';l.drawImage(photo,tx,ty,pw,ph);
    l.globalCompositeOperation='destination-in';
    const fade=l.createLinearGradient(0,52,0,768);
    fade.addColorStop(0,'transparent');fade.addColorStop(.045,'black');fade.addColorStop(.81,'black');fade.addColorStop(1,'transparent');
    l.fillStyle=fade;l.fillRect(0,0,600,900);
    l.beginPath();l.moveTo(16,40);l.lineTo(584,40);l.lineTo(584,555);
    l.quadraticCurveTo(504,549,442,656);l.quadraticCurveTo(357,674,315,747);
    l.quadraticCurveTo(229,691,172,688);l.quadraticCurveTo(86,601,16,590);l.closePath();l.fillStyle='black';l.fill();
    g.drawImage(layer,0,0,600,900);
    layer.width=1;
  }
  g.restore();
  g.save();
  g.strokeStyle='#fff4d8';g.fillStyle='#fff4d8';g.lineWidth=3.3;g.strokeRect(11,11,578,878);
  g.lineWidth=1.5;g.strokeRect(17,17,566,866);
  for(const x of [17,583])for(const y of [17,883]){
    g.save();g.translate(x,y);g.scale(x===17?1:-1,y===17?1:-1);
    g.lineWidth=3;g.beginPath();g.arc(0,0,26,0,Math.PI/2);g.stroke();
    g.beginPath();g.arc(8,8,4,0,Math.PI*2);g.fill();g.restore();
  }
  g.shadowColor='rgba(6,23,36,.58)';g.shadowBlur=4*quality;g.shadowOffsetY=3*quality;
  g.textAlign='center';g.textBaseline='middle';
  g.font=`750 47px ${fonts}`;
  g.fillStyle='#fff5db';g.fillText('M A L A Y S I A',271,65,387);
  heart(g,499,65,21,'#fff5db');
  const name=d.name.trim()||'Pawstamp';
  fit(g,name,472,700,137);
  g.lineWidth=1.5;g.strokeStyle='rgba(21,27,42,.35)';g.strokeText(name,297,804,472);
  g.fillText(name,297,804,472);
  g.restore();
  return c;
}
export const graphemes=(s:string)=>Array.from(new Intl.Segmenter(undefined,{granularity:'grapheme'}).segment(s),p=>p.segment);
export const shorten=(s:string,n:number)=>graphemes(s.replace(/[\u0000-\u0009\u000b-\u001f\u007f]/g,'')).slice(0,n).join('');
function linesFor(g:C,msg:string,width:number){
  const lines:string[]=[];
  for(const par of msg.trim().split('\n')){
    let row='';
    for(const word of par.split(/\s+/)){
      const next=row?row+' '+word:word;
      if(g.measureText(next).width<=width){row=next;continue;}
      if(row)lines.push(row);
      row='';
      for(const token of graphemes(word)){
        if(g.measureText(row+token).width>width&&row){lines.push(row);row='';}
        row+=token;
      }
    }
    lines.push(row);
  }
  return lines;
}
function air(g:C,w:number,h:number){
  g.fillStyle='#fbf5eb';
  for(let side=0;side<4;side++){
    const l=side%2?h:w;
    g.save();
    g.translate([0,w,w,0][side],[0,0,h,h][side]);
    g.rotate(Math.PI*side/2);
    for(let x=28,i=0;x<l-36;x+=83,i++){
      g.fillStyle=i%2?'#156299':'#d43e22';
      g.beginPath();g.moveTo(x,24);g.lineTo(x+22,0);g.lineTo(x+66,0);g.lineTo(x+44,24);g.closePath();g.fill();
    }
    g.restore();
  }
}
export function postcard(kit:Kit,stamp:Canvas,message:string,quality=1){
  const w=1440,h=1020,c=canvas(w*quality,h*quality);
  const g=c.getContext('2d')!;g.scale(quality,quality);g.imageSmoothingQuality='high';
  g.drawImage(kit.paper,0,0,w,h);air(g,w,h);
  g.save();g.translate(386,501);g.rotate(-.015);
  g.shadowBlur=21*quality;g.shadowColor='rgba(84,46,15,.28)';g.shadowOffsetY=9*quality;
  g.drawImage(stamp,-298,-430,596,860);g.restore();
  g.drawImage(kit.mark,552,735,397,198.5);
  const left=778;
  heart(g,left+38,169,46,'#d43e22');
  const txt=message.trim()||'With love.';
  let size=111,lines:string[]=[];
  do{
    g.font=`italic 540 ${size}px ${fonts}`;
    lines=linesFor(g,txt,576);
    if(lines.length*size*1.10<=513 || size<=22)break;
    size-=2;
  }while(size>0);
  const leading=Math.min(size*1.1,510/Math.max(1,lines.length));
  g.fillStyle='#11233b';g.textBaseline='middle';
  const y=485-(lines.length-1)*leading/2;
  for(let i=0;i<lines.length;i++)g.fillText(lines[i],left,y+i*leading,576);
  g.save();g.translate(1338,856);g.rotate(-.045);g.textAlign='right';
  g.font=`italic 720 58px ${fonts}`;g.fillText('Pawstamp',0,0);
  g.strokeStyle='#11233b';g.lineWidth=3;g.beginPath();g.moveTo(-265,50);g.quadraticCurveTo(-110,25,-2,40);g.stroke();g.restore();
  return c;
}
export function png(c:Canvas):Promise<Blob>{
  return new Promise((ok,no)=>c.toBlob(b=>b?ok(b):no(Error('image')),'image/png'));
}
export async function chatCopy(src:Canvas){
  // Resize a freshly drawn card. No source JPEG metadata enters this blob.
  const small=canvas(1440,1020);
  const g=small.getContext('2d')!;
  g.imageSmoothingQuality='high';
  g.drawImage(src,0,0,small.width,small.height);
  const file=await new Promise<Blob|null>(ok=>small.toBlob(ok,'image/jpeg',.88));
  small.width=1;
  return file?.type==='image/jpeg'?file:null;
}
export function download(blob:Blob,name:string){
  const url=URL.createObjectURL(blob),a=document.createElement('a');
  a.href=url;a.download=name;a.rel='noopener';document.body.appendChild(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),30_000);
}
