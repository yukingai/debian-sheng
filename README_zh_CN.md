<div align="center">

# debian-sheng

Xiaomi Pad 6S Pro 12.4 (`sheng`) — Debian 13 (Trixie) 云端构建与实战避坑归档仓库（Fork 自 `ianchb/debian-sheng`）。

[English](README.md) · **简体中文**

[![Debian](https://img.shields.io/badge/Debian-13%20Trixie-A81D33?style=flat-square&logo=debian&logoColor=white)](https://www.debian.org/releases/trixie/)
[![Kernel](https://img.shields.io/badge/Kernel-7.3.4--sm8550-4C1D3F?style=flat-square)](#)
[![Upstream](https://img.shields.io/badge/Upstream-ianchb%2Fdebian--sheng-181717?style=flat-square&logo=github)](https://github.com/ianchb/debian-sheng)
[![Companion](https://img.shields.io/badge/Companion%20Repo-HyperOS%20Restore%20%26%20Relock-F97316?style=flat-square)](https://github.com/yukingai/xiaomi-pad-6s-pro-hyperos-restore-relock)

[实测硬件成绩](#实测硬件适配与性能成绩单) · [已知局限](#已知硬伤与局限) · [文档与归档导航](#文档与归档资产导航) · [快速开始](#快速开始) · [致谢](#致谢)

</div>

> [!CAUTION]
> **动手刷机之前，请先读完这段话。**
>
> 如果你是极客、Android 底层原理学习者，或者纯粹的移动设备刷机爱好者——放开手脚尽情折腾吧。小米平板 6S Pro 在 Debian 13 上的硬件适配已经相当完善，值得你玩个痛快。
>
> 但如果你打算在这台平板上刷入 Debian 13 并把它当作**日常主力机**，我强烈劝你另寻出路——一台普通的 **x86 笔记本**会比它合适得多，而且不是一个量级的合适。
>
> 原因只有四个字：**救援困难**。x86 的 Linux / macOS 机器坏了，一枚 Live USB 安装盘随时救回来；Windows 连续重启三次还能进 Windows Recovery 自愈。而 Android 平板非常脆弱：**没有可交互的 BIOS、没有引导切换菜单、无法 U 盘急救**。一旦折腾翻车，代价高昂，数据毫无保障。
>
> 一句话总结这条红线：**Android 移动设备物理机刷 Linux，仅供学习与折腾娱乐，切勿作为主力机使用。**

## 实测硬件适配与性能成绩单

以下数据全部基于小米平板 6S Pro 12.4（12+512GB）实机验证。

| 项目 | 测试 | 结果 |
| --- | --- | --- |
| GPU 硬件加速 | Adreno 740（`freedreno / FD740`，OpenGL 4.6）— `glmark2-wayland` | 得分 **4479**（单场景最高 **6555 FPS**） |
| CPU 8 核满载 | `sysbench cpu --threads=8` | **17,261 events/s** |
| 3 分钟 8 核满载温控 | `scripts/thermal_stress_monitor.py` | 全程零降频（`2016 / 2803 / 2956 MHz` 直线锁满）；CPU 最高 `92.7°C`，电池仅 `26.6°C → 29.1°C` |
| UFS 4.0 真实直写 | `dd oflag=direct` 2GB 单线程 | **724 MB/s** |
| 120W 私有快充 | `xiaomi-mipps-auth` 握手 | 通过（`authentic_verified=1`，`apdo_max=120`）— 实时读数见 `scripts/power_supply_monitor.py` |

## 已知硬伤与局限

- 音频 DSP（`qcom-apm`）在部分场景可能超时，尤其是无头 RDP 会话。
- 7 个 PMIC 温度告警传感器处于 deferred probe 状态。
- 相机与自动旋转尚待完善。
- 重启后 Wi-Fi MAC 地址随机变化（需固定 MAC）。
- 异常断电后**没有任何 BIOS / U 盘救援手段**——这正是上面忠告所说的问题。

## 文档与归档资产导航

| 资产 | 说明 |
| --- | --- |
| [`README_upstream.md`](README_upstream.md) | 上游 `ianchb/debian-sheng` 原始 README（原封不动保留） |
| [`doc/guide_zh_CN.md`](doc/guide_zh_CN.md) / [`doc/guide_en.md`](doc/guide_en.md) | 完整实战手册（UniXNU 风格）：有效方法、可用软件矩阵，以及弯路与踩坑的诚实复盘 |
| [`doc/debian-sheng-single-boot-guide.md`](doc/debian-sheng-single-boot-guide.md) | 历史单篇笔记：单系统引导 |
| [`doc/debian-sheng-install-guide.md`](doc/debian-sheng-install-guide.md) | 历史单篇笔记：安装流程 |
| [`doc/debian-sheng-ssh-setup.md`](doc/debian-sheng-ssh-setup.md) | 历史单篇笔记：SSH 配置 |
| [`doc/rime-ice-and-vlc-setup.md`](doc/rime-ice-and-vlc-setup.md) | 历史单篇笔记：雾凇拼音输入法 + VLC |
| [`scripts/raw2simg.py`](scripts/raw2simg.py) | 解决 Windows `fastboot.exe` 刷 10.7GB 原始镜像时 `std::bad_alloc` 崩溃 |
| [`scripts/thermal_stress_monitor.py`](scripts/thermal_stress_monitor.py) | 3 分钟 8 核温控与频率监控 |
| [`scripts/power_supply_monitor.py`](scripts/power_supply_monitor.py) | 120W 快充实时电压 / 电流 / 瓦数读取 |
| [`configs/rime/default.custom.yaml`](configs/rime/default.custom.yaml) | 雾凇拼音 `rime-ice` 补丁 |
| [`configs/wireplumber/50-disable-alsa.conf`](configs/wireplumber/50-disable-alsa.conf) | 仅禁用 ALSA 声卡，同时保留 PipeWire 的 RDP 画面传输 |

## 快速开始

本仓库继承上游 `ianchb/debian-sheng` 的 GitHub Actions 云端构建——无需本地 Linux 环境。

1. Fork 或直接使用本仓库，触发 **GitHub Actions** 构建工作流，镜像在云端产出。
2. 从完成的构建中下载镜像产物。
3. 平板进入 Fastboot 模式后刷写：

```bash
fastboot flash boot boot.img
fastboot flash superuser superuser.img   # 构建有提供时
# Windows 下刷 10.7GB 原始镜像若报 std::bad_alloc 崩溃，先转换：
python scripts/raw2simg.py raw.img
fastboot flash userdata <镜像>.img
```

完整流程见 [`doc/guide_zh_CN.md`](doc/guide_zh_CN.md)，构建细节见上游 [ianchb/debian-sheng](https://github.com/ianchb/debian-sheng)。

## 致谢

特别感谢 [@ianchb](https://github.com/ianchb)、[@map220v](https://github.com/map220v)、[@alghiffaryfa19](https://github.com/alghiffaryfa19) 与 [@code002-2](https://github.com/code002-2)——本仓库建立在他们的工作之上。

想把设备刷回原厂 HyperOS 并回锁 BL？请看同伴仓库：[yukingai/xiaomi-pad-6s-pro-hyperos-restore-relock](https://github.com/yukingai/xiaomi-pad-6s-pro-hyperos-restore-relock)。
