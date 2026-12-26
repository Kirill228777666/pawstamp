"""Exercise capped phone-sized inputs using synthetic RGB fixtures. Never reads a device photo."""
import os,sys,json,pathlib,argparse
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
# Use canvas to create the deterministic input, then feed exactly those bytes through the decoder.
# This test deliberately separates pixel integration from model inference and donor workflow.
CHECK="""async ([w,h,W,H]) => {
 const src=document.createElement('canvas');src.width=w;src.height=h;
 const ctx=src.getContext('2d',{willReadFrequently:true});
 const stripe=ctx.createImageData(w,1);
 for(let y=0;y<h;y++){
   let k=0;
   for(let x=0;x<w;x++){
     stripe.data[k++]=(x*11+y*3)&255;
     stripe.data[k++]=(x*19+y*13)&255;
     stripe.data[k++]=((y>>>3)^(x>>>4))&255;
     stripe.data[k++]=255;
   }
   ctx.putImageData(stripe,0,y);
 }
 const blob=await new Promise(ok=>src.toBlob(ok,'image/png'));
 src.width=1;src.height=1;
 const url=URL.createObjectURL(blob);
 const im=new Image(); im.src=url; await im.decode();
 const dest=document.createElement('canvas');dest.width=W;dest.height=H;
 const start=performance.now();await drawCapped(im,dest);
 const resizeMs=performance.now()-start;
 const pixels=dest.getContext('2d').getImageData(0,0,W,H).data;
 const {rgb,fit}=modelInput(pixels,W,H);
 URL.revokeObjectURL(url);
 const hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('');
 const checks=[];
 // Independent analytic integration for the corners, seam candidates and sampled interior.
 for(let k=0;k<200;k++){
   const X=k<4?[0,W-1,0,W-1][k]:(k*271+37)%W,Y=k<4?[0,0,H-1,H-1][k]:(k*197+19)%H;
   let sums=[0,0,0];
   for(let y=Math.floor(Y*h/H);y<Math.ceil((Y+1)*h/H);y++){
     const dy=Math.min((Y+1)*h,(y+1)*H)-Math.max(Y*h,y*H);
     for(let x=Math.floor(X*w/W);x<Math.ceil((X+1)*w/W);x++){
       const dx=Math.min((X+1)*w,(x+1)*W)-Math.max(X*w,x*W);
       sums[0]+=dx*dy*((x*11+y*3)&255);
       sums[1]+=dx*dy*((x*19+y*13)&255);
       sums[2]+=dx*dy*(((y>>>3)^(x>>>4))&255);
     }
   }
   for(let j=0;j<3;j++)if(Math.round(sums[j]/(h*w))!==pixels[4*(Y*W+X)+j])checks.push([X,Y,j]);
 }
 return {source:[w,h],size:[W,H],mismatches:checks.length,resize_ms:Math.round(resizeMs),model_rgb:await hash(rgb),bytes:blob.size};
}"""
def main(opts):
    source=(ROOT/'src/ml/pixels.mjs').read_text(encoding='utf-8')
    results={}
    with sync_playwright() as pw:
        for b in opts.browsers:
            engine=pw.firefox.launch(headless=True) if b=='firefox' else pw.chromium.launch(headless=True,**({'channel':'msedge'} if b=='edge' else {}))
            try:
                p=engine.new_page()
                p.set_default_timeout(60000)
                html=ROOT/'index.html'
                p.goto(html.as_uri())
                p.add_script_tag(content=source.replace('export ',''))
                outcomes=[]
                for w,h in [(4032,3024),(2049,3581),(1801,1800),(4000,400)]:
                    k=1800/max(w,h)
                    q=p.evaluate(CHECK,[w,h,int(w*k+.5),int(h*k+.5)])
                    assert q['mismatches']==0,q
                    print(b,q['source'],q['mismatches'],q['resize_ms'],flush=True)
                    outcomes.append(q)
                results[b]=outcomes
            finally:engine.close()
    assert all(len(set(q['model_rgb'] for q in case))==1 for case in zip(*results.values()))
    out=pathlib.Path(opts.out)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(results,indent=2,allow_nan=False))
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--out',default='.local/large-check.json')
    a.add_argument('--browsers',nargs='+',choices=['chromium','firefox','edge'],default=['chromium','firefox'])
    main(a.parse_args())
