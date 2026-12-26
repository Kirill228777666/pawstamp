import policy from './policy.json';
export type Fit={x:number,y:number,w:number,h:number};
export type Prediction={alpha:Float32Array,fit:Fit,auto:boolean,features:number[],
                        score:number,box:Fit,ms:number,version:string};
const S=320;
export function calibrate(a:Float32Array,b:Float32Array,z:number,fit:Fit):Prediction{
  const {x:x0,y:y0,w,h}=fit, area=w*h;
  let intersection=0,union=0,n=0,inside=0,outside=0,fuzzy=0;
  let xmin=w,xmax=-1,ymin=h,ymax=-1;
  const alpha=new Float32Array(area);
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const px=x0+x,base=(y+y0)*S;
    const u=a[base+px],v=policy.flip?b[base+S-1-px]:u;
    const p=(u+v)/2;
    const fg=u>=policy.pixel,fg2=v>=policy.pixel;
    if(fg&&fg2)intersection++;
    if(fg||fg2)union++;
    if(p>=policy.pixel){
      inside+=p; n++;
      if(x<xmin)xmin=x;if(x>xmax)xmax=x;if(y<ymin)ymin=y;if(y>ymax)ymax=y;
    }else outside+=p;
    if(p>.2&&p<.8)fuzzy++;
    alpha[y*w+x]=p;
  }
  const f=[Math.min(12,Math.max(-12,z)),inside/Math.max(1,n+outside),intersection/Math.max(1,union),
    Math.sqrt(n/area),fuzzy/Math.max(1,n+fuzzy),inside/Math.max(1,n)];
  const means=policy.means as number[],sd=policy.sd as number[],coef=policy.coef as number[];
  const p=policy.ready?1/(1+Math.exp(-(policy.intercept+f.reduce((s,v,j)=>s+(v-means[j])/sd[j]*coef[j],0)))):f[1];
  return {alpha,fit,auto:n/area>=.015&&p>=policy.cut,score:p,features:f,
    box:n?{x:xmin/w,y:ymin/h,w:(xmax-xmin+1)/w,h:(ymax-ymin+1)/h}:{x:0,y:0,w:1,h:1},ms:0,version:policy.version};
}
