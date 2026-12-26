import test from 'node:test';
import assert from 'node:assert/strict';
import {cropbox} from '../shared/focus.mjs';
test('The focus selector covers edges at any position and keeps integer bounds',()=>{
  assert.deepEqual(cropbox(320,241),{x:80,y:60,width:160,height:121});
  assert.deepEqual(cropbox(320,241,.875,.375,2),{x:160,y:30,width:160,height:121});
  for(const w of [40,151,320,407,1800])for(const h of [40,189,321,1000,1800]){
    for(const z of [1,1.3,1.75,2,2.1,3,4,5.6,6]){
      for(let i=0;i<=100;i++){
        const a=i/100,b=1-a;
        const {x,y,width,height}=cropbox(w,h,a,b,z);
        assert.ok(x>=0&&y>=0&&x+width<=w&&y+height<=h);
        assert.ok(x<=w*a && x+width>=w*a && y<=h*b && y+height>=h*b);
        assert.ok(Math.abs(width-w/z)<=.500001&&Math.abs(height-h/z)<=.500001);
      }
    }
  }
  for(const z of [0,.5,7,Infinity,NaN])assert.throws(()=>cropbox(100,50,.5,.5,z));
});
