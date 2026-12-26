"""Browser decoder + resampling study. Uses only development JPEGs and the public example PNGs.

Run after 'npm run static', and a completed Open Images development fetch.
Browsers load local files through a loopback-only server. Only summaries are exported.
"""
import argparse,base64,functools,hashlib,http.server,json,threading,os,sys,time
from pathlib import Path
import cv2,numpy as np,pandas as pd
from playwright.sync_api import sync_playwright
from measure import deploy_session,infer_pair,features,frame_rgb,load_rows,AREA
from policy import predict_policy

def choose(cache,examples,n):
    files=[examples/'mochi.png',examples/'pair.png']
    if n:
        dev=load_rows(cache/'clean.csv','validation')
        assert len(dev)==607
        for label,count in [('cat',2*n),('dog',2*n),('none',n)]:
            group=sorted([r for r in dev if r['species']==label],
                key=lambda r:hashlib.sha256(('parity-v1/'+r['id']).encode()).hexdigest())
            assert len(group)>=count
            files.extend(cache/'jpg'/(r['id']+'.jpg') for r in group[:count])
    assert all(f.is_file() for f in files)
    return files

JS="""async (i)=>{
 const img=new Image();img.src='/probe/'+i;
 await img.decode();
 const W=img.naturalWidth,H=img.naturalHeight;
 const k=Math.min(1,1800/Math.max(W,H)),w=Math.round(W*k),h=Math.round(H*k);
 const canvas=(w,h)=>{const a=document.createElement('canvas');a.width=w;a.height=h;return a};
 const old=canvas(w,h),a=old.getContext('2d');
 a.imageSmoothingQuality='high';a.fillStyle='#fffcf6';a.fillRect(0,0,w,h);a.drawImage(img,0,0,w,h);
 const sc=320/Math.max(w,h),nx=Math.max(1,Math.round(sc*w)),ny=Math.max(1,Math.round(sc*h));
 const x=(320-nx)>>1,y=(320-ny)>>1;
 const resized=canvas(320,320).getContext('2d',{willReadFrequently:true});
 resized.fillStyle='rgb(128,128,128)';resized.fillRect(0,0,320,320);
 resized.imageSmoothingQuality='high';resized.drawImage(old,0,0,w,h,x,y,nx,ny);
 const before=resized.getImageData(0,0,320,320).data;
 const raw=new Uint8Array(320*320*3);
 for(let j=0;j<320*320;j++){raw[3*j]=before[4*j];raw[3*j+1]=before[4*j+1];raw[3*j+2]=before[4*j+2]}
 const original=await window.net.infer(raw,{x,y,w:nx,h:ny});
 const now=canvas(w,h);
 const start=performance.now();
 await window.proc.drawCapped(img,now);
 const dec=performance.now();
 const data=now.getContext('2d').getImageData(0,0,w,h).data;
 const {rgb,fit}=window.proc.modelInput(data,w,h);
 const after=performance.now();
 const revised=await window.net.predict(now);
 const hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('');
 return {large:Math.max(W,H)>1800,old:original.score,new:revised.score,old_auto:original.auto,new_auto:revised.auto,
     old_hash:await hash(raw),new_hash:await hash(rgb),prep_ms:after-dec,decode_ms:dec-start,model_ms:revised.ms};
}"""
def run(site,cache,examples,dest,n,engines):
    files=choose(cache,examples,n)
    static=site/'static'
    module=next((static/'assets').glob('inference*.js')).name
    source=site/'src/ml/pixels.mjs'
    model=next((static/'assets').glob('cutout*.onnx'))
    assert model.read_bytes()==(site/'src/ml/cutout.onnx').read_bytes()
    class Serve(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*a):pass
        def list_directory(self,path):self.send_error(404)
        def do_GET(self):
            if self.path=='/pixels.mjs':f=source;mime='text/javascript'
            elif self.path.startswith('/probe/') and self.path[7:].isdigit() and 0<=int(self.path[7:])<len(files):
                f=files[int(self.path[7:])]
                mime='image/png' if f.suffix=='.png' else 'image/jpeg'
            else:return super().do_GET()
            self.send_response(200)
            self.send_header('Content-type',mime)
            self.send_header('Content-Length',str(f.stat().st_size))
            self.end_headers();self.wfile.write(f.read_bytes())
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Serve,directory=str(static)))
    local='http://127.0.0.1:'+str(srv.server_port)+'/'
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    results={}
    try:
        with sync_playwright() as pw:
            for browser in engines:
                engine=pw.firefox.launch(headless=True) if browser=='firefox' else pw.chromium.launch(headless=True,
                    **({'channel':'msedge'} if browser=='edge' else {}))
                p=engine.new_page()
                p.set_default_timeout(50000)
                errors=[]
                p.on('pageerror',lambda e: errors.append(type(e).__name__))
                p.route('**/*',lambda r:r.continue_() if r.request.url.startswith((local,'blob:','data:')) else r.abort())
                p.goto(local,wait_until='load')
                p.evaluate("""async moduleName=>{window.proc=await import('./pixels.mjs');
                    window.net=await import('./assets/'+moduleName);await window.net.warm()}""",module)
                out=[]
                for i in range(len(files)):
                    q=p.evaluate(JS,i)
                    if i<2 or i%20==1:print(browser,i+1,'of',len(files),'%.3f -> %.3f'%(q['old'],q['new']),flush=True)
                    out.append(q)
                assert not errors,errors[:5]
                results[browser]=(engine.version,out)
                engine.close()
    finally:srv.shutdown();srv.server_close()
    meta={'population':'Ordered development JPEGs with separate two PNG fixture check. No fitting.',
          'jpeg_n':len(files)-2,'model_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),
          'resizer_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'browsers':{}}
    def timing(q):
        return {k:[round(float(np.median([v[k] for v in q])),3),round(float(np.quantile([v[k] for v in q],.95)),3)]
                for k in ['decode_ms','prep_ms','model_ms']}
    for b,(version,v) in results.items():
        meta['browsers'][b]=dict(version=version,cap_count=sum(q['large'] for q in v),
            median_and_p95=timing(v),png=[{k:x[k] for k in ['old','new','old_auto','new_auto']} for x in v[:2]])
    for tag,i,j in [('example_pngs',0,2),('development_jpegs',2,len(files))]:
        if i>=j:continue
        qs=list(zip(*(results[b][1][i:j] for b in engines)))
        meta[tag]={}
        for mode in ('old','new'):
            key=mode+'_auto';raw=mode+'_hash'
            dif=[max(x[mode] for x in row)-min(x[mode] for x in row) for row in qs]
            meta[tag][mode]={'all_agree':sum(len(set(x[key] for x in row))==1 for row in qs),
                'n':len(qs),'all_rgb_bytes_identical':sum(len(set(x[raw] for x in row))==1 for row in qs),
                'mean_score_range':float(np.mean(dif)),'max_score_range':max(dif),
                'p95_score_range':float(np.quantile(dif,.95))}
        print(tag,meta[tag],flush=True)
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(meta,indent=2,allow_nan=False))
    assert meta['example_pngs']['new']['all_agree']==2
    assert all(q['png'][0]['new_auto'] and not q['png'][1]['new_auto'] for q in meta['browsers'].values())
if __name__=='__main__':
    a=argparse.ArgumentParser()
    default=Path(__file__).resolve().parents[1]
    a.add_argument('--site',type=Path,default=default)
    a.add_argument('--cache',type=Path,default=default/'research/cache')
    a.add_argument('--examples',type=Path,default=default/'examples')
    a.add_argument('--out',type=Path,default=default/'research/run/resize.json')
    a.add_argument('--n',type=int,default=24,choices=range(0,41))
    a.add_argument('--browsers',nargs='+',choices=['chromium','firefox','edge'],default=['chromium','firefox','edge'])
    opt=a.parse_args()
    run(opt.site.resolve(),opt.cache,opt.examples,opt.out,opt.n,opt.browsers)
