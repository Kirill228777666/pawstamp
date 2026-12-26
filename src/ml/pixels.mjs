/**
 * Area downsampling and centre-aligned bilinear upsampling of opaque RGB.
 * Integer weights postpone rounding until both dimensions have been integrated.
 * The input is a decoded, composited RGBA buffer. No browser resize is involved.
 */
function footprints(n,m){
  const first=new Int32Array(m),offset=new Int32Array(m+1),weights=[];
  for(let j=0;j<m;j++){
    offset[j]=weights.length;
    if(n>=m){
      // In units of 1/m source pixel, destination pixel j spans [j*n, j*n+n).
      const a=j*n,b=a+n;
      first[j]=Math.floor(a/m);
      for(let i=first[j];i*m<b;i++)weights.push(Math.min((i+1)*m,b)-Math.max(i*m,a));
    }else{
      const k=2*m,t=Math.max(0,Math.min((n-1)*k,(2*j+1)*n-m));
      first[j]=Math.floor(t/k);
      weights.push(k-t%k);
      if(t%k)weights.push(t%k);
    }
  }
  offset[m]=weights.length;
  return {first,offset,weight:Int32Array.from(weights),sum:n>=m?n:2*m};
}
export function project(w,h,W,H){
  if(![w,h,W,H].every(n=>Number.isSafeInteger(n)&&n>=1&&n<=32767))throw Error('dimensions');
  const x=footprints(w,W),y=footprints(h,H),norm=x.sum*y.sum;
  function span(top,stop){
    if(top<0||stop>H||stop<=top)throw Error('bad range');
    return {start:y.first[top],end:y.first[stop-1]+y.offset[stop]-y.offset[stop-1]};
  }
  function render(src,start,top,stop,dst){
    const bounds=span(top,stop);
    if(start>bounds.start||src.length<4*w*(bounds.end-start)||dst.length!==4*W*H)throw Error('pixel range');
    let out=4*top*W;
    for(let j=top;j<stop;j++){
      const row=(y.first[j]-start)*w,ky0=y.offset[j],ky1=y.offset[j+1];
      for(let i=0;i<W;i++){
        let r=0,g=0,b=0;
        const kx0=x.offset[i],kx1=x.offset[i+1];
        for(let v=ky0;v<ky1;v++){
          const a=y.weight[v];let ix=(row+(v-ky0)*w+x.first[i])*4;
          for(let u=kx0;u<kx1;u++){
            const t=a*x.weight[u];
            r+=src[ix]*t;g+=src[ix+1]*t;b+=src[ix+2]*t;
            ix+=4;
          }
        }
        dst[out++]=Math.round(r/norm);dst[out++]=Math.round(g/norm);
        dst[out++]=Math.round(b/norm);dst[out++]=255;
      }
    }
  }
  return {span,render};
}
export function modelInput(data,w,h,S=320){
  const k=S/Math.max(w,h),W=Math.max(1,Math.round(k*w)),H=Math.max(1,Math.round(k*h));
  const x=(S-W)>>1,y=(S-H)>>1;
  const buf=new Uint8ClampedArray(4*W*H);
  project(w,h,W,H).render(data,0,0,H,buf);
  const rgb=new Uint8Array(S*S*3);
  rgb.fill(128);
  let a=0;
  for(let j=0;j<H;j++){
    let b=((j+y)*S+x)*3;
    for(let i=0;i<W;i++){
      rgb[b++]=buf[a++];rgb[b++]=buf[a++];rgb[b++]=buf[a++];a++;
    }
  }
  return {rgb,fit:{x,y,w:W,h:H}};
}
/** Limit intermediate readback to a strip for big phone files. Yield between strips. */
export async function drawCapped(image,canvas){
  const w=image.naturalWidth,h=image.naturalHeight,W=canvas.width,H=canvas.height;
  const g=canvas.getContext('2d',{willReadFrequently:true});
  if(!g)throw Error('dimensions');
  if(w===W&&h===H){
    g.fillStyle='#fffcf6';g.fillRect(0,0,W,H);g.drawImage(image,0,0);
    return;
  }
  const plan=project(w,h,W,H),out=g.createImageData(W,H);
  const tile=document.createElement('canvas');
  tile.width=w;
  const rows=Math.max(1,Math.floor(1200000/w*H/h));
  tile.height=Math.min(h,Math.ceil(rows*h/H)+2);
  const ctx=tile.getContext('2d',{willReadFrequently:true});
  if(!ctx)throw Error('dimensions');
  try{
    for(let top=0;top<H;top+=rows){
      const stop=Math.min(H,top+rows),{start,end}=plan.span(top,stop);
      ctx.fillStyle='#fffcf6';ctx.fillRect(0,0,w,end-start);
      ctx.drawImage(image,0,-start);
      plan.render(ctx.getImageData(0,0,w,end-start).data,start,top,stop,out.data);
      if(stop<H)await new Promise(ok=>setTimeout(ok,0));
    }
    g.putImageData(out,0,0);
  }finally{tile.width=1;tile.height=1;}
}
