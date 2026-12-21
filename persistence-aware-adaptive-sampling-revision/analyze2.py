import json, numpy as np, collections
def load(w): return json.load(open(f'res_{w}.json'))
def ci(x):
    x=np.asarray(x,float); m=x.mean(); h=1.96*x.std(ddof=1)/np.sqrt(len(x)) if len(x)>1 else 0; return m,h
def group(res,key=lambda r:(r['scen'],r['tag'])):
    g=collections.defaultdict(list)
    for r in res: g[key(r)].append(r)
    return g
