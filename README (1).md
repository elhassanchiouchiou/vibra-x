# VIBRA-X

**FPGA-based industrial vibration monitoring and real-time web supervision**

Developed by Elhassan ([@elhassanchiouchiou](https://github.com/elhassanchiouchiou)), Master's student in Smart Industry / Industry 4.0.

[Explore the public demo](https://elhassanchiouchiou.github.io/vibra-x/) · [Technical report (French)](Documentation/Rapport_technique.md)

## Overview

VIBRA-X is an experimental condition-monitoring prototype combining embedded sensing, FPGA digital signal processing, serial communication and web visualization. The local dashboard receives hardware measurements; the public GitHub Pages dashboard uses clearly labeled synthetic signals and presents observed experimental results.

## Architecture

```mermaid
flowchart LR
 A[ADXL362] -->|SPI| B[Artix-7 FPGA]
 B --> C[Digital filter]
 C --> D[RMS / Peak]
 D --> E[LEDs / 7-segment]
 C --> F[UART]
 D --> F
 F -->|USB| G[Python]
 G --> H[Local web dashboard]
 G --> I[CSV / Exploratory FFT]
```

## Features

- Three-axis acceleration acquisition using the onboard ADXL362.
- Fixed-point gravity/DC estimation, vector RMS and peak calculation in Verilog.
- Local display and experimental warning thresholds.
- Binary USB-UART streaming with sequence and XOR checks.
- Local web visualization and CSV recording; PRO backend includes exploratory FFT and condition history.
- Public interactive demo hosted independently through GitHub Pages.

## Experimental observations

| Condition | RMS (mg) | Peak (mg) | Displayed received frames |
|---|---:|---:|---:|
| NORMAL | 9 | 36 | 6,099 |
| WARNING | 84 | 197 | 14,754 |

A separate diagnostic screenshot showed zero missing frames and zero invalid checksums. These are dashboard observations, not a calibrated validation dataset. Raw measurements and independently verified sampling timing are not included. Hardware FFT performance remains to be validated.

## Repository layout

```text
vibra-x/
├── FPGA/             # Verilog RTL and XDC constraints
├── Backend/          # Python acquisition and web supervision
├── Documentation/    # Technical report
├── index.html        # Public demo
└── README.md
```

## Getting started

**Hardware:** Digilent Nexys 4 DDR, Artix-7 xc7a100tcsg324-1, onboard ADXL362, USB cable. Use Vivado 2018.1; add the RTL files and XDC, set `vibra_top` as top, generate the bitstream and program the board.

**Local dashboard:** from the Backend directory:

```bash
python -m pip install -r requirements.txt
python -m serial.tools.list_ports -v
```

Set `PORT` in the Python script to your board's serial port (COM8 was used in the original tests). Close other serial readers, then run:

```bash
python vibra_web.py
```

Or launch `python vibra_web_pro.py` for exploratory spectrum analysis. Open http://127.0.0.1:8000. Stop with Ctrl+C. Only run one serial reader at a time.

## Technical specifications

| Parameter | Value |
|---|---|
| FPGA clock | 100 MHz |
| Sensor range | ±2 g |
| Sensor ODR | 400 Hz nominal |
| UART | 115200 bit/s, 8N1 |
| Frame | 15 bytes, little-endian, AA 55 header, XOR |
| RMS window | 256 samples |
| Experimental thresholds | 50 / 150 mg |
| PRO FFT | 1024 samples, Hann window, estimated sample rate |

## Limitations and next steps

This is an educational condition-monitoring prototype, not a certified industrial protection system or a remaining-useful-life predictor. Sampling accuracy, calibration, fault classification, repeatability and hardware FFT validation remain future work. The public demo does not stream live FPGA data.

## References

- [ADXL362 — Analog Devices](https://www.analog.com/en/products/adxl362.html)
- [Nexys 4 DDR constraints — Digilent](https://github.com/Digilent/digilent-xdc/blob/master/Nexys-4-DDR-Master.xdc)

## Author and usage

Hassan — Smart Industry / Industry 4.0. This repository documents a personal engineering portfolio project. No reuse license has been selected at the time of drafting; third-party materials retain their respective rights.
