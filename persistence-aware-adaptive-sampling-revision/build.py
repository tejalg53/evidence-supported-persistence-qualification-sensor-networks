#!/usr/bin/env python3
"""Compile the firmware with -D overrides and run it in avr8js. Logs -> runs/<name>/run.log"""
import os, subprocess, shutil, sys
HERE=os.path.dirname(os.path.abspath(__file__)); A='/usr/share/arduino/hardware/arduino/avr'
def build(name, defs, seconds=61, trace=None, src=HERE, adc=0):
    """trace: optional 2-D int array (N x 4) compiled into flash for MODE_REPLAY"""
    d=f'{HERE}/runs/{name}'
    log=f'{d}/run.log'
    if os.path.exists(log) and 'EXPERIMENT_SUMMARY' in open(log,errors='replace').read(): return name,'cached'
    os.makedirs(d,exist_ok=True)
    if trace is not None:
        with open(f'{d}/replay_trace.h','w') as fh:
            fh.write(f'#define REPLAY_LEN {len(trace)}\nconst uint16_t REPLAY_TRACE[{len(trace)}][4] PROGMEM = {{\n')
            fh.write(',\n'.join('{'+','.join(str(int(v)) for v in row)+'}' for row in trace)+'};\n')
    D=[f'-D{k}={v}' for k,v in defs.items()]
    cf=['-mmcu=atmega328p','-DF_CPU=16000000L','-DARDUINO=10819','-DARDUINO_AVR_UNO','-DARDUINO_ARCH_AVR','-Os','-w','-ffunction-sections','-fdata-sections']
    inc=[f'-I{d}',f'-I{src}',f'-I{A}/cores/arduino',f'-I{A}/variants/standard']
    subprocess.check_call(['avr-g++']+cf+D+['-std=gnu++11','-fno-exceptions','-fno-threadsafe-statics','-flto','-x','c++']+inc+['-c',f'{src}/sketch.ino','-o',f'{d}/sketch.o'])
    subprocess.check_call(['avr-gcc','-mmcu=atmega328p','-Os','-flto','-fuse-linker-plugin','-Wl,--gc-sections',f'{d}/sketch.o',f'{HERE}/core/core.a','-lm','-o',f'{d}/fw.elf'])
    subprocess.check_call(['avr-objcopy','-O','ihex','-R','.eeprom',f'{d}/fw.elf',f'{d}/fw.hex'])
    cmd=['node',f'{HERE}/run.js',f'{d}/fw.hex',log+'.tmp',str(seconds),str((adc+0.5)*5/1024) if adc else '0']
    subprocess.check_call(cmd,stderr=subprocess.DEVNULL)
    os.replace(log+'.tmp',log)
    os.remove(f'{d}/sketch.o')
    return name,'ok'
if __name__=='__main__':
    import json; print(build(sys.argv[1], json.loads(sys.argv[2]), float(sys.argv[3]) if len(sys.argv)>3 else 61))
