#!/bin/sh
# Builds the Arduino AVR core (1.8.6, Debian/Ubuntu package arduino-core-avr) into core/core.a
set -e
A=/usr/share/arduino/hardware/arduino/avr
mkdir -p core && cd core
CF="-mmcu=atmega328p -DF_CPU=16000000L -DARDUINO=10819 -DARDUINO_AVR_UNO -DARDUINO_ARCH_AVR -Os -w -ffunction-sections -fdata-sections -flto"
for f in $A/cores/arduino/*.c; do avr-gcc $CF -I$A/cores/arduino -I$A/variants/standard -c $f -o $(basename $f).o; done
for f in $A/cores/arduino/*.cpp; do avr-g++ $CF -std=gnu++11 -fno-exceptions -fno-threadsafe-statics -I$A/cores/arduino -I$A/variants/standard -c $f -o $(basename $f).o; done
for f in $A/cores/arduino/*.S; do avr-gcc $CF -x assembler-with-cpp -I$A/cores/arduino -I$A/variants/standard -c $f -o $(basename $f).o; done
avr-gcc-ar rcs core.a *.o
