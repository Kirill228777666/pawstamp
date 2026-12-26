import {defineConfig,type Plugin} from 'vite';
import {gzipSync} from 'node:zlib';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {dirname,join} from 'node:path';
import react from '@vitejs/plugin-react';
import {viteSingleFile} from 'vite-plugin-singlefile';
// Emit precompressed WASM so the download budget holds even on plain static hosts.
function compactRuntime(inline:boolean):Plugin{
  const id='virtual:pawstamp-runtime';
  return {name:'pawstamp-runtime',
    resolveId(s){return s===id?'\0'+s:null;},
    load(s){
      if(s!=='\0'+id)return null;
      const dist=dirname(createRequire(import.meta.url).resolve('onnxruntime-web/wasm'));
      const code=readFileSync(join(dist,'ort-wasm-simd-threaded.wasm'));
      const compressed=gzipSync(code,{level:9});
      if(inline)return 'export default "data:application/octet-stream;base64,'+compressed.toString('base64')+'"';
      const asset=this.emitFile({type:'asset',name:'runtime.bin',source:compressed});
      return 'export default import.meta.ROLLUP_FILE_URL_'+asset+';';
    }};
}
export default defineConfig(({mode,command})=>{
  const offline=mode==='portable';
  return {
    base:'./',
    plugins:[react(),compactRuntime(offline||command==='serve'),...(offline?[viteSingleFile({removeViteModuleLoader:true})]:[])],
    build:{outDir:offline?'portable':mode==='static'?'static':'dist',assetsInlineLimit: offline?100_000_000:1024,chunkSizeWarningLimit:offline?40000:850,
      target:'es2022',modulePreload:false,sourcemap:false},
    server:{host:'127.0.0.1',fs:{strict:true}},
    optimizeDeps:{exclude:['onnxruntime-web']},
    define:{__PORTABLE__:JSON.stringify(offline||mode==='static')}
  };
});
