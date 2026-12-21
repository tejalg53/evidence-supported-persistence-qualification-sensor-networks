import json, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import model2 as M
from validate import model_run
P=['#257de0','#f47230','#00b894','#f2a600','#ee7fac','#008a17']; GRAY='#7a7a7a'; INK='#222222'
plt.rcParams.update({'font.family':'serif','font.size':8,'axes.edgecolor':'#9a9a9a','axes.linewidth':0.6,'xtick.color':INK,'ytick.color':INK,
 'axes.labelcolor':INK,'axes.grid':True,'grid.color':'#e6e6e6','grid.linewidth':0.5,'legend.frameon':False,'lines.linewidth':1.6,'savefig.bbox':'tight','savefig.pad_inches':0.02})
O=json.load(open('results_final.json'))
W1=3.45
# ---------- Fig 2: null distributions vs thresholds ----------
F=np.float32; rng=np.random.default_rng(7)
nv=[];nt=[];sf=[]
for _ in range(2000):
    cal=[F(x) for x in rng.normal(0,1,20)]; varB=M.variance(cal); sigB=F(np.sqrt(varB))
    for _ in range(20):
        w=[F(x) for x in rng.normal(0,1,10)]
        nv.append(float(M.variance(w)/(varB+F(1e-9)))); nt.append(float(abs(M.trend(w))/(sigB+F(1e-9)))); sf.append(M.reversals(w,sigB))
nv,nt,sf=map(np.array,(nv,nt,sf))
fig,ax=plt.subplots(1,3,figsize=(7.1,1.9))
for a,x,orig,nct,lab,disc in [(ax[0],nv,1.5,2.28,'NVI',False),(ax[1],nt,1.0,1.35,'NTD',False),(ax[2],sf,2,5,'SFI (reversals)',True)]:
    if disc:
        k=np.arange(0,9); p=[(x==i).mean() for i in k]; a.bar(k,p,width=0.8,color=P[0],edgecolor='white',linewidth=1)
    else:
        a.hist(np.clip(x,0,5),bins=50,density=True,color=P[0],edgecolor='white',linewidth=0.4)
    a.axvline(orig,color=P[1],lw=1.6); a.axvline(nct,color=P[5],lw=1.6,ls='--')
    a.set_xlabel(lab); a.set_yticks([]); a.grid(False)
    ex_o=(x>orig).mean() if not disc else (x>orig).mean(); ex_n=(x>nct).mean()
    a.text(0.98,0.95,f'exceed orig.: {100*ex_o:.0f}%\nexceed NCT: {100*ex_n:.0f}%',transform=a.transAxes,ha='right',va='top',fontsize=7,color=INK)
ax[0].plot([],[],color=P[1],label='original S threshold'); ax[0].plot([],[],color=P[5],ls='--',label='null-calibrated (95th pct.)')
fig.legend(loc='upper center',ncol=2,bbox_to_anchor=(0.5,1.08))
fig.savefig('figs/fig_null.pdf'); plt.close(fig)
NULL=dict(nvi_orig=float((nv>1.5).mean()),ntd_orig=float((nt>1.0).mean()),sfi_orig=float((sf>2).mean()),
          joint_orig=float(1-((nv<1.5)&(nt<1.0)&(sf<=2)).mean()),nvi_nct=float((nv>2.28).mean()),ntd_nct=float((nt>1.35).mean()),sfi_nct=float((sf>5).mean()),
          joint_nct=float(1-((nv<2.28)&(nt<1.35)&(sf<=5)).mean()))
json.dump(NULL,open('null_stats.json','w'),indent=1); print(NULL)
# ---------- Fig 3: window x K ----------
Ks=[1,2,3,5,8,11,16,21]
fig,ax=plt.subplots(1,2,figsize=(7.1,2.1))
for i,W in enumerate([5,10,20]):
    e=[O['B'][f'W{W}|K{K}']['esc_p48_m1'] for K in Ks]; d=[O['B'][f'W{W}|K{K}']['det_sudden']['rate'] for K in Ks]
    ax[0].plot(Ks,e,marker='o',ms=4,color=P[i],label=f'K gate, W={W}')
    ax[1].plot(Ks,d,marker='o',ms=4,color=P[i],label=f'W={W}')
    es=O['B'][f'W{W}|PROPOSED']['esc_p48_m1']
    ax[0].axhline(es,color=P[i],lw=1.0,ls=(0,(3,2)))
ax[0].plot([],[],color=GRAY,lw=1.0,ls=(0,(3,2)),label='evidence gate (proposed), same W')
ax[0].set_xscale('log'); ax[1].set_xscale('log')
for a in ax: a.set_xticks(Ks); a.set_xticklabels(Ks); a.set_xlabel('persistence K (consecutive windows)')
ax[0].set_ylabel('false escalations / run\n(isolated spikes)'); ax[1].set_ylabel('step detected (fraction)')
ax[0].legend(fontsize=6,loc='upper right'); ax[1].legend(fontsize=6.5,loc='lower left')
fig.tight_layout(); fig.savefig('figs/fig_wk.pdf'); plt.close(fig)
# ---------- Fig 4: replay fidelity vs reduction ----------
D=O['D']; thr=['THR0.001','THR0.002','THR0.003','THR0.005','THR0.01','THR0.02','THR0.05']
fig,ax=plt.subplots(1,3,figsize=(7.1,2.0))
for a,ch,u in [(ax[0],'Radn','W/m$^2$'),(ax[1],'Tair','°F'),(ax[2],'Spd','kn')]:
    a.plot([D[t]['red'] for t in thr],[D[t]['rmse_'+ch] for t in thr],marker='o',ms=3.5,color=GRAY,label='threshold baseline (sweep)')
    for c,t,lab in [(P[1],'ORIG','original design'),(P[0],'PROPOSED','proposed'),(P[2],'V-QD-K1','null-cal. + quiescence, K=1')]:
        a.scatter([D[t]['red']],[D[t]['rmse_'+ch]],s=34,color=c,edgecolor='white',linewidth=1.2,zorder=5,label=lab)
    a.set_xlabel('acquisition reduction (%)'); a.set_ylabel(f'RMSE, {ch} ({u})')
ax[0].set_yscale('log')
h,l=ax[0].get_legend_handles_labels(); fig.legend(h,l,loc='upper center',ncol=4,bbox_to_anchor=(0.5,1.09),fontsize=7)
fig.tight_layout(); fig.savefig('figs/fig_replay.pdf'); plt.close(fig)
# ---------- Fig 5: example day (irradiance) ----------
CF=json.load(open('cfgs3.json')); base=dict(floor=1,replay_int=1000,obs=1440000)
day=4; from study import load_trace; tr=load_trace(f'traces/uwa_30days.csv:{day}'); sc=json.load(open('traces/meta.json'))['scale']['Radn']
fig,ax=plt.subplots(3,1,figsize=(7.1,3.4),sharex=True)
hrs=np.arange(tr.shape[0])/60
for a,(t,cfg,c,lab) in zip(ax,[('PROPOSED',dict(CF['PROPOSED'],**base),P[0],'proposed'),('ORIG',dict(CF['ORIG'],**base),P[1],'original design'),
                                ('THR0.003',dict(mode='threshold',thr=0.003,**base),GRAY,'threshold 0.003')]):
    r=model_run('replay',day,cfg,tr.T.tolist())
    ts=np.array([x for x,v in r['sensors'][2]['times'] if v is not None]); vs=np.array([v for x,v in r['sensors'][2]['times'] if v is not None])
    a.plot(hrs,tr[:,2]*sc,color='#c8c8c8',lw=1.0,label='1-min record')
    a.step(ts/1000/60,vs*sc,where='post',color=c,lw=1.2,label=f'{lab} (ZOH)')
    a.set_ylabel('W/m$^2$'); a.legend(loc='upper left',fontsize=6.5,ncol=2)
    n=((ts>=30000)).sum(); a.text(0.99,0.92,f'{n} samples',transform=a.transAxes,ha='right',va='top',fontsize=7)
ax[-1].set_xlabel('local time (h)'); ax[-1].set_xticks(range(0,25,3))
fig.tight_layout(); fig.savefig('figs/fig_day.pdf'); plt.close(fig)
# ---------- Fig 6: energy per day by radio ----------
cfgs=[('FIXED','fixed rate',GRAY),('THR0.003','threshold 0.003',P[3]),('ORIG','original design',P[1]),('PROPOSED','proposed',P[0])]
fig,ax=plt.subplots(1,3,figsize=(7.1,1.9))
for a,(radio,title) in zip(ax,[('none','no radio (local logging)'),('nrf24','nRF24L01+ (0 dBm)'),('lora','SX1276 LoRa (+20 dBm, SF7)')]):
    vals=[D[t]['E_'+radio] for t,_,_ in cfgs]; unit='mJ' if radio!='lora' else 'J'
    vals=[v*1e3 for v in vals] if radio!='lora' else vals
    a.bar(range(4),vals,color=[c for *_,c in cfgs],width=0.72,edgecolor='white',linewidth=2)
    cls=[D[t]['Ecls_'+radio]*(1e3 if radio!='lora' else 1) for t,_,_ in cfgs]
    a.bar(range(4),cls,color='none',edgecolor=INK,hatch='////',linewidth=0,width=0.72)
    a.set_xticks(range(4)); a.set_xticklabels([l for _,l,_ in cfgs],rotation=30,ha='right',fontsize=6.5); a.set_title(title,fontsize=7.5); a.set_ylim(0,max(vals)*1.18)
    a.set_ylabel(f'energy per day ({unit})'); a.grid(axis='x',visible=False)
    for i,v in enumerate(vals): a.text(i,v,f'{v:.0f}' if radio!='lora' else f'{v:.1f}',ha='center',va='bottom',fontsize=6.5)
from matplotlib.patches import Patch
fig.legend(handles=[Patch(facecolor='white',edgecolor=INK,hatch='////',label='hatched part: classification energy')],loc='upper center',bbox_to_anchor=(0.5,1.08),fontsize=7)
fig.tight_layout(); fig.savefig('figs/fig_energy.pdf'); plt.close(fig)
print('figs ok')
