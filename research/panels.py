"""Publication figures from aggregate statistics and derived geometry only."""
import numpy as np,pandas as pd,matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter,MaxNLocator
from matplotlib.patches import Patch
from pathlib import Path
import cv2
from measure import frame_rgb,infer_pair,features
navy='#142d43'; rust='#b6311e'; green='#126b62'; wheat='#e8bd6d'; quiet='#637481'; line='#d8dedf'
def paper():
    plt.rcParams.update({'font.family':'DejaVu Sans','axes.titlesize':13,'axes.titleweight':'bold',
        'font.size':10,'axes.spines.right':False,'axes.spines.top':False,'axes.spines.left':False,
        'axes.edgecolor':line,'axes.titlelocation':'left','axes.labelcolor':navy,'xtick.color':quiet,
        'ytick.color':navy,'text.color':navy,'figure.dpi':115,'axes.axisbelow':True,
        'ytick.major.size':0,'xtick.major.size':0,'axes.titlepad':13,'axes.labelpad':7})
def save_chart(fig,out,name):
    fig.savefig(Path(out)/(name+'.png'),dpi=165,bbox_inches='tight',pad_inches=.2,facecolor='white')
    plt.show()
    plt.close(fig)
def training_chart(history,compare,out):
    fig,ax=plt.subplots(1,2,figsize=(11,3.8),layout='constrained',gridspec_kw={'width_ratios':[1.45,1]})
    for (name,d),color in zip(history.items(),[green,rust]):
        a=pd.DataFrame(d['history'])
        ax[0].plot(a.epoch,a.dev_iou,lw=2.2,marker='o',ms=4,color=color,label=name.title())
        k=a.dev_iou.idxmax()
        ax[0].scatter(a.epoch[k],a.dev_iou[k],s=90,facecolors='none',edgecolors=color,lw=1.6,zorder=3)
    ax[0].set(title='Single view on 407 development photos',xlabel='Epoch',ylabel='Mean foreground IoU')
    ax[0].set_xticks([1,3,5,7,9,11,14])
    ax[0].grid(axis='y',color=line);ax[0].legend(frameon=False,loc='lower right')
    labels=['Small · FP32','Small · packed','Large · FP32','Large · packed']
    data=[compare[k][prec] for k in ('small','large') for prec in ('full','half')]
    size=np.array([r['size']/1e6 for r in data])
    ax[1].barh(labels,size,color=[quiet,green,quiet,rust],height=.62)
    for i,x in enumerate(size):
        ax[1].text(x+.24,i,f'{x:.2f} MB',va='center',fontsize=9)
    ax[1].set(xlim=(0,max(size)*1.34),title='Bytes delivered per graph',xlabel='Megabytes, decimal')
    ax[1].invert_yaxis()
    save_chart(fig,out,'01-development')
def routing_chart(frontier,cut,report,out):
    fig,ax=plt.subplots(1,2,figsize=(11,3.85),layout='constrained')
    d=frontier[frontier.picked>=40].sort_values('coverage')
    chosen=d[d.cut==cut].iloc[0]
    ax[0].plot(d.coverage,d.precision,color=green,lw=2.0)
    ax[0].axhline(.94,c=quiet,ls='--',lw=1)
    ax[0].scatter(chosen.coverage,chosen.precision,s=80,color=rust,zorder=3)
    ax[0].annotate(f'Locked cut {cut:.2f}',xy=(chosen.coverage,chosen.precision),
        xytext=(.07,.8),arrowprops={'arrowstyle':'->','color':rust,'lw':1.2},color=rust)
    ax[0].set(title='Development · held-out fold predictions',xlabel='Pet photos automatically cut out',
              ylabel='Usable among all selected',xlim=(0,1.02),ylim=(min(.65,d.precision.min()-.05),1.01))
    ax[0].grid(axis='y',color=line)
    b=pd.DataFrame(report['calibration'])
    ax[1].plot([0,1],[0,1],c=quiet,ls='--',lw=1)
    ax[1].scatter(b.p,b.actual,s=58,color=green)
    for r in b.itertuples():
        ax[1].annotate(f'{r.n:,}',(r.p,r.actual),textcoords='offset points',xytext=(-9 if r.p>.85 else 9,6 if r.actual<=.88 else -17),
                       ha='right' if r.p>.85 else 'left',fontsize=9)
    ax[1].set(title='Test · usability by score bin',xlabel='Mean estimated probability',
              ylabel='Observed usable fraction',xlim=(-.035,1.035),ylim=(-.02,1.035))
    for a in ax:
        a.xaxis.set_major_formatter(PercentFormatter(1,0));a.yaxis.set_major_formatter(PercentFormatter(1,0))
    save_chart(fig,out,'03-routing')
def metric_chart(report,out):
    fig,ax=plt.subplots(1,2,figsize=(11,4.2),layout='constrained')
    keys=['frame','ellipse','prior','shape_tuned','grabcut','raw','fused']
    labels=['Everything','Fixed ellipse','Mean shape','Tuned shape','GrabCut','Single view','Two views']
    vals=[report['means'][k] for k in keys]
    ax[0].barh(labels,vals,color=[quiet]*4+[navy,green,green],height=.65)
    for i,v in enumerate(vals):
        ax[0].text(v+.014,i,f'{v:.3f}',va='center',fontsize=9)
    ax[0].set(title='One vote per pet photo',xlim=(0,1.04),xlabel='Mean foreground IoU')
    ax[0].invert_yaxis()
    s=pd.DataFrame(report['slices'])
    ax[1].scatter(s.mean_iou,s.slice,color=navy,s=37,label='Mean IoU')
    ax[1].scatter(s.coverage,s.slice,color=rust,s=32,label='Automatic fraction',marker='D')
    ax[1].set(title='Difficult photos can fall back to a frame',xlim=(0,1.02))
    ax[1].legend(frameon=False,ncol=2,loc='upper center',bbox_to_anchor=(.5,-.05),fontsize=9)
    ax[1].invert_yaxis()
    for a in ax:a.grid(axis='x',color=line,lw=.7)
    save_chart(fig,out,'02-heldout')
def domain_chart(transfer,out):
    frame=pd.DataFrame(transfer['groups']).set_index('group')
    keys=['Clear face proxy','Near','Face','Human','Group','Blur','Occlusion','Collage']
    s=frame.loc[keys].sort_values('rate')
    fig,ax=plt.subplots(figsize=(10.5,4.4),layout='constrained')
    for i,(name,r) in enumerate(s.iterrows()):
        start=0;rate=r.rate
        ax.barh(i,rate,color=green,height=.64)
        ax.barh(i,1-rate,left=rate,color='#e8e1d3',height=.64)
        ax.text(1.015,i,f'{rate:.1%}   ({int(r.n):,})',va='center',fontsize=9)
    ax.set_yticks(range(len(s)),labels=s.index)
    ax.set(title='PetFinder.my starter photos · fraction receiving cutouts by default',xlim=(0,1.22))
    ax.set_xticks(np.arange(0,1.01,.2));ax.xaxis.set_major_formatter(PercentFormatter(1,0))
    ax.legend(handles=[Patch(color=green,label='Cutout'),Patch(color='#e8e1d3',label='Frame')],
              loc='upper left',bbox_to_anchor=(0,-.06),frameon=False,ncol=2)
    save_chart(fig,out,'05-transfer')
def error_chart(table,session,cache,out):
    """Only error-density maps are released. No individual image or mask leaves the evaluation cache."""
    from matplotlib.colors import LinearSegmentedColormap
    groups=[('One animal',table.n==1),('Several masks',table.n>1),('Small area',(table.n>0)&(table.fraction<.1))]
    fig,ax=plt.subplots(2,len(groups),figsize=(9,5.9),layout='constrained')
    arrays=[];counts=[]
    for title,keep in groups:
        subset=table[keep].copy()
        subset['order']=subset.id.map(lambda x:__import__('hashlib').sha256(('map01-'+x).encode()).hexdigest())
        subset=subset.sort_values('order').head(128)
        errors=[]
        for r in subset.itertuples():
            im=cv2.imread(str(cache/(r.id+'.png')),cv2.IMREAD_UNCHANGED)
            truth=im[:,:,3]>127
            rgb,box=frame_rgb(im)
            _,pred=features(*infer_pair(session,rgb,box))
            assert abs(float((pred&truth).sum()/max(1,(pred|truth).sum()))-r.fused)<1.e-6
            errors.append([cv2.resize(e.astype('float32'),(56,56),interpolation=cv2.INTER_AREA)
                             for e in [truth&~pred,pred&~truth]])
        arrays.append(np.mean(errors,axis=0));counts.append(len(errors))
    cmap=LinearSegmentedColormap.from_list('ink',['#fff9ef','#f2ca8b','#c6462b','#441934'])
    vmax=max(float(m.max()) for m in arrays)
    for j,(title,_) in enumerate(groups):
        for i in [0,1]:
            pic=ax[i,j].imshow(arrays[j][i],vmin=0,vmax=vmax,cmap=cmap,interpolation='nearest')
            ax[i,j].set_xticks([]);ax[i,j].set_yticks([])
            if i==0:ax[i,j].set_title(f'{title} · {counts[j]}',fontsize=11,loc='center')
            if j==0:ax[i,j].set_ylabel(['Missed pet','Extra background'][i],fontsize=10)
            ax[i,j].spines['bottom'].set_visible(False)
    c=fig.colorbar(pic,ax=ax,shrink=.83,aspect=30)
    c.ax.yaxis.set_major_formatter(PercentFormatter(1,1))
    c.set_label('Mean share of this location in error')
    save_chart(fig,out,'04-errors')
