"""Metrics for the revised study (all computed from model runs that are bit-exact with the firmware)."""
import numpy as np
import model2 as M

# ---------------- energy model (datasheet typicals; CPU time measured in the emulator) ------------
VCC = 5.0; I_ACT = 9.2e-3          # ATmega328P active 16 MHz, 5 V (typ.)
T_ADC = 112e-6                     # analogRead() incl. 13-cycle conversion at 125 kHz ADC clock (~104 us) + overhead
SENSOR = dict(V=3.3, I=0.8e-3, t=12.5e-3)   # SHT3x single shot, high repeatability (typ.)
RADIOS = {
  'none':  0.0,
  'nrf24': 3.0 * (11.3e-3 * 329e-6 + 8.0e-3 * 130e-6),          # 0 dBm, 1 Mbps, 32-B payload + 130 us TX settling
  'lora':  3.3 * 120e-3 * None if False else None,               # filled below
}
def lora_toa(pl=8, sf=7, bw=125e3, cr=1, npre=8, crc=1, ih=0, de=0):
    ts = (2 ** sf) / bw
    n = 8 + max(int(np.ceil((8 * pl - 4 * sf + 28 + 16 * crc - 20 * ih) / (4 * (sf - 2 * de)))) * (cr + 4), 0)
    return (npre + 4.25) * ts + n * ts
RADIOS['lora'] = 3.3 * 120e-3 * lora_toa()                      # +20 dBm on PA_BOOST, SF7/125 kHz, 8-B payload
P_SLEEP = 3.0 * 4e-6               # power-down with WDT (typ., 3 V)

def energy(acq, ncls, t_cls_us, duration_s, radio):
    """acq: acquisitions; ncls: classification cycles; t_cls_us: mean measured classification time"""
    e_acq = acq * (VCC * I_ACT * T_ADC + SENSOR['V'] * SENSOR['I'] * SENSOR['t'])
    e_cls = ncls * VCC * I_ACT * t_cls_us * 1e-6
    e_tx = acq * RADIOS[radio]
    e_sleep = P_SLEEP * duration_s
    return dict(acq=e_acq, cls=e_cls, tx=e_tx, sleep=e_sleep, total=e_acq + e_cls + e_tx + e_sleep)

# ---------------- reconstruction fidelity ----------------------------------------------------
def clean_signal(s, t, scen):
    """noise-free component of channel s at time t (ADC counts): pin baseline + scripted drift (clamped)"""
    if scen == 'replay':
        return M.read_adc(s, t, 0, scen)
    v = M.PIN + int(M.sg_drift(s, t, scen))
    return max(0, min(1023, v))

def zoh_rmse(times, values, ref_fn, t0, t1, step=50):
    """RMSE of the zero-order-hold reconstruction from (times, values) vs ref_fn(t) on [t0, t1)"""
    ts = np.arange(t0, t1, step)
    idx = np.searchsorted(np.asarray(times), ts, side='right') - 1
    ok = idx >= 0
    rec = np.asarray(values, float)[idx[ok]]
    ref = np.array([ref_fn(t) for t in ts[ok]], float)
    return float(np.sqrt(np.mean((rec - ref) ** 2))), float(np.max(np.abs(rec - ref)))

# ---------------- state helpers ------------------------------------------------------------
def conf_state_at(r, s, t):
    cur = None
    for rec in r['sensors'][s]['log']:
        if rec[0] >= t: break
        cur = rec[6]
    return 0 if cur is None else cur

def detect(r, s, onset, until):
    """paper definition: confirmed state rises above the state held at onset, inside [onset, until)"""
    base = conf_state_at(r, s, onset)
    for rec in r['sensors'][s]['log']:
        if onset <= rec[0] < until and rec[6] > base: return rec[0] - onset
    return None

def switches(r, s):
    """changes in the commanded sampling interval (logged per classification)"""
    log = r['sensors'][s]['log']
    pol = M.POLICY_IV[M.POLICY]
    iv = [pol[rec[6]] for rec in log]
    return sum(1 for a, b in zip(iv, iv[1:]) if a != b)

def noise_only_suppression(r, windows):
    """share of raw transitions outside every event window that did not become confirmed transitions"""
    raw = conf = 0
    for s in range(4):
        prev_raw = prev_conf = None
        for rec in r['sensors'][s]['log']:
            t = rec[0]
            inwin = any(a <= t < b for (ch, a, b) in windows if ch == s)
            if prev_raw is not None and not inwin:
                raw += rec[3] != prev_raw
                conf += rec[6] != prev_conf
            prev_raw, prev_conf = rec[3], rec[6]
    return raw, conf
