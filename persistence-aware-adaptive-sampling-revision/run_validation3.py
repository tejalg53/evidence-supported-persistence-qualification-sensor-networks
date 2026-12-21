from concurrent.futures import ThreadPoolExecutor
from build import build
from validate import *
B=dict(nct=1,ind='var',policy='quiescence',dev='med3',integrity='noworse')
JOBS=[('mixed',12345,dict(K=3,K_up=1,K_dn=3,probe=1,**B)),('gradual',20264,dict(K=1,**B)),('impulse',28183,dict(K=3,K_up=1,K_dn=3,probe=1,imp_p=12,imp_m=1,obs=120000,**B)),
      ('impulse',36102,dict(K=1,imp_p=24,imp_m=2,obs=120000,**B)),('lnramp',12345,dict(K=3,K_up=1,K_dn=3,probe=1,**B)),('osc',44021,dict(K=3,K_up=1,K_dn=3,probe=1,**B))]
def name(scen,seed,cfg): return 'v3_'+scen+'_'+str(seed)+'_'+'_'.join(f'{k}{v}' for k,v in sorted(cfg.items()))
with ThreadPoolExecutor(2) as ex: list(ex.map(lambda j: build(name(*j), fw_defs(*j[:2], j[2]) if False else fw_defs(j[0],j[1],j[2]), seconds=j[2].get('obs',60000)/1000+1, adc=512 if j[0] in NEWPIN else 0), JOBS))
for j in JOBS:
    r=compare(name(*j),*j); print(r['name'][:70].ljust(72), r['times_equal'], r['data_equal'], r['n_samples'], r['first_mismatch'])
