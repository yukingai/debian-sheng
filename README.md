<div align="center">

# debian-sheng

Xiaomi Pad 6S Pro 12.4 (`sheng`) — Debian 13 (Trixie) cloud-build & hands-on archive repo, forked from `ianchb/debian-sheng`.

**English** · [简体中文](README_zh_CN.md)

[![Debian](https://img.shields.io/badge/Debian-13%20Trixie-A81D33?style=flat-square&logo=debian&logoColor=white)](https://www.debian.org/releases/trixie/)
[![Kernel](https://img.shields.io/badge/Kernel-7.3.4--sm8550-4C1D3F?style=flat-square)](#)
[![Upstream](https://img.shields.io/badge/Upstream-ianchb%2Fdebian--sheng-181717?style=flat-square&logo=github)](https://github.com/ianchb/debian-sheng)
[![Companion](https://img.shields.io/badge/Companion%20Repo-HyperOS%20Restore%20%26%20Relock-F97316?style=flat-square)](https://github.com/yukingai/xiaomi-pad-6s-pro-hyperos-restore-relock)

[Hardware Results](#verified-hardware-results) · [Docs & Assets](#docs--archive-navigation) · [Quick Start](#quick-start) · [Known Issues](#known-limitations) · [Acknowledgements](#acknowledgements)

</div>

> [!CAUTION]
> **Read this before you flash anything.**
>
> If you are a tinkerer, an Android low-level enthusiast, or a mobile-flashing hobbyist — go wild. Hardware support for Debian 13 on the Xiaomi Pad 6S Pro is genuinely solid, and there is a lot of fun to be had.
>
> But if you are planning to flash Debian 13 on this tablet and use it as your **daily driver**, please don't. A plain **x86 laptop** will serve you far better.
>
> The reason is rescue-ability. When an x86 Linux/macOS machine bricks, a Live USB fixes it any time; Windows recovers after three failed boots into Windows Recovery. An Android tablet has none of that: **no interactive BIOS, no boot-device menu, no USB rescue**. When things go wrong, the cost is high and your data is on its own.
>
> **The bottom line: flashing Linux on real Android hardware is for learning and fun only — never make it your daily machine.**

## Verified Hardware Results

All numbers below were measured on a real Xiaomi Pad 6S Pro 12.4, 12 GB + 512 GB.

| Item | Test | Result |
| --- | --- | --- |
| GPU acceleration | Adreno 740 (`freedreno / FD740`, OpenGL 4.6) — `glmark2-wayland` | **4479** score (single-scene peak **6555 FPS**) |
| CPU full load (8 cores) | `sysbench cpu --threads=8` | **17,261 events/s** |
| 3-min 8-core thermal stress | `scripts/thermal_stress_monitor.py` | Zero throttling — clocks locked flat at `2016 / 2803 / 2956 MHz`; CPU peak `92.7 °C`, battery only `26.6 °C → 29.1 °C` |
| UFS 4.0 real write | `dd oflag=direct`, 2 GB single-thread | **724 MB/s** |
| 120 W private fast charge | `xiaomi-mipps-auth` handshake | Passed (`authentic_verified=1`, `apdo_max=120`) — read live via `scripts/power_supply_monitor.py` |

## Known Limitations

- Audio DSP (`qcom-apm`) can time out in some scenarios, especially headless RDP sessions.
- 7 PMIC temperature alarm sensors sit in deferred-probe state.
- Camera and auto-rotation are not fully working yet.
- Wi-Fi MAC address changes randomly after reboot (needs a fixed MAC).
- After a bad power-off there is **no BIOS or USB rescue path** — this is exactly the caution above.

## Docs & Archive Navigation

| Asset | What it is |
| --- | --- |
| [`README_upstream.md`](README_upstream.md) | Original upstream `ianchb/debian-sheng` README (preserved verbatim) |
| [`doc/guide_zh_CN.md`](doc/guide_zh_CN.md) / [`doc/guide_en.md`](doc/guide_en.md) | Full hands-on manual (UniXNU style): working methods, usable-software matrix, and honest post-mortems of dead ends |
| [`doc/debian-sheng-single-boot-guide.md`](doc/debian-sheng-single-boot-guide.md) | Historical note: single-boot setup |
| [`doc/debian-sheng-install-guide.md`](doc/debian-sheng-install-guide.md) | Historical note: installation |
| [`doc/debian-sheng-ssh-setup.md`](doc/debian-sheng-ssh-setup.md) | Historical note: SSH setup |
| [`doc/rime-ice-and-vlc-setup.md`](doc/rime-ice-and-vlc-setup.md) | Historical note: Rime Ice input + VLC |
| [`scripts/raw2simg.py`](scripts/raw2simg.py) | Fixes Windows `fastboot.exe` crashing with `std::bad_alloc` when flashing the 10.7 GB raw image |
| [`scripts/thermal_stress_monitor.py`](scripts/thermal_stress_monitor.py) | 3-minute 8-core thermal & frequency monitor |
| [`scripts/power_supply_monitor.py`](scripts/power_supply_monitor.py) | Live 120 W fast-charge voltage / current / wattage reader |
| [`configs/rime/default.custom.yaml`](configs/rime/default.custom.yaml) | Rime Ice (雾凇拼音) patch |
| [`configs/wireplumber/50-disable-alsa.conf`](configs/wireplumber/50-disable-alsa.conf) | Disable only the ALSA sound cards while keeping PipeWire RDP display streaming |

## Quick Start

This repo inherits the upstream `ianchb/debian-sheng` GitHub Actions cloud build — no local Linux host needed.

1. Fork or use this repo, then trigger the **GitHub Actions** build workflow; artifacts are produced in the cloud.
2. Download the image artifacts from the finished run.
3. Boot the tablet into Fastboot mode and flash:

```bash
fastboot flash boot boot.img
fastboot flash superuser superuser.img   # if provided by the build
# If flashing the 10.7 GB raw image on Windows crashes with std::bad_alloc,
# convert it first:  python scripts/raw2simg.py raw.img
fastboot flash userdata <image>.img
```

See [`doc/guide_en.md`](doc/guide_en.md) for the full walkthrough, and the upstream [ianchb/debian-sheng](https://github.com/ianchb/debian-sheng) for build details.

## Acknowledgements

Huge thanks to [@ianchb](https://github.com/ianchb), [@map220v](https://github.com/map220v), [@alghiffaryfa19](https://github.com/alghiffaryfa19), and [@code002-2](https://github.com/code002-2) — this repo stands on their work.

Want to go back to stock HyperOS and re-lock the bootloader? See the companion repo: [yukingai/xiaomi-pad-6s-pro-hyperos-restore-relock](https://github.com/yukingai/xiaomi-pad-6s-pro-hyperos-restore-relock).
