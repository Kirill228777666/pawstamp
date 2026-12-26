"""The operational model contract. Inputs are RGB without orientation, labels, size or EXIF metadata."""
from pathlib import Path
import cv2,numpy as np,pandas as pd
import csv,time,hashlib,os,json
FEATURES=['presence','soft_iou','mirror','root_area','ambiguous','inside']
PIXEL=.5
USABLE=.70
AREA=.015
def deploy_session(path,threads=2):
    import onnxruntime as rt
    cfg=rt.SessionOptions()
    cfg.intra_op_num_threads=threads
    cfg.inter_op_num_threads=1
    cfg.add_session_config_entry('session.intra_op.allow_spinning','0')
    cfg.graph_optimization_level=rt.GraphOptimizationLevel.ORT_ENABLE_ALL
    return rt.InferenceSession(str(path),sess_options=cfg,providers=['CPUExecutionProvider'])
def frame_rgb(frame):
    h,w=frame.shape[:2]
    k=320/max(h,w)
    H,W=max(1,int(h*k+.5)),max(1,int(w*k+.5))
    if (H,W)!=(h,w):
        frame=cv2.resize(frame,(W,H),interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_LINEAR)
    x,y=(320-W)//2,(320-H)//2
    rgb=np.full((320,320,3),128,np.uint8)
    rgb[y:y+H,x:x+W]=frame[:,:,:3][:,:,::-1]
    return np.ascontiguousarray(rgb), (x,y,W,H)
def features(u,v,z,pixel=PIXEL):
    """Match the JS implementation, including double-precision reductions."""
    p=(u.astype('float64')+v.astype('float64'))*.5
    fg=p>=pixel
    a,b=u>=pixel,v>=pixel
    inside=p[fg].sum()
    n=fg.sum()
    fuzzy=((p>.2)&(p<.8)).sum()
    f=[float(np.clip(z,-12,12)),
       float(inside/max(1,n+p[~fg].sum())),float((a&b).sum()/max(1,(a|b).sum())),
       float(np.sqrt(n/p.size)),float(fuzzy/max(1,n+fuzzy)),float(inside/max(1,n))]
    return dict(zip(FEATURES,f)),fg
def infer_pair(sess,rgb,box):
    x,y,w,h=box
    a,one=sess.run(['mask','presence'],{'rgb':rgb[None]})
    b,two=sess.run(['mask','presence'],{'rgb':np.ascontiguousarray(rgb[None,:,::-1,:])})
    u=a[0,y:y+h,x:x+w]
    v=b[0,:,::-1][y:y+h,x:x+w]
    z=(float(one[0])+float(two[0]))*.5
    return u,v,z
def iou(a,b):
    return float((a&b).sum()/max(1,(a|b).sum()))
def boundary_f1(a,b,tolerance=3):
    """F1 of inner contours within tolerance pixels on each image's 320-long-side canvas."""
    def edge(y):
        m=y.astype('uint8')
        return (m-cv2.erode(m,np.ones((3,3),'uint8'))).astype(bool)
    ea,eb=edge(a),edge(b)
    if not ea.any() or not eb.any():return 0.
    def match(e,f):
        dist=cv2.distanceTransform((~f).astype('uint8'),cv2.DIST_L2,5)
        return float((dist[e]<=tolerance).mean())
    pr,re=match(ea,eb),match(eb,ea)
    return 2*pr*re/max(1.e-12,pr+re)
def measure_rows(session,rows,cache,report_every=250):
    output=[]
    t=time.perf_counter()
    for i,r in enumerate(rows):
        frame=cv2.imread(str(cache/(r['id']+'.png')),cv2.IMREAD_UNCHANGED)
        assert frame is not None and frame.shape[-1]==4
        rgb,box=frame_rgb(frame)
        u,v,z=infer_pair(session,rgb,box)
        stats,pred=features(u,v,z)
        y=frame[:,:,3]>127
        assert y.shape==pred.shape and bool(int(r['n']))==bool(y.any())
        stats.update(id=r['id'],split=r['split'],group=str(r['group']),species=r['species'],
                     n=int(r['n']),fraction=float(r['fraction']),brightness=float(r['brightness']),
                     raw=iou(u>=PIXEL,y),fused=iou(pred,y),boundary=boundary_f1(pred,y) if y.any() else 0.)
        output.append(stats)
        if report_every and (i+1)%report_every==0:
            print('Inferred',i+1,'of',len(rows),round(time.perf_counter()-t,1),'s',flush=True)
    t=pd.DataFrame(output)
    assert np.isfinite(t[FEATURES+['raw','fused','boundary']].to_numpy()).all()
    return t
def load_rows(p,split):
    with open(p,encoding='utf-8',newline='') as f:
        return [r for r in csv.DictReader(f) if r['split']==split]
def compare_dev(folder,kind,data):
    validation=load_rows(data/'clean.csv','validation')
    result={'kind':kind,'n':len(validation)}
    for prec in ['full','half']:
        file=folder/(kind+'_'+prec+'.onnx')
        sess=deploy_session(file)
        t0=time.perf_counter()
        tab=measure_rows(sess,validation,data/'cache-320')
        tab.to_csv(folder/(kind+'_'+prec+'_dev.csv'),index=False)
        pets=tab[tab.n>0]
        result[prec]=dict(size=file.stat().st_size,seconds=time.perf_counter()-t0,
                          iou=float(pets.fused.mean()),single=float(pets.raw.mean()),
                          boundary=float(pets.boundary.mean()))
        print(prec,result[prec],flush=True)
    result['packed_ok']=result['half']['iou']>=result['full']['iou']-.001
    (folder/(kind+'_comparison.json')).write_text(json.dumps(result,indent=2))
    return result
if __name__=='__main__':
    import sys
    cv2.setNumThreads(1)
    compare_dev(Path('work/experiments/PS-OI-01'),sys.argv[1],Path('work/data/oi'))
