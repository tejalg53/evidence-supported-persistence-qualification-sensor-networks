# Persistence-aware adaptive sampling — revised study (IEEE Access resubmission)

Code and data for "Persistence-Aware Adaptive Sampling for Resource-Constrained IoT Sensing:
Null-Calibrated States and Evidence-Supported Confirmation" (T. Gupta, A. Bramhe, S. Veeragandham, E. Gayatri).

## Contents
| Path | What it is |
|---|---|
| `sketch.ino`, `*.h` | ATmega328P firmware. Every variant in the paper is a compile-time option (see `config.h`, `classifier.h`, `persistence.h`, `sketch.ino`). |
| `run.js` | Runs a compiled `.hex` in the avr8js cycle-accurate emulator and writes the serial log. |
| `build.py`, `build_core.sh` | Compile the firmware with `-D` overrides and run it in the emulator (`runs/<name>/run.log`). |
| `model2.py` | Python model of the firmware, bit-exact with the emulated firmware (incl. single-precision arithmetic, `millis()` skips, start offset). |
| `validate.py`, `run_validation*.py`, `fw_replay.py` | Firmware-vs-model cross-checks (47 runs, incl. two 24-h real-data days). |
| `metrics.py` | Detection, reconstruction fidelity (ZOH RMSE) and the datasheet energy model. |
| `study.py`, `run_studies.py` | Experiment sweeps: `A3` main comparison, `B3` window × persistence × gate, `C3` indicator ablation, `D3` real-data replay. |
| `final_results.py` | Computes every number quoted in the paper into `results_final.json`. |
| `make_figs.py` | Paper figures. |
| `traces/` | `uwa_30days.csv`: 30 days of 1-minute UW Atmospheric Sciences rooftop-station data (air temperature, RH, solar irradiance, wind speed) scaled to 10-bit ADC counts (columns day, minute, Tair, RelH, Radn, Spd); `meta.json` lists dates and scale factors. Source: https://github.com/ubco-db/sampledata (station `uwa`, year 2000). |

## Reproduce
```sh
sudo apt-get install gcc-avr avr-libc binutils-avr arduino-core-avr nodejs npm
npm install avr8js@0.20
pip install numpy matplotlib
./build_core.sh
python3 run_validation.py          # firmware vs model checks (needs the emulator)
for s in A3 B3 C3 D3; do python3 run_studies.py $s; done
python3 final_results.py
python3 make_figs.py
```
Toolchain used for the paper: avr-gcc 7.3.0, Arduino AVR core 1.8.6, avr8js 0.20.
