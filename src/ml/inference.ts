import * as ort from 'onnxruntime-web/wasm';
import wasmURL from 'virtual:pawstamp-runtime';
import {gunzipSync} from 'fflate';
import loaderCode from '../../node_modules/onnxruntime-web/dist/ort-wasm-simd-threaded.mjs?raw';
import modelURL from './cutout.onnx?url';
import policy from './policy.json';
import {calibrate,type Fit} from './quality';
async function bytes(url:string){
  const r=await fetch(url,{signal:AbortSignal.timeout(60000)});
  if(!r.ok)throw Error('Missing local model asset');
  return new Uint8Array(await r.arrayBuffer());
}
async function initialize(){
  const [model,archive]=await Promise.all([bytes(modelURL),bytes(wasmURL)]);
  const compressed=new Blob([archive]);
  const wasm='DecompressionStream' in globalThis?
    await new Response(compressed.stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer():
    new Uint8Array(gunzipSync(archive)).buffer;
  const source=URL.createObjectURL(new Blob([wasm],{type:'application/wasm'}));
  ort.env.wasm.numThreads=1;
  ort.env.wasm.proxy=false;
  ort.env.wasm.initTimeout=30000;
  const bootstrap=URL.createObjectURL(new Blob([loaderCode],{type:'text/javascript'}));
  // Explicit URLs let the blob loader find WASM on both file: and HTTPS.
  ort.env.wasm.wasmPaths={mjs:bootstrap,wasm:source};
  try {
    return await ort.InferenceSession.create(model,{executionProviders:['wasm'],graphOptimizationLevel:'all'});
  }finally{URL.revokeObjectURL(bootstrap);URL.revokeObjectURL(source);}
}
let loading:Promise<ort.InferenceSession>|null=null;
export const warm=()=>loading??=(initialize().catch(e=>{loading=null;throw e;}));
const S=320;
export async function infer(rgb:Uint8Array,fit:Fit){
  const session=await warm();
  const t=performance.now();
  function reflect(){
    const m=new Uint8Array(rgb.length);
    for(let i=0;i<S*S;i++){
      const j=3*(Math.floor(i/S)*S+(S-1-i%S));
      m[3*i]=rgb[j];m[3*i+1]=rgb[j+1];m[3*i+2]=rgb[j+2];
    }
    return m;
  }
  async function run(x:Uint8Array){
    const tensor=new ort.Tensor('uint8',x,[1,S,S,3]);
    const y=await session.run({rgb:tensor});
    const p=Float32Array.from(y.mask.data as Float32Array);
    const z=Number(y.presence.data[0]);
    tensor.dispose();y.mask.dispose();y.presence.dispose();
    if(!Number.isFinite(z)||p.length!==S*S||p.some(x=>!Number.isFinite(x)))throw Error('Invalid model result');
    return {p,z};
  }
  const a=await run(rgb),b=policy.flip?await run(reflect()):a;
  const result=calibrate(a.p,b.p,(a.z+b.z)/2,fit);
  result.ms=Math.round(performance.now()-t);
  return result;
}
export async function predict(input:HTMLCanvasElement){
  const scale=S/Math.max(input.width,input.height);
  const w=Math.max(1,Math.round(input.width*scale)),h=Math.max(1,Math.round(input.height*scale));
  const x=(S-w)>>1,y=(S-h)>>1;
  const c=document.createElement('canvas');c.width=c.height=S;
  const g=c.getContext('2d',{willReadFrequently:true})!;
  g.fillStyle='rgb(128,128,128)';g.fillRect(0,0,S,S);g.imageSmoothingQuality='high';
  g.drawImage(input,0,0,input.width,input.height,x,y,w,h);
  const rgba=g.getImageData(0,0,S,S).data;
  const rgb=new Uint8Array(S*S*3);
  for(let i=0;i<S*S;i++){rgb[i*3]=rgba[i*4];rgb[i*3+1]=rgba[i*4+1];rgb[i*3+2]=rgba[i*4+2];}
  return infer(rgb,{x,y,w,h});
}
