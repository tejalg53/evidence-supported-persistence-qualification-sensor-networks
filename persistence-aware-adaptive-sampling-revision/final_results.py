"""Every number quoted in the revised manuscript is produced here from res_*.json (model runs that are
bit-exact with the emulated firmware) and from the firmware logs in runs/."""
import json, numpy as np, collections
from analyze2 import load, group, ci
import metrics as X
OUT={}
TCLS={'ORIG':953.0,'V-BO-K2':682.5,'V-QD-K1':692.2,'V-QD-K3':692.2,'V-QD-K3P':706.7,'V-QD-ESm':1072.0,'V-QD-ESh':1193.2,'PROPOSED':1193.2,'F-PROPOSED':1556.9}
def energy(r, tag, dur):
    acq=r['acq']; act=max(acq-24,0)
    t=TCLS.get(tag,0.0)
    out={}
    for radio in ('none','nrf24','lora'):
        e=X.energy(acq, act, t, dur, radio); out[radio]=e['total']; out[radio+'_cls']=e['cls']
    return out
def detsum(R,k):
    d=[r['det'][k] for r in R]; dd=[x/1000 for x in d if x is not None]
    m,h=ci(dd) if len(dd)>1 else ((dd[0] if dd else float('nan')),0)
    return dict(rate=len(dd)/len(d), lat=m, lat_ci=h)
# ---------------- A3 synthetic main ----------------
A=group(load('A3'))
SC=['stable','gradual','sudden','mixed','lnramp','osc','varb']
TAGS=['FIXED','THR0.01','THR0.02','THR0.03','THR0.05','THR0.08','THR0.12','ORIG','V-BO-K2','V-QD-K1','V-QD-K3','V-QD-K3P','V-QD-ESm','V-QD-ESh','PROPOSED','F-PROPOSED']
OUT['A']={}
for sc in SC:
    fx=A[(sc,'FIXED')]; fss=np.mean([r['acq_ss'] for r in fx]); ftot=np.mean([r['acq'] for r in fx])
    for t in TAGS:
        R=A[(sc,t)]; o={}
        ss=[100*(1-r['acq_ss']/f['acq_ss']) for r,f in zip(R,fx)]; o['ss'],o['ss_ci']=ci(ss)
        tot=[100*(1-r['acq']/f['acq']) for r,f in zip(R,fx)]; o['tot'],_=ci(tot)
        if 'conf_tr' in R[0]:
            o['conf_tr']=np.mean([r['conf_tr'] for r in R]); o['raw_tr']=np.mean([r['raw_tr'] for r in R]); o['switches']=np.mean([r['switches'] for r in R])
            C=A.get((sc+'_ctrl',t))
            for k in R[0]['det']:
                o['det_'+k]=detsum(R,k)
                if C: o['chance_'+k]=sum(c['det'][k] is not None for c in C)/len(C)
        for k in [k for k in R[0]['fid'] if k.startswith('ev_')]: o['rmse_'+k]=float(np.mean([r['fid'][k][0] for r in R]))
        E=[energy(r,t,60.0) for r in R]
        for radio in ('none','nrf24','lora'): o['E_'+radio]=float(np.mean([e[radio] for e in E]))
        OUT['A'][f'{sc}|{t}']=o
# ---------------- C3 ablation ----------------
C=group(load('C3')); OUT['C']={}
for sc,ev in [('gradual','1_20000'),('sudden','2_30000'),('lnramp','1_20000'),('osc','1_20000'),('varb','1_20000')]:
    for ind in ['var','vartrd','full']:
        for g in ['K1','PROP']:
            R=C[(sc,f'{ind}-{g}')]; Q=C[(sc+'_ctrl',f'{ind}-{g}')]; S0=C[('stable',f'{ind}-{g}')]
            d=detsum(R,ev); d['chance']=sum(q['det'][ev] is not None for q in Q)/len(Q)
            d['acq_ss_stable']=float(np.mean([r['acq_ss'] for r in S0])); d['conf_tr_stable']=float(np.mean([r['conf_tr'] for r in S0]))
            OUT['C'][f'{sc}|{ind}|{g}']=d
# ---------------- B3 window x K x gate ----------------
B=group(load('B3')); OUT['B']={}
gates=[f'K{K}' for K in [1,2,3,5,8,11,16,21]]+['ESm','ESh','PROPOSED']
for W in [5,10,20]:
    for g in gates:
        o={}
        for p in [48,12]:
            for m in [1,2,3]:
                R=B[('impulse',f'W{W}-{g}-p{p}-m{m}')]
                o[f'esc_p{p}_m{m}']=float(np.mean([r['imp_esc'] for r in R])); o[f'acq_p{p}_m{m}']=float(np.mean([r['imp_acq'] for r in R]))
                o[f'spk_p{p}_m{m}']=float(np.mean([r['imp_spk'] for r in R]))
        for sc,k in [('sudden','2_30000'),('gradual','1_20000')]:
            o['det_'+sc]=detsum(B[(sc,f'W{W}-{g}')],k)
            Q=B[(sc+'_ctrl',f'W{W}-{g}')]; o['chance_'+sc]=sum(q['det'][k] is not None for q in Q)/len(Q)
        o['stable_conf_tr']=float(np.mean([r['conf_tr'] for r in B[('stable',f'W{W}-{g}')]]))
        OUT['B'][f'W{W}|{g}']=o
# ---------------- D3 replay ----------------
D=group(load('D3'), key=lambda r:r['tag']); meta=json.load(open('traces/meta.json')); sc=meta['scale']; names=['Tair','RelH','Radn','Spd']
OUT['D']={'days':meta['days'],'n_contiguous':meta['n_contiguous']}
fx=D['FIXED']; OUT['D']['fixed_acq_ss']=float(np.mean([r['acq_ss'] for r in fx]))
for t in D:
    R=D[t]; o={}
    red=[100*(1-r['acq_ss']/f['acq_ss']) for r,f in zip(R,fx)]; o['red'],o['red_ci']=ci(red)
    for s,n in enumerate(names): o['rmse_'+n]=float(np.mean([r['fid'][f'all_{s}'] for r in R])*sc[n])
    o['switches']=float(np.mean([r.get('switches',np.nan) for r in R])) if 'switches' in R[0] else None
    o['conf_tr']=float(np.mean([r['conf_tr'] for r in R])) if 'conf_tr' in R[0] else None
    E=[energy(r,t,1440.0) for r in R]
    for radio in ('none','nrf24','lora'): o['E_'+radio]=float(np.mean([e[radio] for e in E])); o['Ecls_'+radio]=float(np.mean([e[radio+'_cls'] for e in E]))
    OUT['D'][t]=o
# ---------------- energy model constants ----------------
OUT['energy']=dict(lora_toa_ms=X.lora_toa()*1e3, E_lora_mJ=X.RADIOS['lora']*1e3, E_nrf_uJ=X.RADIOS['nrf24']*1e6,
                   E_acq_uJ=(X.VCC*X.I_ACT*X.T_ADC+X.SENSOR['V']*X.SENSOR['I']*X.SENSOR['t'])*1e6,
                   E_cls_uJ={k:X.VCC*X.I_ACT*v*1e-6*1e6 for k,v in TCLS.items()})
json.dump(OUT,open('results_final.json','w'),indent=1,default=float)
print('ok', len(OUT['A']), len(OUT['B']), len(OUT['C']), len(OUT['D']))
