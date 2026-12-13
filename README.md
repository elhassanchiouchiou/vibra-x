# VIBRA-X

FPGA-based industrial vibration monitoring and web supervision prototype by Elhassan (@elhassanchiouchiou), Master's student in Smart Industry / Industry 4.0.

## Public demonstration
https://elhassanchiouchiou.github.io/vibra-x/

The public dashboard uses synthetic signals, not a live hardware connection. The experimental-results section reports observed hardware dashboard snapshots.

## Hardware architecture
ADXL362 → SPI → Artix-7 FPGA (Nexys 4 DDR) → digital filter, RMS/peak and local display → USB UART → Python → local web dashboard.

## Experimental observations
| State | RMS (mg) | Peak (mg) | Frames received |
|---|---:|---:|---:|
| NORMAL | 9 | 36 | 6099 |
| WARNING | 84 | 197 | 14754 |

A displayed diagnostic snapshot showed zero missing frames and zero invalid checksums. These are observations, not a calibrated validation dataset. Thresholds are experimental. Sensor timing and frequency accuracy need independent validation.

## Hosting
Upload index.html and README.md to the repository root. Enable GitHub Pages from Settings → Pages → Deploy from a branch → main → /(root).

## Scope
Educational condition monitoring prototype, not certified industrial protection or remaining useful life prediction. Hardware RTL and local Python backend are not included in this initial public website package.
