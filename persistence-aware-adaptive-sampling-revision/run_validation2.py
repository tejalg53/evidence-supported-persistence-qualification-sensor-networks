import json, numpy as np
from concurrent.futures import ThreadPoolExecutor
from build import build
from validate import *
B=dict(nct=1,ind='var',policy='quiescence')
JOBS=[('mixed',12345,dict(K=1,**B)),('sudden',20264,dict(K=3,probe=1,**B)),('gradual',28183,dict(K=1,integrity='noworse',dev='local',**B)),
 ('mixed',36102,dict(K=1,integrity='noworse',dev='local',probe=1,**B)),('impulse',12345,dict(K=2,imp_p=12,imp_m=1,obs=120000,**B)),
 ('impulse',20264,dict(K=1,integrity='noworse',dev='local',probe=1,imp_p=8,imp_m=2,obs=120000,**B)),('impulse',28183,dict(K=5,W=20,imp_p=12,imp_m=3,obs=120000,nct=1,ind='var')),
 ('transient',12345,dict(K=11,W=5,integrity='noworse',probe=1,nct=1)),('stable',44021,dict(K=2,nct=1)),('varb',12345,dict(K=1,integrity='noworse',dev='local',**B))]
def name(scen,seed,cfg): return 'v2_'+scen+'_'+str(seed)+'_'+'_'.join(f'{k}{v}' for k,v in sorted(cfg.items()))
def job(j):
    scen,seed,cfg=j
    return build(name(*j), fw_defs(scen,seed,cfg), seconds=cfg.get('obs',60000)/1000+1, adc=512 if scen in NEWPIN else 0)
with ThreadPoolExecutor(2) as ex: print(list(ex.map(job,JOBS)))
for j in JOBS:
    r=compare(name(*j),*j); print(r['name'][:80].ljust(82), r['times_equal'], r['data_equal'], r['n_samples'], r['first_mismatch'])
