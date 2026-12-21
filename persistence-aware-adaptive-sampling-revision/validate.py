import json, sys, os, numpy as np
from concurrent.futures import ThreadPoolExecutor
from build import build
import model2 as M
MODES={'stable':'MODE_STABLE','gradual':'MODE_GRADUAL_CHANGE','sudden':'MODE_SUDDEN_DISTURBANCE','mixed':'MODE_MIXED_SENSORS',
 'transient':'MODE_TRANSIENT_DISTURBANCE','transient_ctrl':'MODE_TRANSIENT_CTRL','lnramp':'MODE_LOWNOISE_RAMP','osc':'MODE_OSCILLATION',
 'varb':'MODE_VARIANCE_BURST','lnramp_ctrl':'MODE_LOWNOISE_RAMP_CTRL','osc_ctrl':'MODE_OSCILLATION_CTRL','varb_ctrl':'MODE_VARIANCE_BURST_CTRL','replay':'MODE_REPLAY','impulse':'MODE_IMPULSE'}
NEWPIN={'lnramp','osc','varb','lnramp_ctrl','osc_ctrl','varb_ctrl','impulse'}
def fw_defs(scen, seed, cfg):
    d={'RANDOM_SEED':f'{seed}UL','PERSISTENCE_K':cfg.get('K',2)}
    mode=cfg.get('mode','adaptive')
    if mode=='threshold': d['EXPERIMENT_MODE']='MODE_THRESHOLD_BASELINE'; d['BASELINE_SIGNAL_SOURCE']=MODES[scen]; d['THRESHOLD_VALUE']=f"{cfg.get('thr',0.05)}f"
    elif mode=='fixed': d['EXPERIMENT_MODE']='MODE_FIXED_RATE'; d['BASELINE_SIGNAL_SOURCE']=MODES[scen]
    else: d['EXPERIMENT_MODE']=MODES[scen]
    if cfg.get('K_up'): d['PERSISTENCE_K_UP']=cfg['K_up']
    if cfg.get('K_dn'): d['PERSISTENCE_K_DN']=cfg['K_dn']
    if cfg.get('integrity'): d['GATE_TYPE']='GATE_EVIDENCE'
    if cfg.get('policy')=='quiescence': d['INTERVAL_POLICY']='POLICY_QUIESCENCE'
    if cfg.get('W'): d['WINDOW_SIZE']=cfg['W']
    if cfg.get('ind'): d['INDICATOR_SET']={'var':'INDICATOR_VAR_ONLY','vartrd':'INDICATOR_VAR_TRD'}[cfg['ind']]
    if cfg.get('mult'): d['THRESHOLD_MULT']=f"{cfg['mult']}f"
    if cfg.get('nct'): d['THRESHOLD_SET']=1
    if cfg.get('probe'): d['EVIDENCE_PROBE']=1
    if 'imp_p' in cfg: d['IMPULSE_PERIOD']=cfg['imp_p']
    if 'imp_m' in cfg: d['IMPULSE_BURST']=cfg['imp_m']
    if cfg.get('dev')=='local': d['EVIDENCE_DEV_LOCAL']=1
    if cfg.get('dev')=='med3': d['EVIDENCE_DEV_LOCAL']=2
    if cfg.get('floor'): d['CAL_FLOOR_LSB']=cfg['floor']
    if cfg.get('replay_int'): d['WARMUP_INTERVAL_MS']=f"{cfg['replay_int']}UL"; d['CALIBRATION_INTERVAL_MS']=f"{cfg['replay_int']}UL"
    if cfg.get('pulse'): d['TRANSIENT_EVENT_DURATION_MS']=f"{cfg['pulse']}UL"
    if cfg.get('obs'): d['OBSERVATION_WINDOW_MS']=f"{cfg['obs']}UL"
    return d
def set_model(scen, cfg, trace=None):
    M.WINDOW=cfg.get('W',10); M.POLICY=cfg.get('policy','backoff'); M.PIN=512 if scen in NEWPIN else 0
    M.THR = M.THR_NCT[cfg.get('W',10)] if cfg.get('nct') else M.THR_ORIG
    M.IMP.update(period=cfg.get('imp_p',12), burst=cfg.get('imp_m',1), left=0)
    M.PROBE=cfg.get('probe',0); M.DEV=cfg.get('dev','mean')
    M.SIGMA_FLOOR=cfg.get('floor',0); M.TRACE=trace; M.T_DUR=cfg.get('pulse',1200); M.OBS_MS=cfg.get('obs',60000)
    ri=cfg.get('replay_int'); M.WARM_INT=ri or 100; M.CAL_INT=ri or 200
FWNAME={'stable':'STABLE','gradual':'GRADUAL_CHANGE','sudden':'SUDDEN_DISTURBANCE','mixed':'MIXED_SENSORS','transient':'TRANSIENT_DISTURBANCE',
 'transient_ctrl':'TRANSIENT_CTRL','lnramp':'LOWNOISE_RAMP','osc':'OSCILLATION','varb':'VARIANCE_BURST','lnramp_ctrl':'LOWNOISE_RAMP_CTRL',
 'osc_ctrl':'OSCILLATION_CTRL','varb_ctrl':'VARIANCE_BURST_CTRL','replay':'REPLAY','impulse':'IMPULSE','gradual_ctrl':'GRADUAL_CTRL','sudden_ctrl':'SUDDEN_CTRL'}
def banner_t0(scen, seed, cfg):
    mode = cfg.get('mode','adaptive')
    mn = {'threshold':'THRESHOLD_BASELINE','fixed':'FIXED_RATE'}.get(mode, FWNAME[scen])
    ind = {'var':'VAR','vartrd':'VAR_TRD'}.get(cfg.get('ind'),'VAR_TRD_SFI')
    line = f"RUN_CONFIG,mode={mn},indicator_set={ind},K={cfg.get('K',2)},seed={seed},observation_window_s={cfg.get('obs',60000)//1000}"
    L = 485 + len(line)
    assert L <= 600, L
    return 44 if L <= 568 else (45 if L <= 579 else 46)   # thresholds measured from firmware banners
def model_run(scen, seed, cfg, trace=None):
    set_model(scen, cfg, trace)
    M.T0 = banner_t0(scen, seed, cfg)
    gcfg={k:v for k,v in cfg.items() if k in ('K','K_up','K_dn','integrity','Q')}; gcfg.setdefault('K',2)
    if 'integrity' in gcfg: gcfg.setdefault('Q',2)
    return M.run(scen, seed, gcfg, mode=cfg.get('mode','adaptive'), indicator=cfg.get('ind','full'), mult=cfg.get('mult',1.0), thr_val=cfg.get('thr',0.05))
def fw_samples(path):
    out={0:[],1:[],2:[],3:[]}; data=[]
    for l in open(path,errors='replace'):
        f=l.strip().split(',')
        if l.startswith('WARMUP,'): out[int(f[2])].append((int(f[1]),int(f[3])))
        elif l.startswith('CALIBRATION,'): out[int(f[2])].append((int(f[1]),None))
        elif l.startswith('DATA,') and f[1].isdigit():
            out[int(f[2])].append((int(f[1]),int(f[3]))); data.append((int(f[1]),int(f[2]),int(f[3]),f[10],f[13]))
    return out, sorted(data)
def compare(name, scen, seed, cfg, trace=None):
    fs, fd = fw_samples(os.path.join(os.path.dirname(os.path.abspath(__file__)),'runs',name,'run.log'))
    r = model_run(scen, seed, cfg, trace)
    mt = {s:[t for t,_ in r['sensors'][s]['times']] for s in range(4)}
    ft = {s:[t for t,_ in fs[s]] for s in range(4)}
    md = sorted((rec[0],rec[1],rec[2],"SMVU"[rec[3]],"SMVU"[rec[6]]) for s in range(4) for rec in r['sensors'][s]['log'])
    ok_t = all(mt[s]==ft[s] for s in range(4))
    if cfg.get('mode') in ('threshold','fixed'): ok_d = True; nd=0
    else: ok_d = (md==fd); nd=len(fd)
    return dict(name=name, times_equal=ok_t, data_equal=ok_d, n_samples=sum(len(v) for v in ft.values()), n_data=nd,
                first_mismatch=None if ok_t else next(((s,i,mt[s][i:i+2],ft[s][i:i+2]) for s in range(4) for i in range(min(len(mt[s]),len(ft[s]))) if mt[s][i]!=ft[s][i]), 'len'))
