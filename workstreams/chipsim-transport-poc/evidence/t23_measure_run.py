import os, sys, json, time, subprocess, threading, glob, shutil
WORK="/marimo/chipsim_boltz_t23"
VENV=f"{WORK}/venv/bin"
os.environ["HF_HOME"]=f"{WORK}/hf"
CACHE=f"{WORK}/boltz_cache"; os.makedirs(CACHE, exist_ok=True)
INP=f"{WORK}/inputs"; os.makedirs(INP, exist_ok=True)
OUT=f"{WORK}/outputs"; os.makedirs(OUT, exist_ok=True)
RESULTS=f"{WORK}/results.jsonl"

panel=json.load(open(f"{WORK}/panel_sequences.json"))
# Two representative compounds (same ligands used in the T22 ABCB1 run, for comparability).
COMPOUNDS={
 "C0":"Oc1cc(O)c2c(c1)OC(c1ccc(O)c(O)c1)C(O)C2",
 "C1":r"C/C=C\C#CCC/C=C\C=C\C(=O)NCC(C)C",
}

def gpu_mem_used():
    r=subprocess.run(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],capture_output=True,text=True)
    try: return int(r.stdout.strip().split("\n")[0])
    except: return -1

class Sampler(threading.Thread):
    def __init__(self): super().__init__(daemon=True); self.stop=False; self.peak=0
    def run(self):
        while not self.stop:
            m=gpu_mem_used()
            if m>self.peak: self.peak=m
            time.sleep(0.25)

def write_yaml(path, seq, smiles):
    y=f"""version: 1
sequences:
  - protein:
      id: A
      sequence: {seq}
  - ligand:
      id: B
      smiles: '{smiles}'
properties:
  - affinity:
      binder: B
"""
    open(path,"w").write(y)

def run_boltz(name, seq, smiles, tag):
    ydir=f"{INP}/{name}"; os.makedirs(ydir, exist_ok=True)
    ypath=f"{ydir}/{name}.yaml"; write_yaml(ypath, seq, smiles)
    odir=f"{OUT}/{name}"
    if os.path.exists(odir): shutil.rmtree(odir)
    os.makedirs(odir, exist_ok=True)
    base=gpu_mem_used()
    s=Sampler(); s.start()
    t0=time.time()
    cmd=[f"{VENV}/boltz","predict",ypath,"--use_msa_server","--out_dir",odir,"--cache",CACHE,
         "--accelerator","gpu","--devices","1","--output_format","pdb","--override","--no_kernels"]
    p=subprocess.run(cmd,capture_output=True,text=True)
    dt=time.time()-t0
    s.stop=True; s.join()
    aff={}; conf={}
    for f in glob.glob(f"{odir}/**/affinity*.json",recursive=True):
        try: aff=json.load(open(f))
        except: pass
    for f in glob.glob(f"{odir}/**/confidence*.json",recursive=True):
        try: conf=json.load(open(f)); break
        except: pass
    rec={"name":name,"tag":tag,"rc":p.returncode,"wall_s":round(dt,2),
         "peak_mem_mib":s.peak,"base_mem_mib":base,"peak_over_base_mib":s.peak-base,
         "seq_len":len(seq),
         "affinity_present":bool(aff),"confidence_present":bool(conf),
         "stderr_tail":p.stderr[-800:] if p.returncode!=0 else ""}
    with open(RESULTS,"a") as fh: fh.write(json.dumps(rec)+"\n")
    print(f"{tag} rc={rec['rc']} wall={rec['wall_s']}s peak={rec['peak_mem_mib']}MiB over_base={rec['peak_over_base_mib']}MiB aff={rec['affinity_present']} conf={rec['confidence_present']}",flush=True)
    return rec

print("WARMUP start", flush=True)
r=run_boltz("warmup","MKTAYIAKQR","CCO","warmup")
print("warmup rc",r["rc"],"wall",r["wall_s"],"peak_mib",r["peak_mem_mib"],flush=True)

# measure the two unmeasured panel proteins: first per protein = MSA gen, second = cache
order=[("ABCG2",panel["ABCG2"]),("SLC15A1",panel["SLC15A1"])]
for gene,info in order:
    seq=info["sequence"]
    for ci,(cid,smi) in enumerate(COMPOUNDS.items()):
        tag=f"{gene}|{cid}|{'MSAGEN' if ci==0 else 'MSACACHE'}"
        run_boltz(f"{gene}_{cid}",seq,smi,tag)
print("ALL_DONE", flush=True)
