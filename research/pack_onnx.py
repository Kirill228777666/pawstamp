"""Export deployment graphs. Cast *weights* back to FP32 before compute for CPU / WASM compatibility."""
from pathlib import Path
import numpy as np
import warnings,hashlib,time,json
def filehash(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def export_pair(kind,source,full_path,packed_path):
    import onnx, torch
    from onnx import helper,numpy_helper,TensorProto
    from safetensors.torch import load_file
    from petnet import Cutout,Export
    cpu=Cutout(kind)
    cpu.load_state_dict(load_file(str(source),device='cpu'))
    cpu=Export(cpu.eval()).eval()
    x=torch.full((1,320,320,3),128,dtype=torch.uint8)
    with torch.inference_mode(), warnings.catch_warnings():
        warnings.simplefilter('ignore',DeprecationWarning)
        torch.onnx.export(cpu,x,str(full_path),opset_version=17,dynamo=False,input_names=['rgb'],output_names=['mask','presence'])
    model=onnx.load(str(full_path))
    onnx.checker.check_model(model)
    prefix=[]
    stats=dict(fp32_bytes=full_path.stat().st_size,half_storage_values=0,casts=0)
    for tensor in model.graph.initializer:
        if tensor.data_type!=TensorProto.FLOAT: continue
        a=numpy_helper.to_array(tensor)
        if a.size<192 or a.ndim<2 or np.max(np.abs(a))>65000: continue
        nm=tensor.name
        tensor.CopyFrom(numpy_helper.from_array(a.astype(np.float16),name=nm+'_stored_as_half'))
        prefix.append(helper.make_node('Cast',[tensor.name],[nm],name='inflate_'+nm,to=TensorProto.FLOAT))
        stats['casts']+=1
        stats['half_storage_values']+=int(a.size)
    old=list(model.graph.node)
    del model.graph.node[:]
    model.graph.node.extend(prefix+old)
    onnx.checker.check_model(model)
    onnx.save(model,str(packed_path))
    stats.update(packed_bytes=packed_path.stat().st_size,fp32_sha=filehash(full_path),packed_sha=filehash(packed_path),
                 source_sha=filehash(source))
    return stats
if __name__=='__main__':
    import sys,torch
    torch.set_num_threads(2)
    root=Path(sys.argv[2]) if len(sys.argv)>2 else Path('work/experiments/PS-OI-01')
    name=sys.argv[1]
    assert (root/(name+'.json')).exists(), 'Wait for the completed training history before exporting.'
    res=export_pair(name,root/(name+'.safetensors'),root/(name+'_full.onnx'),root/(name+'_half.onnx'))
    print(res)
    (root/(name+'_export.json')).write_text(json.dumps(res,indent=2))
