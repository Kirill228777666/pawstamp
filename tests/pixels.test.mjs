import test from 'node:test';
import assert from 'node:assert/strict';
import {project,modelInput} from '../src/ml/pixels.mjs';

function pixelBytes(w,h,bias=0){
  return Uint8ClampedArray.from({length:4*w*h},(_,i)=>
    i%4===3?255:((i*73+Math.floor(i/17)*101+bias)%256));
}
function reference(input,w,h,W,H){
  const dst=new Uint8ClampedArray(4*W*H);
  for(let y=0;y<H;y++)for(let x=0;x<W;x++){
    for(let c=0;c<3;c++){
      let total=0;
      for(let j=0;j<h;j++)for(let i=0;i<w;i++){
        const a=Math.max(0,Math.min((x+1)*w,(i+1)*W)-Math.max(x*w,i*W));
        const b=Math.max(0,Math.min((y+1)*h,(j+1)*H)-Math.max(y*h,j*H));
        total+=input[4*(j*w+i)+c]*a*b;
      }
      dst[4*(y*W+x)+c]=Math.round(total/(w*h));
    }
    dst[4*(y*W+x)+3]=255;
  }
  return dst;
}
test('integer area weights preserve every included fraction and work across strips',()=>{
  let cases=0;
  for(const w of [1,2,7,10,17])for(const h of [1,3,4,19]){
    const src=pixelBytes(w,h);
    for(let W=1;W<=w;W++)for(let H=1;H<=h;H++){
      const expected=reference(src,w,h,W,H);
      const r=project(w,h,W,H);
      const dst=new Uint8ClampedArray(4*W*H);
      for(let j=0;j<H;j+=3){
        const {start,end}=r.span(j,Math.min(j+3,H));
        r.render(src.subarray(start*w*4,end*w*4),start,j,Math.min(j+3,H),dst);
      }
      assert.deepEqual(dst,expected);
      cases++;
    }
  }
  assert.equal(cases,999);
});
test('upscaling places samples at pixel centres and extends the edges',()=>{
  const src=Uint8ClampedArray.from([0,5,50,255,200,105,250,255]);
  const out=new Uint8ClampedArray(16);
  project(2,1,4,1).render(src,0,0,1,out);
  assert.deepEqual([...out],[0,5,50,255,50,30,100,255,150,80,200,255,200,105,250,255]);
});
test('model letterbox is grey, centred, in RGB and independent of browser scaling',()=>{
  const src=pixelBytes(17,11);
  const a=modelInput(src,17,11,7);
  assert.deepEqual(a.fit,{x:0,y:1,w:7,h:5});
  const ref=reference(src,17,11,7,5).filter((_,i)=>i%4!==3);
  assert.deepEqual([...a.rgb.slice(21,-21)],[...ref]);
  assert.ok(a.rgb.slice(0,21).every(k=>k===128)&&a.rgb.slice(-21).every(k=>k===128));
});
test('non-square constant fields never lose a corner or change colour',()=>{
  for(const [w,h] of [[1800,1023],[851,1800],[41,45],[117,319],[1280,1280],[71,391]]){
    const src=new Uint8ClampedArray(4*w*h);src.fill(209);
    const {fit,rgb}=modelInput(src,w,h,320);
    const {x,y,w:W,h:H}=fit;
    for(let j=0;j<320;j++)for(let i=0;i<320;i++){
      const v=i>=x&&i<x+W&&j>=y&&j<y+H?209:128;
      for(let c=0;c<3;c++)assert.equal(rgb[(j*320+i)*3+c],v);
    }
  }
});
