#ifndef CONFIG_H
#define CONFIG_H

// =============================================================================
//  config.h -- Persistence-Aware Adaptive Sampling -- Experiment Configuration
//  Implements the locked v4 design (see the design .md for the full spec).
//
//  HOW TO RUN AN EXPERIMENT
//  One (MODE, INDICATOR_SET, PERSISTENCE_K, SEED) combination runs per Wokwi
//  simulation. To run the full study: set the four values below, run the
//  simulation for OBSERVATION_WINDOW_MS, copy the Serial Monitor output to a
//  .log file, then repeat for every row of the run matrix in README.md.
// =============================================================================

// ---- 1. Experiment mode ----------------------------------------------------
#define MODE_FIXED_RATE            0   // constant interval, all channels
#define MODE_THRESHOLD_BASELINE    1   // |delta| > THRESHOLD_VALUE -> short/long interval
#define MODE_STABLE                2   // no injected event
#define MODE_GRADUAL_CHANGE        3   // slow drift on the gradual-event sensor
#define MODE_SUDDEN_DISTURBANCE    4   // step change on the sudden-event sensor
#define MODE_MIXED_SENSORS         5   // gradual + sudden together, independent channels
#define MODE_TRANSIENT_DISTURBANCE 6   // short pulse, sized in classification
                                        // opportunities -- v4 design S13
// ---- revision: indicator-discrimination scenarios and real-data replay ------
#define MODE_LOWNOISE_RAMP         7   // slow ramp (+40 counts / 20 s) on a low-noise channel
#define MODE_OSCILLATION           8   // triangle oscillation (12 counts, 3 s period), no mean shift
#define MODE_VARIANCE_BURST        9   // noise amplitude x3 for 20 s, no mean shift
#define MODE_REPLAY               10   // real trace replayed on the ADC pins by the emulator
#define MODE_LOWNOISE_RAMP_CTRL   11   // no-event controls of 7..9 (same noise, no event)
#define MODE_OSCILLATION_CTRL     12
#define MODE_VARIANCE_BURST_CTRL  13
#define MODE_TRANSIENT_CTRL       14   // transient scenario without the pulse
#define MODE_IMPULSE              15   // impulsive outliers on S3: bursts of IMPULSE_BURST acquisitions
#ifndef IMPULSE_PERIOD
#define IMPULSE_PERIOD  12             // a burst starts on ~1 in IMPULSE_PERIOD acquisitions (hash-selected)
#endif
#ifndef IMPULSE_BURST
#define IMPULSE_BURST   1
#endif
#define IMPULSE_MAG     200
#define IMPULSE_SENSOR  2
#define IMPULSE_START_MS 10000UL

#ifndef EXPERIMENT_MODE
#define EXPERIMENT_MODE  MODE_TRANSIENT_DISTURBANCE
#endif

// ---- revision: interval policy, gate, calibration floor -----------------------
#define POLICY_BACKOFF     0   // S 1 s, M 2 s, V 4 s, U 8 s  (original study)
#define POLICY_QUIESCENCE  1   // S 4 s, M 2 s, V 1 s, U 1 s  (slow only when confirmed stable)
#ifndef INTERVAL_POLICY
#define INTERVAL_POLICY  POLICY_BACKOFF
#endif
#define GATE_CONSECUTIVE   0   // K consecutive raw classifications
#define GATE_EVIDENCE      1   // K consecutive *evidence-supported* classifications
#ifndef GATE_TYPE
#define GATE_TYPE  GATE_CONSECUTIVE
#endif
#ifndef PERSISTENCE_K_UP       // K for a change to a more severe state
#define PERSISTENCE_K_UP  PERSISTENCE_K
#endif
#ifndef PERSISTENCE_K_DN       // K for a change to a less severe state
#define PERSISTENCE_K_DN  PERSISTENCE_K
#endif
#ifndef THRESHOLD_MULT
#define THRESHOLD_MULT  1.0f
#endif
#ifndef CAL_FLOOR_LSB          // lower bound on sigma_base in ADC counts (0 = off)
#define CAL_FLOOR_LSB  0
#endif
#ifndef PIN_BASELINE_NOTE
#define PIN_BASELINE_NOTE 0    // informational only: emulator sets the pin voltage
#endif

// ---- 2. Indicator set (RQ3 ablation) ---------------------------------------
#define INDICATOR_VAR_ONLY   0   // VAR only
#define INDICATOR_VAR_TRD    1   // VAR + TRD
#define INDICATOR_FULL       2   // VAR + TRD + SFI  (main model)

#ifndef INDICATOR_SET
#define INDICATOR_SET  INDICATOR_FULL
#endif

// ---- 3. Persistence requirement, in CLASSIFICATION CYCLES (RQ1 / RQ2) -----
//         K is a cycle count, NOT a time duration -- see README "K vs latency".
//         K=1 = no-persistence ablation (confirmed state tracks raw state).
#ifndef PERSISTENCE_K
#define PERSISTENCE_K  1
#endif

// ---- 4. Paired random seed --------------------------------------------------
//         Use the SAME seed across every method/mode being compared in one trial.
#ifndef RANDOM_SEED
#define RANDOM_SEED  12345UL
#endif

// ---- 5. Fixed experiment constants (do not change between paired runs) -----
#define NUM_SENSORS          4
#define ANALOG_PINS          {A0, A1, A2, A3}

#ifndef WINDOW_SIZE
#define WINDOW_SIZE            10   // feature-extraction sliding window
#endif
#define WARMUP_SAMPLES          6   // samples needed before classification starts
#define CALIBRATION_SAMPLES    20   // samples used to compute VAR_base / sigma_base

// Bootstrap cadence (warm-up + calibration) is intentionally FAST for the
// scenario modes, so both phases finish well before the earliest scripted
// event (20 s) -- otherwise the calibration baseline could be computed partly
// from an already-disturbed signal. This does not affect FIXED_RATE (always
// samples at FIXED_RATE_INTERVAL_MS from cycle 1) or THRESHOLD_BASELINE
// (driven by its own delta rule from cycle 1); see README "Bootstrap timing".
#ifndef WARMUP_INTERVAL_MS
#define WARMUP_INTERVAL_MS       100UL
#endif
#ifndef CALIBRATION_INTERVAL_MS
#define CALIBRATION_INTERVAL_MS  200UL
#endif

#ifndef OBSERVATION_WINDOW_MS
#define OBSERVATION_WINDOW_MS   60000UL   // 60 s run
#endif
#define FIXED_RATE_INTERVAL_MS   1000UL   // reference baseline interval

#ifndef THRESHOLD_VALUE
#define THRESHOLD_VALUE   0.05f           // Baseline 2: |x_t - x_t-1| > THRESHOLD_VALUE
#endif

#define EPSILON  1e-9f                     // avoid div-by-zero in normalization

// When EXPERIMENT_MODE is a baseline (FIXED_RATE / THRESHOLD_BASELINE), the
// underlying synthetic signal is taken from this scenario, so both baselines
// are compared against the same "headline" signal as the adaptive method.
#ifndef BASELINE_SIGNAL_SOURCE
#define BASELINE_SIGNAL_SOURCE  MODE_MIXED_SENSORS
#endif

// ---- 6. Deterministic ground-truth event windows (seconds) -----------------
//         Sensor indices are 0-based: S1=0, S2=1, S3=2, S4=3.
#define GRADUAL_EVENT_SENSOR      1   // S2
#define GRADUAL_EVENT_START_S    20
#define GRADUAL_EVENT_END_S      40

#define SUDDEN_EVENT_SENSOR       2   // S3
#define SUDDEN_EVENT_START_S     30
#define SUDDEN_EVENT_END_S       40

// Transient disturbance: sized in classification opportunities, not seconds
// (v4 design S13, mandatory correction #3). At S3's pre-disturbance interval
// (1000 ms, state S), a 1200 ms pulse yields ~1 classification opportunity --
// i.e. fewer than K for any K>1. ALWAYS VERIFY from the printed
// "transient_window_classifications" summary line, per run, before treating
// the result as a valid RQ1 test -- do not assume the nominal duration held.
#define TRANSIENT_EVENT_SENSOR         2   // S3
#define TRANSIENT_EVENT_START_S       30
#ifndef TRANSIENT_EVENT_DURATION_MS
#define TRANSIENT_EVENT_DURATION_MS   1200UL
#endif

// New-scenario event span (ms) and target channel (S2)
#define NEW_EVENT_START_MS  20000UL
#define NEW_EVENT_END_MS    40000UL
#define NEW_EVENT_SENSOR    1

// ---- 7. Per-sensor default noise amplitudes (ADC counts, 0-1023) -----------
static const int NOISE_AMPLITUDE[NUM_SENSORS] = {2, 18, 55, 130};
static const float STABLE_NOISE_AMPLITUDE = 2.0f;  // used for non-target
                                                     // channels in single-event scenarios

#endif // CONFIG_H
