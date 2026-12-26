/** Return a bounded, aspect-preserving window around a tap on the original. */
export function cropbox(w,h,cx=.5,cy=.5,z=2){
  if(!Number.isInteger(w)||!Number.isInteger(h)||w<1||h<1||![cx,cy,z].every(Number.isFinite)||z<1||z>6)throw Error('crop');
  const width=Math.max(1,Math.round(w/z)),height=Math.max(1,Math.round(h/z));
  const x=Math.max(0,Math.min(w-width,Math.round(cx*w-width*.5)));
  const y=Math.max(0,Math.min(h-height,Math.round(cy*h-height*.5)));
  return {x,y,width,height};
}
