import json, sys, numpy as np, multiprocessing as mp
import model2 as M, metrics as X
def load_trace(p):
    """'traces/uwa_30days.csv:<day>' -> (minutes x 4) int array; a plain path loads a 4-column CSV"""
    if ':' in p:
        f, day = p.rsplit(':', 1)
        a = np.loadtxt(f, delimiter=',', skiprows=1, dtype=int)
        return a[a[:, 0] == int(day)][:, 2:]
    return np.loadtxt(p, delimiter=',', dtype=int)
from validate import model_run
SEEDS=[12345+7919*i for i in range(60)]
EVW={'gradual':[(1,20000,50000)],'sudden':[(2,30000,50000)],'mixed':[(1,20000,50000),(2,30000,50000)],
     'transient':[(2,30000,31200)],'lnramp':[(1,20000,50000)],'osc':[(1,20000,50000)],'varb':[(1,20000,50000)]}
TCLS={('K',10):953.9,('ES',10):1567.0,('K',5):605.3,('K',20):1368.3}
TCLS_VAR={}   # filled from firmware measurements of the VAR-only build
def tcls(cfg):
    if cfg.get('integrity') and cfg.get('dev')=='med3' and cfg.get('W',10)==10: return 1439.8
    if cfg.get('ind')=='var' and cfg.get('W',10)==10: return 1289.5 if cfg.get('integrity') else 953.4
    g='ES' if cfg.get('integrity') else 'K'; W=cfg.get('W',10)
    return TCLS.get((g,W), TCLS[(g,10)]*TCLS[('K',W)]/TCLS[('K',10)] if ('K',W) in TCLS else TCLS[(g,10)])
def one(job):
    scen, seed, cfg, extra = job
    trace = None
    if scen=='replay':
        trace = load_trace(extra['trace']).T.tolist()
    ev_scen = extra.get('ev_scen', scen)
    r = model_run(scen, seed, cfg, trace)
    mode = cfg.get('mode','adaptive')
    out = dict(scen=scen, seed=seed, cfg=cfg, tag=extra.get('tag'))
    tss = 5000 if scen!='replay' else 30000
    out['acq_ss'] = sum(1 for s in range(4) for t,_ in r['sensors'][s]['times'] if t >= tss)
    acq = sum(len(r['sensors'][s]['times']) for s in range(4)); out['acq']=acq
    ncls = sum(len(r['sensors'][s]['log']) for s in range(4)); out['ncls']=ncls
    dur = M.OBS_MS/1000
    tc = 0 if mode!='adaptive' else tcls(cfg)
    if mode=='threshold': tc = 30.0     # comparison+bookkeeping; measured order of tens of us
    for radio in ('none','nrf24','lora'):
        e = X.energy(acq, ncls if mode=='adaptive' else acq, tc, dur, radio); out['E_'+radio]=e['total']; out['Ecls_'+radio]=e['cls']
    if mode=='adaptive':
        out['raw']=sum(r['sensors'][s].get('raw_tr', 0) for s in range(4)) if 'raw_tr' in r['sensors'][0] else None
        rt=ct=0
        for s in range(4):
            lg=r['sensors'][s]['log']
            rt+=sum(1 for a,b in zip(lg,lg[1:]) if a[3]!=b[3]); ct+=sum(1 for a,b in zip(lg,lg[1:]) if a[6]!=b[6])
        out['raw_tr']=rt; out['conf_tr']=ct
        nr,nc = X.noise_only_suppression(r, EVW.get(ev_scen,[]))
        out['noise_raw']=nr; out['noise_conf']=nc
        out['switches']=sum(X.switches(r,s) for s in range(4))
        out['det']={f'{ch}_{a}': X.detect(r,ch,a,b) for (ch,a,b) in EVW.get(ev_scen,[])}
        if extra.get('det_until'):
            out['det']={f'{ch}_{a}': X.detect(r,ch,a,extra['det_until']) for (ch,a,b) in EVW.get(ev_scen,[])}
        # escalation on transient channel inside the post-pulse window
        if scen=='impulse':
            lg=r['sensors'][2]['log']
            out['imp_esc']=sum(1 for a,b in zip(lg,lg[1:]) if b[6]>a[6] and b[0]>=10000)
            out['imp_acq']=len(r['sensors'][2]['times'])
            out['imp_spk']=sum(1 for t,v in r['sensors'][2]['times'] if v is not None and v>612)
        if 'transient' in scen or scen=='pulsew':
            out['tr_conf_esc'] = any(rec[6] > X.conf_state_at(r,2,30000) for rec in r['sensors'][2]['log'] if 30000<=rec[0]<30000+M.WINDOW*1000+15000)
    # fidelity
    fid={}
    t0 = 4500 if scen!='replay' else 25999   # replay: compare at the end of each 1-s record
    for s in range(4):
        tv=[(t,v) for t,v in r['sensors'][s]['times'] if v is not None]
        if not tv: continue
        ts,vs=zip(*tv)
        ref=lambda t,s=s: X.clean_signal(s,t,scen)
        fid[f'all_{s}']=X.zoh_rmse(ts,vs,ref,t0,M.OBS_MS,step=50 if scen!='replay' else 1000)[0]
        for (ch,a,b) in EVW.get(ev_scen,[]):
            if ch==s: fid[f'ev_{s}_{a}']=X.zoh_rmse(ts,vs,ref,a,b)
    out['fid']=fid
    return out
def run(jobs, path, procs=2):
    with mp.Pool(procs) as p: res=p.map(one, jobs, chunksize=4)
    json.dump(res, open(path,'w'))
    return res
