import json, study, sys
CFG=json.load(open('cfgs.json'))
CFG2=json.load(open('cfgs2.json'))
S=study.SEEDS; S30=S[:30]
which=sys.argv[1]
J=[]
if which=='A':   # main comparison
    for sc in ['stable','gradual','sudden','mixed','transient','transient_ctrl']:
        for nm,c in CFG.items():
            for sd in S: J.append((sc,sd,c,dict(tag=nm)))
        for sd in S: J.append((sc,sd,dict(mode='fixed'),dict(tag='FIXED')))
        for thr in [0.01,0.02,0.03,0.05,0.08,0.12]:
            for sd in S: J.append((sc,sd,dict(mode='threshold',thr=thr),dict(tag=f'THR{thr}')))
if which=='B':   # window x persistence x gate; pulse width
    for sc in ['transient','transient_ctrl','stable','sudden']:
        for W in [5,10,20]:
            for K in [1,2,3,5,8,11,16,21]:
                for g in [None,'noworse']:
                    c=dict(K=K,W=W)
                    if g: c['integrity']=g
                    for sd in S30: J.append((sc,sd,c,dict(tag=f"W{W}K{K}{'ES' if g else ''}",det_until=60000)))
    for dur in [2200,3200,4200]:
        for K in [1,2,3,5,8,11,16,21]:
            for g in [None,'noworse']:
                c=dict(K=K,pulse=dur)
                if g: c['integrity']=g
                for sd in S30: J.append(('transient',sd,c,dict(tag=f"P{dur}K{K}{'ES' if g else ''}")))
if which=='C':   # indicator ablation on diverse signals
    for pol in ['backoff','quiescence']:
        for sc,ev in [('gradual','gradual'),('gradual_ctrl','gradual'),('sudden','sudden'),('sudden_ctrl','sudden'),('lnramp','lnramp'),('lnramp_ctrl','lnramp'),
                      ('osc','osc'),('osc_ctrl','osc'),('varb','varb'),('varb_ctrl','varb')]:
            for ind in ['var','vartrd','full']:
                c=dict(K=2,ind=ind,policy=pol)
                for sd in S: J.append((sc,sd,c,dict(tag=f'{pol}-{ind}',ev_scen=ev)))
if which=='D':   # real-data replay
    base=dict(floor=1,replay_int=1000,obs=1440000)
    cfgs={'FIXED':dict(mode='fixed'),'THR0.01':dict(mode='threshold',thr=0.01),'THR0.02':dict(mode='threshold',thr=0.02),'THR0.05':dict(mode='threshold',thr=0.05)}
    for k in ['BO-K1','BO-K2','BO-K3','BO-ES2','QD-K2','QD-ES2','QD-A']: cfgs[k]=CFG[k]
    for nm,c in cfgs.items():
        for day in range(30):
            cc=dict(c); cc.update(base)
            J.append(('replay',day,cc,dict(tag=nm,trace=f'traces/uwa_30days.csv:{day}')))
if which=='A2':
    for sc in ['stable','gradual','sudden','mixed','transient','transient_ctrl','gradual_ctrl','sudden_ctrl']:
        ev = sc.replace('_ctrl','') if sc in ('gradual_ctrl','sudden_ctrl') else sc
        for nm,c in CFG2.items():
            for sd in S: J.append((sc,sd,c,dict(tag=nm,ev_scen=ev)))
        for sd in S: J.append((sc,sd,dict(mode='fixed'),dict(tag='FIXED',ev_scen=ev)))
        for thr in [0.01,0.02,0.03,0.05,0.08,0.12]:
            for sd in S: J.append((sc,sd,dict(mode='threshold',thr=thr),dict(tag=f'THR{thr}',ev_scen=ev)))
if which=='B2':
    for sc in ['transient','transient_ctrl','stable','sudden']:
        for W in [5,10,20]:
            for K in [1,2,3,5,8,11,16,21]:
                for g in [None,'noworse']:
                    c=dict(K=K,W=W,nct=1,ind='var',policy='quiescence')
                    if g: c['integrity']=g
                    for sd in S30: J.append((sc,sd,c,dict(tag=f"W{W}K{K}{'ES' if g else ''}",det_until=60000)))
    for dur in [2200,3200,4200]:
        for K in [1,2,3,5,8,11,16,21]:
            for g in [None,'noworse']:
                c=dict(K=K,pulse=dur,nct=1,ind='var',policy='quiescence')
                if g: c['integrity']=g
                for sd in S30: J.append(('transient',sd,c,dict(tag=f"P{dur}K{K}{'ES' if g else ''}")))
if which=='D2':
    base=dict(floor=1,replay_int=1000,obs=1440000)
    cfgs={'FIXED':dict(mode='fixed')}
    for thr in [0.005,0.01,0.02,0.03,0.05]: cfgs[f'THR{thr}']=dict(mode='threshold',thr=thr)
    for k,c in CFG2.items(): cfgs[k]=c
    for nm,c in cfgs.items():
        for day in range(30):
            cc=dict(c); cc.update(base)
            J.append(('replay',day,cc,dict(tag=nm,trace=f'traces/uwa_30days.csv:{day}')))
CFG3=json.load(open('cfgs3.json'))
if which=='A3':
    for sc in ['stable','gradual','sudden','mixed','lnramp','osc','varb','gradual_ctrl','sudden_ctrl','lnramp_ctrl','osc_ctrl','varb_ctrl']:
        ev = sc.replace('_ctrl','')
        for nm,c in CFG3.items():
            for sd in S: J.append((sc,sd,c,dict(tag=nm,ev_scen=ev)))
        for sd in S: J.append((sc,sd,dict(mode='fixed'),dict(tag='FIXED',ev_scen=ev)))
        for thr in [0.01,0.02,0.03,0.05,0.08,0.12]:
            for sd in S: J.append((sc,sd,dict(mode='threshold',thr=thr),dict(tag=f'THR{thr}',ev_scen=ev)))
if which=='B3':
    V=dict(nct=1,ind='var',policy='quiescence')
    gates={f'K{K}':dict(K=K) for K in [1,2,3,5,8,11,16,21]}
    gates.update({'ESm':dict(K=1,integrity='noworse'),'ESh':dict(K=1,integrity='noworse',dev='med3'),'PROPOSED':dict(K=3,K_up=1,K_dn=3,integrity='noworse',dev='med3',probe=1)})
    for W in [5,10,20]:
        for gn,g in gates.items():
            c=dict(V,W=W,**g)
            for p in [48,12]:
                for m in [1,2,3]:
                    for sd in S30: J.append(('impulse',sd,dict(c,imp_p=p,imp_m=m,obs=240000),dict(tag=f'W{W}-{gn}-p{p}-m{m}')))
            for sc in ['sudden','gradual','stable','sudden_ctrl','gradual_ctrl']:
                for sd in S30: J.append((sc,sd,c,dict(tag=f'W{W}-{gn}',ev_scen=sc.replace('_ctrl',''),det_until=60000)))
if which=='C3':
    for sc in ['gradual','sudden','lnramp','osc','varb','stable','gradual_ctrl','sudden_ctrl','lnramp_ctrl','osc_ctrl','varb_ctrl']:
        for ind in ['var','vartrd','full']:
            for gn,g in [('K1',dict(K=1)),('PROP',dict(K=3,K_up=1,K_dn=3,integrity='noworse',dev='med3',probe=1))]:
                c=dict(nct=1,policy='quiescence',ind=ind,**g)
                for sd in S: J.append((sc,sd,c,dict(tag=f'{ind}-{gn}',ev_scen=sc.replace('_ctrl',''))))
if which=='D3':
    base=dict(floor=1,replay_int=1000,obs=1440000)
    cfgs={'FIXED':dict(mode='fixed')}
    for thr in [0.001,0.002,0.003,0.005,0.01,0.02,0.03,0.05]: cfgs[f'THR{thr}']=dict(mode='threshold',thr=thr)
    for k,c in CFG3.items(): cfgs[k]=c
    for nm,c in cfgs.items():
        for day in range(30):
            cc=dict(c); cc.update(base)
            J.append(('replay',day,cc,dict(tag=nm,trace=f'traces/uwa_30days.csv:{day}')))
print(which, len(J), flush=True)
study.run(J, f'res_{which}.json')
print('done', which)
