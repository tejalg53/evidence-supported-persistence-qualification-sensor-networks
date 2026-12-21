import json, numpy as np
from concurrent.futures import ThreadPoolExecutor
from build import build
from validate import *
tr = np.loadtxt('traces/replay_test.csv',delimiter=',',dtype=int)
JOBS=[('stable',20240,dict(K=2)),('gradual',14142,dict(K=1)),('sudden',16180,dict(K=3)),('transient',17320,dict(K=2)),('transient_ctrl',17320,dict(K=2)),
 ('lnramp',12345,dict(K=2)),('osc',12345,dict(K=2)),('varb',12345,dict(K=2)),('osc_ctrl',12345,dict(K=2)),
 ('mixed',20240,dict(K=2,integrity='noworse')),('transient',17320,dict(K=2,integrity='noworse')),
 ('mixed',20240,dict(K=2,policy='quiescence')),('mixed',20240,dict(K=3,K_up=1,K_dn=3,policy='quiescence',integrity='noworse')),
 ('transient',17320,dict(K=2,W=5)),('mixed',22360,dict(K=3,W=20)),('mixed',26457,dict(K=2,ind='var')),('mixed',26457,dict(K=2,mult=0.7)),
 ('mixed',27182,dict(mode='threshold',thr=0.05)),('stable',27182,dict(mode='threshold',thr=0.02)),('transient',30103,dict(K=2,pulse=3500)),
 ('replay',1,dict(K=2,floor=1,replay_int=1000,obs=120000))]
def name(scen,seed,cfg): return 'val_'+scen+'_'+str(seed)+'_'+'_'.join(f'{k}{v}' for k,v in sorted(cfg.items()))
def job(j):
    scen,seed,cfg=j; n=name(*j)
    build(n, fw_defs(scen,seed,cfg), seconds=cfg.get('obs',60000)/1000+1, trace=tr if scen=='replay' else None, adc=512 if scen in NEWPIN else 0)
    return compare(n,scen,seed,cfg,tr.T.tolist() if scen=='replay' else None)
with ThreadPoolExecutor(2) as ex:
    res=list(ex.map(job,JOBS))
for r in res: print(r)
json.dump(res,open('validation.json','w'),indent=1,default=str)
