import numpy as np, json
from concurrent.futures import ThreadPoolExecutor
from build import build
from validate import *
CF=json.load(open('cfgs3.json'))
base=dict(floor=1,replay_int=1000,obs=1440000)
JOBS=[('replay',0,dict(CF['PROPOSED'],**base)),('replay',0,dict(CF['V-QD-K1'],**base))]
def name(scen,seed,cfg): return 'fr_'+str(seed)+'_'+'_'.join(f'{k}{v}' for k,v in sorted(cfg.items()))
from study import load_trace
tr=load_trace('traces/uwa_30days.csv:0')
with ThreadPoolExecutor(2) as ex: print(list(ex.map(lambda j: build(name(*j), fw_defs(*j), seconds=1441, trace=tr), JOBS)), flush=True)
res=[]
for j in JOBS:
    r=compare(name(*j), j[0], j[1], j[2], tr.T.tolist()); print(r['name'][:70], r['times_equal'], r['data_equal'], r['n_samples']); res.append(r)
json.dump(res,open('fw_replay.json','w'),default=str)
