"""An image never has to leave the user's phone. All learned operations have ONNX equivalents."""
import os, time, gc, copy, math, random, json, hashlib, csv, warnings
from pathlib import Path
import cv2, numpy as np
from collections import Counter
import torch, timm
from torch import nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from safetensors.torch import save_file,load_file

BACKBONES={
 'small':('mobilenetv3_small_100.lamb_in1k','76b303ec28c466e9df37f4745dfb7aef20ab87ae','46d2c063b18125884c48937afa4c49e18128869e52e8db96df48bf0a4d7ff697'),
 'large':('mobilenetv3_large_100.ra_in1k','96f46a1c52932f27492dff66c72378eb99b443a7','f425af34cc1cead2b5d6211f789a1f30b94835dc32f9c0fcc5a916e4fd2dde85')
}
DEVICE='cuda' if torch.cuda.is_available() else 'cpu'
SEED=1709
def seed_all(seed=SEED):
    random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
    torch.set_num_threads(2);cv2.setNumThreads(1)
    if DEVICE=='cuda':
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.benchmark=False
        torch.backends.cudnn.deterministic=True
def read_rows(path):
    with open(path,encoding='utf-8',newline='') as f: return list(csv.DictReader(f))
def square(r, cache, augment=False):
    arr=cv2.imread(str(cache/(r['id']+'.png')),cv2.IMREAD_UNCHANGED)
    if arr is None or arr.ndim!=3 or arr.shape[2]!=4: raise IOError('Unreadable training cache '+r['id'])
    h,w=arr.shape[:2]
    frame=arr[:,:,:3][:,:,::-1]
    mask=arr[:,:,3]
    x,y=(320-w)//2,(320-h)//2
    if augment:
        k=random.uniform(.78,1.3)
        angle=random.uniform(-12,12) if random.random()<.7 else 0
        mat=cv2.getRotationMatrix2D(((w-1)*.5,(h-1)*.5),angle,k)
        mat[:,2]+=[x+random.uniform(-28,28),y+random.uniform(-28,28)]
        mat[0,0]*=random.uniform(.93,1.07)
        rgb=cv2.warpAffine(frame,mat,(320,320),borderValue=(128,128,128))
        label=cv2.warpAffine(mask,mat,(320,320),flags=cv2.INTER_NEAREST)
        if random.random()<.5: rgb=cv2.flip(rgb,1); label=cv2.flip(label,1)
        if random.random()<.75:
            lut=np.arange(256,dtype=np.float32)*random.uniform(.76,1.23)+random.uniform(-22,22)
            rgb=cv2.LUT(rgb,np.clip(lut,0,255).astype('uint8'))
        if random.random()<.09:
            rgb=cv2.cvtColor(cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY),cv2.COLOR_GRAY2RGB)
        if random.random()<.08:
            rgb=cv2.GaussianBlur(rgb,(5,5),random.uniform(.5,1.5))
    else:
        rgb=np.full((320,320,3),128,np.uint8); rgb[y:y+h,x:x+w]=frame
        label=np.zeros((320,320),np.uint8);label[y:y+h,x:x+w]=mask
    return rgb,label
class PetSet(Dataset):
    def __init__(self, rows, cache, train=False):
        self.rows=rows; self.cache=cache; self.train=train
    def __len__(self): return len(self.rows)
    def __getitem__(self,i):
        r=self.rows[i]
        x,m=square(r,self.cache,self.train)
        return torch.from_numpy(x),torch.from_numpy(m),i
def init_worker(idx):
    cv2.setNumThreads(1); random.seed(torch.initial_seed()%(2**32))
def loader(rows,cache,train=False,bs=32,jobs=2):
    return DataLoader(PetSet(rows,cache,train),batch_size=bs,shuffle=train,drop_last=train,
        generator=torch.Generator().manual_seed(SEED),pin_memory=DEVICE=='cuda',
        num_workers=jobs,worker_init_fn=init_worker,persistent_workers=jobs>0)
def conv(a,b,k=3,d=1,group=1):
    return nn.Sequential(nn.Conv2d(a,b,k,padding=d*(k//2),dilation=d,groups=group,bias=False),
                         nn.BatchNorm2d(b), nn.ReLU(inplace=True))
class Up(nn.Module):
    def __init__(self,a,b,c):
        super().__init__()
        self.short=conv(b,c,1)
        self.deep=conv(a,c,1)
        self.mix=nn.Sequential(conv(c*2,c*2,3,group=c*2),conv(c*2,c,1),conv(c,c,3,group=c),conv(c,c,1))
    def forward(self,x,skip):
        fused=F.interpolate(self.deep(x),scale_factor=2,mode='bilinear',align_corners=False)
        return self.mix(torch.cat([fused,self.short(skip)],dim=1))+fused
class Cutout(nn.Module):
    def __init__(self,kind,pretrained_file=None):
        super().__init__()
        name,ref,sha=BACKBONES[kind]
        if pretrained_file:
            assert hashlib.sha256(Path(pretrained_file).read_bytes()).hexdigest()==sha
        self.base=timm.create_model(name,features_only=True,pretrained=bool(pretrained_file),
                      pretrained_cfg_overlay={'file':str(pretrained_file)} if pretrained_file else None)
        assert self.base.feature_info.reduction()==[2,4,8,16,32]
        channels=self.base.feature_info.channels()
        self.bridge=conv(channels[-1],128,1)
        self.up=nn.ModuleList(Up(cin,skip,cout) for cin,skip,cout in zip(
            (128,96,64,32),reversed(channels[:-1]),(96,64,32,16)))
        self.mask=nn.Sequential(conv(16,16,3),nn.Conv2d(16,1,1))
        self.presence=nn.Sequential(nn.AdaptiveAvgPool2d(1),nn.Flatten(),nn.Dropout(.15),nn.Linear(channels[-1],1))
        self.register_buffer('mean',torch.tensor([.485,.456,.406]).view(1,3,1,1)*255)
        self.register_buffer('scale',torch.tensor([.229,.224,.225]).view(1,3,1,1)*255)
    def forward(self,rgb):
        features=self.base((rgb.permute(0,3,1,2).float()-self.mean)/self.scale)
        x=self.bridge(features[-1])
        for layer,skip in zip(self.up,reversed(features[:-1])):
            x=layer(x,skip)
        mask=F.interpolate(self.mask(x),scale_factor=2,mode='bilinear',align_corners=False)
        return mask[:,0],self.presence(features[-1])[:,0]
class Export(nn.Module):
    def __init__(self,model):
        super().__init__();self.model=model
    def forward(self,rgb):
        mask,presence=self.model(rgb)
        return torch.sigmoid(mask),presence
def criterion(logits,presence,y):
    # Pixel loss on all images, soft Dice on pet images and an explicit presence head.
    y=(y>127).float()
    present=y.amax((1,2))
    probs=logits.float().sigmoid()
    dice=1-(2*(probs*y).sum((1,2))+1)/((probs+y).sum((1,2))+1)
    return (F.binary_cross_entropy_with_logits(logits.float(),y)+
            (dice*present).sum()/present.sum().clamp(min=1)+
            .22*F.binary_cross_entropy_with_logits(presence.float(),present))
@torch.inference_mode()
def dev_score(model,stream):
    model.eval()
    values=[]
    for rgb,m,ids in stream:
        out,logit=model(rgb.to(DEVICE,non_blocking=True))
        y=(m.to(DEVICE)>127)
        pred=(out>0)
        valid=torch.zeros_like(m,dtype=torch.bool)
        for i,j in enumerate(ids.tolist()):
            r=stream.dataset.rows[j]
            h,w=int(r['h']),int(r['w'])
            y0,x0=(320-h)//2,(320-w)//2
            valid[i,y0:y0+h,x0:x0+w]=True
        pred &= valid.to(DEVICE)
        inter=(pred&y).sum((1,2))
        union=(pred|y).sum((1,2))
        ok=y.any((1,2))
        values.extend((inter[ok]/union[ok]).cpu().tolist())
    return float(np.mean(values))
def train_one(kind,trainset,devset,cache,weights,out,epochs=12,bs=32,jobs=2):
    seed_all()
    model=Cutout(kind,weights).to(DEVICE,memory_format=torch.channels_last)
    start=time.time()
    print(kind,'params',sum(p.numel() for p in model.parameters()),'device',DEVICE)
    tr=loader(trainset,cache,True,bs,jobs); va=loader(devset,cache,False,bs,jobs)
    history=[];best=-1
    head=[p for n,p in model.named_parameters() if not n.startswith('base.')]
    opt=torch.optim.AdamW([{'params':model.base.parameters(),'lr':.0004},
                            {'params':head,'lr':.002}],weight_decay=.01)
    schedule=torch.optim.lr_scheduler.OneCycleLR(opt,[.00045,.0022],
         total_steps=len(tr)*epochs,pct_start=.16,div_factor=8,final_div_factor=60,cycle_momentum=False)
    scaler=torch.amp.GradScaler('cuda',enabled=DEVICE=='cuda')
    for ep in range(epochs):
        model.train()
        losses=torch.zeros((),device=DEVICE)
        for step,(rgb,m,ids) in enumerate(tr):
            rgb=rgb.to(DEVICE,non_blocking=True);m=m.to(DEVICE,non_blocking=True)
            opt.zero_grad(set_to_none=True)
            with torch.autocast(device_type=DEVICE,dtype=torch.float16,enabled=DEVICE=='cuda'):
                logits,score=model(rgb)
                loss=criterion(logits,score,m)
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(model.parameters(),max_norm=5.)
            scaler.step(opt);scaler.update();schedule.step()
            losses+=loss.detach()
            if ep==0 and step in (0,49,199):
                peak=torch.cuda.max_memory_reserved()/2**20 if DEVICE=='cuda' else 0
                print('step',step+1,'of',len(tr),'peak MiB',round(peak),'elapsed',round(time.time()-start,1),flush=True)
        sc=dev_score(model,va)
        item=dict(model=kind,epoch=ep+1,loss=round(losses.item()/len(tr),6),dev_iou=round(sc,6),
                  elapsed_s=round(time.time()-start,1))
        assert np.isfinite(item['loss'])
        history.append(item);print(item,flush=True)
        with (out/'metrics.jsonl').open('a') as f: print(json.dumps(item),file=f)
        if sc>best:
            best=sc
            save_file({n:t.cpu().contiguous() for n,t in model.state_dict().items()},str(out/(kind+'.safetensors')))
    model.load_state_dict(load_file(str(out/(kind+'.safetensors'))))
    model.eval()
    return model,history
