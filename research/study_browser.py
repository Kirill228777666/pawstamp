"""Compare native CPU with the real production browser bundle on the same RGB tensors. No network upload."""
import numpy as np,pandas as pd,cv2,base64,time,json,os,hashlib,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from measure import deploy_session,infer_pair,features,frame_rgb,load_rows,FEATURES,AREA
from policy import predict_policy
def study(site,data,root,kind,port=4189):
    cv2.setNumThreads(1)
    cfg=json.loads((site/'src/ml/policy.json').read_text(encoding='utf-8'))
    assert cfg['ready']
    chosen=next((site/'dist/assets').glob('cutout*.onnx'))
    assert hashlib.sha256(chosen.read_bytes()).digest()==hashlib.sha256((site/'src/ml/cutout.onnx').read_bytes()).digest()
    js=next((site/'dist/assets').glob('inference*.js')).name
    dev=load_rows(data/'clean.csv','validation')
    assert len(dev)==607
    check=[]
    for category,count in [('cat',24),('dog',24),('none',12)]:
        check+=sorted([r for r in dev if r['species']==category],
            key=lambda r:hashlib.sha256(('parity-v1/'+r['id']).encode()).hexdigest())[:count]
    np.random.default_rng(42).shuffle(check)
    model=deploy_session(chosen,threads=1)
    records=[]
    with sync_playwright() as pw:
        browser=pw.firefox.launch(headless=True) if kind=='firefox' else pw.chromium.launch(headless=True,**({'channel':'msedge'} if kind=='edge' else {}))
        context=browser.new_context()
        p=context.new_page()
        p.goto(f'http://127.0.0.1:{port}/',wait_until='load')
        cold=p.evaluate("""async moduleName=>{
          const t=performance.now();
          window.client=await import('./assets/'+moduleName);
          await window.client.warm();
          return performance.now()-t
        }""",js)
        print('Browser',kind,browser.version,'warmup',cold,flush=True)
        for i,r in enumerate(check):
            frame=cv2.imread(str(data/'cache-320'/(r['id']+'.png')),cv2.IMREAD_UNCHANGED)
            rgb,box=frame_rgb(frame);x,y,w,h=box
            t=time.perf_counter()
            u,v,z=infer_pair(model,rgb,box)
            f,_=features(u,v,z)
            elapsed=1000*(time.perf_counter()-t)
            score=float(predict_policy(pd.DataFrame([f]),cfg)[0])
            auto=f['root_area']**2>=AREA and score>=cfg['cut']
            web=p.evaluate("""async ([str,x,y,w,h])=>{
                const input=Uint8Array.from(atob(str),ch=>ch.charCodeAt(0));
                const r=await window.client.infer(input,{x,y,w,h});
                const a=new Uint8Array(r.alpha.buffer);
                let out='';
                for(let j=0;j<a.length;j+=4096)out+=String.fromCharCode(...a.subarray(j,j+4096));
                return {ms:r.ms,auto:r.auto,score:r.score,features:r.features,p:btoa(out),version:r.version}
            }""",[base64.b64encode(rgb.tobytes()).decode(),x,y,w,h])
            assert web['version']==cfg['version']
            pred=np.frombuffer(base64.b64decode(web['p']),dtype='<f4').reshape(h,w)
            a=(u+v)*.5
            records.append(dict(native_ms=elapsed,web_ms=web['ms'],mae=float(np.abs(a-pred).mean()),
                maxerr=float(np.max(np.abs(a-pred))),pixel_disagree=float(((a>=.5)!=(pred>=.5)).mean()),
                abs_gate=abs(score-web['score']),feature_diff=float(np.max(np.abs(np.array([f[k] for k in FEATURES])-web['features']))),
                same_decision=bool(auto==web['auto']),auto=bool(auto),pixels=int(a.size)))
            if (i+1)%15==0:print('pairs',i+1,flush=True)
        tab=pd.DataFrame(records)
        d=dict(browser=kind,engine=browser.version,model=cfg['version'],sha=hashlib.sha256(chosen.read_bytes()).hexdigest(),
              init_loopback_ms=round(cold,2),n=len(tab),pixels=int(tab.pixels.sum()),
              web_p50_ms=float(tab.web_ms.median()),web_p95_ms=float(tab.web_ms.quantile(.95)),
              mae=float(tab.mae.mean()),maxerr=float(tab.maxerr.max()),
              max_per_photo_pixel_disagreement=float(tab.pixel_disagree.max()),
              max_route_score_delta=float(tab.abs_gate.max()),max_feature_delta=float(tab.feature_diff.max()),
              auto=int(tab.auto.sum()),matching_decisions=int(tab.same_decision.sum()))
        print(d,flush=True)
        root.mkdir(exist_ok=True,parents=True)
        (root/('browser_'+kind+'.json')).write_text(json.dumps(d,indent=2))
        browser.close()
    assert len(tab)==60 and d['mae']<1.e-4 and d['matching_decisions']==60
if __name__=='__main__':
    study(Path(os.environ.get('PAW_SITE','work/pawstamp')), Path(os.environ.get('PAW_DATA','work/data/oi')),
      Path(os.environ.get('PAW_OUT','work/experiments/PS-OI-01')),sys.argv[1] if len(sys.argv)>1 else 'chromium',
      int(os.environ.get('PORT','4189')))
