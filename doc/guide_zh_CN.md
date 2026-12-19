# 小米平板 6S Pro（sheng）深度折腾 Debian 13 完整实战手册（简体中文版）

> 风格仿照 UniXNU 教程网站：分阶段编号递进，每章遵循
> **「目标与前提 → 核心步骤/命令 → 验证标准 → 避坑提示」**
> 的清晰工程手册结构。本手册所有步骤均经过实机验证；弯路已在第 7 章完整复盘。
>
> 英文完整版见 [guide_en.md](guide_en.md)（章节编号与内容完全镜像对应）。

---

## 目录

- [第 1 章 前置声明与适用边界](#第-1-章-前置声明与适用边界)
- [第 2 章 阶段一：云端构建 Debian 13 镜像（GitHub Actions）](#第-2-章-阶段一云端构建-debian-13-镜像github-actions)
- [第 3 章 阶段二：刷写镜像与 Windows `std::bad_alloc` 救援方案](#第-3-章-阶段二刷写镜像与-windows-stdbad_alloc-救援方案)
- [第 4 章 阶段三：桌面初始化、远程连接与基础调优](#第-4-章-阶段三桌面初始化远程连接与基础调优)
- [第 5 章 阶段四：ARM64 Debian 13 实测可用软件矩阵](#第-5-章-阶段四arm64-debian-13-实测可用软件矩阵)
- [第 6 章 阶段五：实机性能、120W 快充与温控验证](#第-6-章-阶段五实机性能120w-快充与温控验证)
- [第 7 章 阶段六：走过的弯路与踩坑复盘（核心避坑清单）](#第-7-章-阶段六走过的弯路与踩坑复盘核心避坑清单)
- [结语](#结语)

> 占位符约定：`<TABLET_IP>` = 平板局域网 IP；`<PC_IP>` = PC 局域网 IP；
> `<USER>` = 你创建的普通管理员用户名；`<PROXY_PORT>` = PC 端代理端口。
> 本手册不包含任何真实 IP、用户名、序列号、公钥或密码。

---

## 第 1 章 前置声明与适用边界

### 1.1 目标与前提

本系列教程的目标：在一台**小米平板 6S Pro（设备代号 `sheng`，骁龙 8 Gen 2，UFS 4.0，120W 快充，3:2 144Hz 屏幕）**上，刷入完整可日常使用的 **Debian 13 (trixie) GNOME 桌面**，并完成远程连接、中文输入、软件生态与性能验证的全套工程实践。

**适合人群：**

- 极客 / Linux 爱好者：想在 ARM64 移动设备上跑原生 GNU/Linux 桌面。
- Android 原理学习者：想理解 bootloader、A/B 分区、fastboot、sparse 镜像、binder 等 Android 底层机制。
- 刷机爱好者：有多次刷机经验，清楚刷机会抹掉全部数据，并接受设备可能变砖。

**劝退人群（请直接选 x86 笔记本）：**

| 劝退点 | 说明 |
| --- | --- |
| 无交互式 BIOS | 没有 x86 那样的 BIOS/UEFI 设置界面，出错后没有图形化引导菜单可回退 |
| 无 Live USB 救援 | 不能像 PC 那样插 U 盘进 Live 环境抢救数据；唯一救援通道是 fastboot 重刷 |
| 数据无保障 | 刷机必然清除 userdata；系统崩溃后强制断电可能卡在开机画面无法自救 |
| 日常主力机 | 如果这台平板是你的日用影音/笔记设备，请勿刷机，恢复出厂 HyperOS 是唯一稳妥结局 |

一句话：**把它当成一台可以折腾坏、且折腾坏了也无所谓的实验机**。满足这个前提再往下读。

### 1.2 环境要求

| 项目 | 要求 |
| --- | --- |
| 设备 | 小米平板 6S Pro，**Bootloader 已解锁**（小米官方解锁工具申请并等待解锁期），代号 `sheng` |
| PC 操作系统 | Windows 10/11（本手册的 fastboot/SSH/RDP 流程均以 Windows 端为基准） |
| PC 工具 | Android `platform-tools`（含 `adb.exe` / `fastboot.exe`），建议加入 `PATH` |
| 脚本运行时 | Python 3（用于仓库自带的 `scripts/raw2simg.py` 镜像转换、`scripts/power_supply_monitor.py`、`scripts/thermal_stress_monitor.py` 等脚本） |
| 网络 | 可访问 GitHub（构建镜像）；平板侧可访问局域网与镜像源 |
| 数据 | 平板数据已备份或确认可全清 |

### 1.3 验证标准

```powershell
adb devices          # 列出设备，状态为 device（未授权时先在平板上点允许）
fastboot --version   # 能打印版本号，确认 fastboot 可用
python --version     # Python 3.x
```

平板侧确认已解锁：

```bash
adb shell getprop ro.boot.flash.locked   # 输出 0 表示已解锁
adb reboot bootloader
fastboot devices                          # bootloader 下能列出设备
```

### 1.4 避坑提示

- **不要**在未解锁 Bootloader 的设备上尝试任何刷写命令，`fastboot flash` 会直接被拒绝甚至卡死。
- Bootloader 解锁会**清空一次数据**并失去官方 OTA 保修，先想清楚。
- `platform-tools` 请从 Android 官方下载最新版，旧版 `fastboot.exe` 对大镜像、动态分区支持有 bug。
- 全文占位符 `<TABLET_IP>` 等请替换为你自己的实际值；不要把真实 IP/用户名/序列号写进任何公开文档或仓库。

---

## 第 2 章 阶段一：云端构建 Debian 13 镜像（GitHub Actions）

### 2.1 目标与前提

本阶段不要求你有一台 Linux 构建机：**整条 Debian 13 rootfs 的构建全部放在 GitHub Actions 云端完成**，本地只负责下载产物并刷写。

前提：

- 一个 GitHub 账号；
- 目标源码仓库（提供 Actions 工作流、内核与设备适配、以及 `scripts/` 工具集）已可见；
- 本地装有解压工具（`boot-*.zip` / `rootfs-*.zip`）。

### 2.2 核心步骤

#### 2.2.1 Fork 仓库

1. 打开源仓库 → 右上角 **Fork** → Create fork，得到自己的 `<YOUR_GITHUB_NAME>/<REPO>`。

#### 2.2.2 设置 `ROOTFS_PASSWORD` Secret

构建工作流需要 rootfs 内默认 root 用户的密码（用于首次登录）：

1. 进入你 Fork 后的仓库 → **Settings → Secrets and variables → Actions**；
2. **New repository secret**：Name 填 `ROOTFS_PASSWORD`，Secret 填一个你自己的强密码；
3. 保存。该值只在云端注入构建环境，不会出现在日志明文中。

#### 2.2.3 启用 Actions

进入 **Actions** 标签页，若提示 workflows are disabled，点击 **I understand my workflows, go ahead and enable them** 启用。

#### 2.2.4 触发 `Build RootFS` 工作流（推荐参数表）

进入 **Actions → Build RootFS → Run workflow**，按官方界面给出的输入项填写，推荐参数如下：

| 参数 | 推荐值 | 说明 |
| --- | --- | --- |
| Debian 发行版代号 | `trixie` | 即 Debian 13，当前 stable |
| 桌面环境 | `GNOME` | 对 Wayland、`grdctl` 系统级 RDP、触屏屏幕键盘支持最好 |
| 默认 locale | `zh_CN.UTF-8` | 中文系统 + 中文输入法环境一次到位 |
| 分区方案 | `single (userdata)` | 推荐：整个 userdata 只装 Linux；进阶用户可选 `dual (linux)` 双系统（HyperOS 与 Linux 并存，但空间减半、复杂度更高） |
| 内核来源 | `prebuilt` | 使用仓库预编译内核，构建最快、成功率最高（自编译内核仅在需要自定义驱动时选） |

点击 **Run workflow**，等待构建完成（通常十几分钟到半小时，取决于 GitHub runner）。

#### 2.2.5 下载并解压 Artifacts

1. 构建成功的 run 页面底部 **Artifacts** 区会产出两个压缩包：
   - `boot-*.zip` —— boot 镜像（内核 + dtb/initramfs 等）；
   - `rootfs-*.zip` —— Debian 根文件系统原始镜像 `rootfs.img`（约 **10.7 GB**）；
2. 全部下载到本地一个目录，例如 `D:\sheng-debian\`；
3. 分别解压，得到 `boot.img` 与 `rootfs.img`。

### 2.3 验证标准

- 工作流变绿（build succeeded）；
- Artifacts 中同时存在 `boot-*.zip` 与 `rootfs-*.zip`；
- 解压后 `rootfs.img` 大小约 10.7 GB（`Get-Item .\rootfs.img | % Length` 约 10.7×2^30 字节量级），`boot.img` 数十 MB 量级；
- 首次刷入后用 `ROOTFS_PASSWORD` 能登录 root（第 3 章验证）。

### 2.4 避坑提示

- 忘记设置 `ROOTFS_PASSWORD` Secret 是最常见构建失败/无法登录原因，触发前务必先建。
- 选错分区方案没有反悔药：`single (userdata)` 会抹掉 HyperOS；想保留双系统的必须选 `dual (linux)`。
- `rootfs.img` 超过 GitHub 单文件展示上限属于正常现象，以 Actions 日志与 Artifact 为准。
- Artifacts 有保留期限，构建完成后尽快下载。
- 不要在 Actions 日志里粘贴或搜索他人 Secret，也**不要**把自己真实密码写进提交记录。

---

## 第 3 章 阶段二：刷写镜像与 Windows `std::bad_alloc` 救援方案

### 3.1 目标与前提

目标：把 `boot.img` 与 10.7GB 的 `rootfs.img` 成功刷入平板（单系统占用整个 userdata，slot b），并完成首次启动扩容。

**本章核心弯路预告**：Windows 端 `fastboot.exe` 直接刷原始 10.7GB `rootfs.img` 会触发 **`std::bad_alloc` 内存崩溃**。有效解法是先用仓库自带的 `scripts/raw2simg.py` 把原始镜像转成 Android 标准稀疏镜像（sparse image），再分块刷入。

前提：

- 第 2 章产出的 `boot.img`、`rootfs.img` 已就位；
- Python 3 可用；
- 平板能进 bootloader（`adb reboot bootloader`）。

### 3.2 核心步骤

#### 3.2.1 转换：原始镜像 → Android 稀疏镜像

```powershell
cd D:\sheng-debian
python .\scripts\raw2simg.py .\rootfs.img .\rootfs.simg
```

- 输入：10.7 GB 原始 raw `rootfs.img`；
- 输出：约 **4.3 GB** 的标准 Android 稀疏镜像 `rootfs.simg`（sparse 格式跳过了 ext4 文件系统的空闲块，所以体积大幅缩小）。

#### 3.2.2 分区与刷写（单系统 `slot b` 完整命令清单）

平板进入 bootloader：

```powershell
adb reboot bootloader
fastboot devices
```

> 以下为**单系统方案**命令清单：Linux 独占 userdata（当前分区布局下落到 slot b 对应的 userdata 区）。执行前再次确认数据已备份。

```powershell
:: 1) 刷 boot 镜像
fastboot flash boot_a boot.img
fastboot flash boot_b boot.img

:: 2) 关键：先清除 userdata，再刷 rootfs
fastboot erase userdata

:: 3) 刷稀疏镜像：fastboot 会自动把 simg 按 max-download-size 分成约 6 段高速写入
::    （实测全程约 114 秒完成，而原始镜像在 Windows 上根本刷不进去）
fastboot flash userdata rootfs.simg

:: 4) 重启进入 Debian
fastboot reboot
```

#### 3.2.3 首次启动与扩容

首次启动会走一遍 initramfs → GNOME GDM 登录，用 `ROOTFS_PASSWORD` 登录 root（或按构建脚本默认账号），打开终端执行**扩容校验**（镜像按分区上限生成，首次启动后 ext4 需要手动扩展到整个 userdata）：

```bash
sudo resize2fs /dev/sda29 && df -h /
```

`df -h /` 应显示根分区容量接近 userdata 实际可用空间（约 200+ GB 视机型存储而定）。

### 3.3 验证标准

- `raw2simg.py` 转换后 `rootfs.simg` 约 4.3 GB；
- `fastboot flash userdata rootfs.simg` 全程无 `std::bad_alloc`，分 6 段依次 `OKAY`，总耗时约 114 秒；
- 重启后能看到 GRUB/initramfs → Plymouth → GNOME GDM 登录界面；
- `resize2fs /dev/sda29` 成功，`df -h /` 显示根分区已占满 userdata；
- 触摸屏、Wi-Fi、扬声音可正常工作（GNOME 首启向导/设置里确认）。

### 3.4 避坑提示

- **`std::bad_alloc` 是本章最大坑**：Windows `fastboot.exe` 处理 10.7GB 原始镜像会内存崩溃报 `std::bad_alloc`，**不要反复重试原始镜像**，转稀疏镜像是唯一已验证出路（详见第 7 章踩坑 #1）。
- `fastboot erase userdata` 一步不可跳过，否则刷稀疏镜像时可能因目标分区残留 super/加密数据导致校验失败。
- 刷机全程请保持 USB 线稳定连接（建议直插主板 USB 口，不用 Hub），中途断线会导致分区写坏、平板变砖且无法自行救援。
- 刷完 `fastboot reboot` 前确认 `fastboot getvar current_slot` / 分区表符合你的方案预期；单系统方案下 `boot_a`/`boot_b` 都刷是最稳妥的做法。
- 首次启动若卡在 Plymouth 超过 5–10 分钟无磁盘活动，第 7 章踩坑 #8 的结论是：**没有 U 盘救援手段**，只能 fastboot 重刷；务必先把第 3.2 节命令存成脚本再动手。
- `/dev/sda29` 的分区号以 `lsblk` / `sudo fdisk -l /dev/sda` 实际输出为准，不同分区方案（single/dual）编号不同，勿照抄别处教程。

---

## 第 4 章 阶段三：桌面初始化、远程连接与基础调优

> 本章所有操作**全部经过实机验证有效**。为便于复用，建议按 4.2–4.10 顺序一次性执行完。

### 4.1 目标与前提

目标：把刚刷好的裸系统调到「可日用」状态——触屏键盘可用、SSH 免密、普通管理员账户权限正确、Windows 原生远程桌面可连、zram/省电/网络行为符合移动设备特性、下载与镜像源走国内加速。

前提：第 3 章系统已启动并能登录；平板与 PC 在同一局域网；PC 端有 OpenSSH 客户端（Windows 11 自带）。

### 4.2 触屏屏幕键盘激活（GNOME）

**核心步骤**：平板上打开
**设置 → 辅助功能 → 输入 → 屏幕键盘（Screen Keyboard）**，打开开关。

**验证标准**：在 GNOME Activities 搜索框或任意文本框点一下，屏幕底部弹出 OSK 软键盘。

**避坑提示**：OSK 默认只有英文布局，中文输入要靠第 5 章的 IBus-Rime 联动；**不要**去装 Fcitx5——它无法联动 GNOME 原生触屏屏幕键盘（详见第 7 章踩坑）。

### 4.3 SSH 免密登录与快捷别名

**核心步骤**（在 Windows PC 上执行）：

```powershell
:: 1) 生成密钥（已有则跳过）
ssh-keygen -t ed25519

:: 2) 上传公钥到平板（输入 root 或临时用户密码一次）
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh root@<TABLET_IP> "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"

:: 3) 编辑 ~/.ssh/config 增加快捷别名
```

`%USERPROFILE%\.ssh\config` 示例：

```sshconfig
Host sheng
    HostName <TABLET_IP>
    User root
    Port 22
    IdentityFile ~/.ssh/id_ed25519
```

之后直接 `ssh sheng` 即可免密登录。

**验证标准**：`ssh sheng "uname -a"` 无需输密码直接输出内核信息（ARM64 Debian）。

**避坑提示**：

- SSH 端口是 **22**，不是 RDP 的 3389（第 7 章踩坑 #3：拿 3389 连 SSH 必然失败）。
- 公钥内容属于敏感信息，写文档/截图时一律打码；本手册不收录任何真实公钥。

### 4.4 新建普通管理员用户（关键权限组）

**核心步骤**（root 下执行）：

```bash
useradd -m -s /bin/bash -G sudo,video,render,audio,input,plugdev,netdev,bluetooth <USER>
passwd <USER>
```

或对已有用户补组：

```bash
usermod -aG sudo,video,render,audio,input,plugdev,netdev,bluetooth <USER>
```

**验证标准**：

```bash
groups <USER>          # 应完整列出上面 7 个组
glxinfo | grep renderer   # 应显示 Adreno (FD740) 硬件渲染，而不是 llvmpipe
```

**避坑提示（本手册最重要的一条之一）**：

- **缺 `video` / `render` 组会让 GPU 直接退化为 `llvmpipe` CPU 软渲染**，桌面卡成幻灯片、`glmark2` 从数千帧掉到 12 FPS（第 7 章踩坑 #2）。新建用户后务必立即 `groups` 校验。
- `sudo` 组记得加，否则新用户连装软件都做不到。

### 4.5 GDM 自动登录切换

让平板开机直接进入 `<USER>` 的桌面会话（免输密码，平板形态更实用）：

编辑 `/etc/gdm3/daemon.conf`，在 `[daemon]` 段加入：

```ini
[daemon]
AutomaticLoginEnable = true
AutomaticLogin = <USER>
```

**验证标准**：`sudo systemctl restart gdm3`（或重启设备）后直接进入 `<USER>` 桌面，无需登录界面。

**避坑提示**：自动登录 = 任何拿到这台平板的人都能进入你的会话，公共场合请关闭；改配置时保留原注释行方便回退。

### 4.6 Windows 原生 `mstsc` 连接 GNOME 系统级远程登录

GNOME 内置 `gnome-remote-desktop` 支持系统级 RDP（登录界面级，非仅用户会话）。

**核心步骤**：

```bash
:: 1) 设置系统级 RDP 凭据（凭据自定义，勿使用真实生产密码）
sudo grdctl --system rdp enable
sudo grdctl --system rdp set-credentials <USER> '<RDP_PASSWORD>'
:: 2) 查看证书指纹（mstsc 首连需接受）
sudo grdctl --system rdp get-credentials
```

在 Windows 上新建 `sheng.rdp` 文件（或用 `mstsc` 保存连接后编辑），关键内容：

```ini
full address:s:<TABLET_IP>
username:s:<USER>
use redirection server name:i:1
```

> **`use redirection server name:i:1` 是消除「无法验证此远程计算机身份」不安全弹窗的关键**——GNOME 系统级 RDP 的证书与主机名不匹配问题靠这一行解决。

双击 `sheng.rdp`，输入凭据即可获得完整 GNOME Wayland 会话（分辨率自适应）。

**验证标准**：`mstsc` 连接后能进入完整 GNOME 桌面，无证书告警弹窗；音频、剪贴板重定向正常。

**避坑提示**：

- 系统级 RDP 的凭据由 `grdctl --system rdp set-credentials` 设置，**不是**用户登录密码本身；
- 若 RDP 反复闪退/无法连接，检查是否有人出于「排障」目的禁用了整个 `pipewire`——**Wayland 下 RDP 依赖 PipeWire ScreenCast**，正确做法是只禁 ALSA 输出（`configs/wireplumber/50-disable-alsa.conf`），详见第 7 章踩坑 #4；
- 3389 是 RDP、22 是 SSH，别混用。

### 4.7 zram 压缩交换空间

**核心步骤**：安装 `systemd-zram-generator` 并配置 `zstd` 压缩算法：

```bash
sudo apt install systemd-zram-generator
sudo tee /etc/systemd/zram-generator.conf >/dev/null <<'EOF'
[zram0]
zram-size = ram / 2
compression-algorithm = zstd
EOF
sudo systemctl daemon-reload
sudo systemctl start systemd-zram-setup@zram0.service
```

**验证标准**：

```bash
zramctl    # 出现 zram0，算法 zstd，大小约为内存一半
swapon --show
```

**避坑提示**：UFS 写入虽快，但长期重负载下 zram 比 SWAP 到 UFS 更省寿命；`zram-size` 别设成 `ram`（等于不压缩交换收益）。

### 4.8 跨用户共享工作区 `/srv/agent-workspace`

多用户（root 与普通管理员）之间共享文件的标准做法：

```bash
sudo mkdir -p /srv/agent-workspace
sudo chmod 2777 /srv/agent-workspace
sudo chown root:root /srv/agent-workspace
ln -s /srv/agent-workspace ~/<USER>/agent-workspace
ln -s /srv/agent-workspace /root/agent-workspace
```

`2777` = 所有用户可读写执行 + `setgid`（新文件继承目录属组，避免多用户互相覆盖权限问题）。

**验证标准**：`ls -ld /srv/agent-workspace` 权限位显示 `drwxrwsrwx`；不同用户在同一目录互写文件成功。

**避坑提示**：`2777` 意味着该目录内文件对所有本地用户可见，敏感数据请放各自家目录并加密；软链接放家目录是为了 `cd ~/agent-workspace` 顺手。

### 4.9 息屏 / 锁屏 / 休眠防断连 + Wi-Fi 省电关闭 + 固定 MAC

平板形态下，息屏默认会锁屏/挂起，导致 SSH/RDP 掉线。实测有效的防断连配置：

```bash
:: gsettings：关闭自动息屏、自动锁屏、自动挂起（用户会话内执行）
gsettings set org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type 'nothing'
gsettings set org.gnome.settings-daemon.plugins.power sleep-inactive-battery-type 'nothing'
gsettings set org.gnome.desktop.session idle-delay 0
gsettings set org.gnome.desktop.screensaver lock-enabled false
```

Wi-Fi 省电关闭（`wifi.powersave = 2` 表示禁用省电）：

```bash
sudo tee /etc/NetworkManager/conf.d/wifi-powersave.conf >/dev/null <<'EOF'
[connection]
wifi.powersave = 2
EOF
sudo systemctl restart NetworkManager
```

固定 Wi-Fi MAC（防止每次重启随机化 MAC 换 IP）：

```bash
nmcli connection modify "$(nmcli -g GENERAL.CONNECTION device show wlan0)" 802-11-wireless.mac-address "$(nmcli -g GENERAL.HWADDR device show wlan0)"
nmcli connection modify "$(nmcli -g GENERAL.CONNECTION device show wlan0)" wifi.cloned-mac-address permanent
sudo reboot
```

**验证标准**：

- 平板静置半小时后 SSH 会话不掉线；
- `iw dev wlan0 get power_save` 输出 `Power save: off`；
- 重启后 `ip a show wlan0` 的 MAC 与 IP 保持不变（配合路由器 DHCP 静态租约更稳）。

**避坑提示**：关闭息屏会增加耗电与（极小概率的）烧屏风险，实验机可接受；电池长期满电高温不建议常插 120W 直供电跑。

### 4.10 多线程下载工具与国内镜像源

**aria2c 多线程下载**（16 线程 + 16 连接 + 断点续传）：

```bash
sudo apt install aria2
aria2c -x 16 -s 16 -c <URL>
```

**TUNA 国内镜像源切换**（Debian 13 trixie）：

```bash
sudo sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list
# 或直接写入：
sudo tee /etc/apt/sources.list >/dev/null <<'EOF'
deb https://mirrors.tuna.tsinghua.edu.cn/debian/ trixie main contrib non-free non-free-firmware
deb https://mirrors.tuna.tsinghua.edu.cn/debian/ trixie-updates main contrib non-free non-free-firmware
deb https://mirrors.tuna.tsinghua.edu.cn/debian-security/ trixie-security main contrib non-free non-free-firmware
EOF
sudo apt update
```

**验证标准**：`apt update` 秒级完成且走 TUNA 域名；`aria2c` 下载大文件速度显著快于单线程 `wget`。

**避坑提示**：trixie 起官方源含 `non-free-firmware` 组件，漏写会导致部分固件包找不到；`aria2c` 对小文件收益有限，主要用于镜像/大包下载。

---

## 第 5 章 阶段四：ARM64 Debian 13 实测可用软件矩阵

### 5.1 目标与前提

目标：把系统装成一套在 ARM64 平板上**真正可用**的软件生态。下表全部为实机验证结果（✅ 实测可用；⚠️ 有条件可用；❌ 不可用/不推荐）。

前提：已完成第 4 章基础调优（普通管理员用户、TUNA 源、aria2c）。

### 5.2 软件矩阵总表

#### A. 基础桌面全家桶（官方源直装）

| 软件 | 类别 | ARM64 安装方式 | 实测状态与备注 |
| --- | --- | --- | --- |
| `nautilus` | 文件管理 | `sudo apt install nautilus` | ✅ GNOME 原生，触屏操作良好 |
| `chromium` | 浏览器 | `sudo apt install chromium` | ✅ Debian 官方 ARM64 构建，硬件加速正常 |
| `gnome-system-monitor` | 系统监控 | `sudo apt install gnome-system-monitor` | ✅ |
| `gnome-disk-utility` | 磁盘工具 | `sudo apt install gnome-disk-utility` | ✅ 可视化确认 UFS 4.0 读写 |
| `fonts-noto-cjk` | 中文字体 | `sudo apt install fonts-noto-cjk` | ✅ 中文渲染必备，最先装 |
| `btop` | 终端监控 | `sudo apt install btop` | ✅ 8 核频率/温度一目了然 |
| `gnome-shell-extension-manager` | 扩展管理 | `sudo apt install gnome-shell-extension-manager` | ✅ 配合 **Dash to Dock**（任务栏化）与 **Vitals**（顶栏资源显示） |

#### B. 中文输入法（兼顾触屏 OSK + 实体键盘）

| 软件 | 类别 | ARM64 安装方式 | 实测状态与备注 |
| --- | --- | --- | --- |
| **IBus-Rime + 雾凇拼音（rime-ice）** | 输入法 | `sudo apt install ibus-rime`，再拉取 `rime-ice` 配置放入 `~/.config/ibus/rime/` | ✅ **唯一实测同时兼容 GNOME 触屏屏幕键盘与实体键盘的方案**；配合仓库 `configs/rime/default.custom.yaml` 预置方案（简化字、候选数量、中英切换等） |

**避坑**：**Fcitx5 无法联动 GNOME 原生触屏屏幕键盘**（OSK 弹出后不接 Fcitx5 输入引擎，触屏下无法打中文），不要浪费时间尝试——详见第 7 章踩坑复盘。

**核心命令**：

```bash
sudo apt install ibus-rime
mkdir -p ~/.config/ibus/rime
git clone --depth 1 https://github.com/iDvelTheTime/rime-ice.git /tmp/rime-ice || true
# 常用镜像路径（若上仓库不可用，任选其一）：
# https://github.com/rimeinn/rime-ice
cp /tmp/rime-ice/*.yaml /tmp/rime-ice/opencc/* ~/.config/ibus/rime/ 2>/dev/null
cp <REPO>/configs/rime/default.custom.yaml ~/.config/ibus/rime/
ibus restart
gsettings set org.gnome.desktop.input-sources sources "[('xkb','us'),('ibus','rime')]"
```

**验证标准**：OSK 与实体键盘下 `Ctrl+Space` 切出 Rime，均能正常输入中文简体。

#### C. 影音播放

| 软件 | 类别 | ARM64 安装方式 | 实测状态与备注 |
| --- | --- | --- | --- |
| **VLC** | 视频播放 | `sudo apt install vlc` | ✅ 首选，全格式硬解 |
| MPV | 视频播放 | `sudo apt install mpv` | ✅ 轻量，Wayland 原生 |
| Celluloid | 视频播放 | `sudo apt install celluloid` | ✅ GNOME 风格的 MPV 前端 |
| **bilibili-linux** | B 站客户端 | 下载 [msojocs/bilibili-linux](https://github.com/msojocs/bilibili-linux) Releases 的 **`arm64.deb`**，`sudo dpkg -i` | ✅ B 站原生 Linux 移植版，实测 ARM64 包可装可用 |
| wiliwili | B 站客户端 | GitHub Releases 取 arm64 版 | ✅ 备选，轻量第三方 B 站客户端 |
| PotPlayer | 视频播放 | — | ❌ **仅限 Windows x64**，无 Linux 版，勿找 |

#### D. Markdown 与开发

| 软件 | 类别 | ARM64 安装方式 | 实测状态与备注 |
| --- | --- | --- | --- |
| **Obsidian** | Markdown 笔记 | 官网/GitHub Releases 下载 **`arm64.tar.gz` 绿色包**，解压即用 | ✅ 官方提供 ARM64 构建，解压到 `~/opt/` 加 `.desktop` 即可 |
| **Antigravity Desktop** | AI IDE / 开发 | 官方下载 **`linux-arm/Antigravity.tar.gz`** 解压运行 | ✅ 官方提供 ARM64 Linux 构建 |
| **Gemini** | AI 助手 | Chromium 独立窗口：`chromium --app=https://gemini.google.com` | ✅ 无需安装，`--app` 参数获得无地址栏独立窗口体验 |
| Typora | Markdown | — | ❌ 0.11.18 免费旧版**仅 amd64 无 arm64 构建**（第 7 章踩坑 #6），直接改用 Obsidian |

Obsidian 安装示例：

```bash
mkdir -p ~/opt && tar -xzf Obsidian-*.arm64.tar.gz -C ~/opt/obsidian
cat > ~/.local/share/applications/obsidian.desktop <<EOF
[Desktop Entry]
Name=Obsidian
Exec=$HOME/opt/obsidian/obsidian --enable-features=UseOzonePlatform --ozone-platform=wayland
Type=Application
Categories=Office;
EOF
```

#### E. 办公套件

| 软件 | 类别 | ARM64 安装方式 | 实测状态与备注 |
| --- | --- | --- | --- |
| **ONLYOFFICE Desktop Editors** | 办公套件 | 官网/GitHub Releases 下载 **`arm64.deb`**，`sudo apt install ./onlyoffice-*.deb` | ✅ **推荐**：界面最像微软 Office，docx/xlsx/pptx 兼容性好 |
| LibreOffice | 办公套件 | `sudo apt install libreoffice` | ✅ 官方源直装，稳定通用 |
| WPS Office 365 ARM64 | 办公套件 | 官方 arm64 包 | ❌ **不推荐**：Wayland 缺插件（需 `QT_QPA_PLATFORM=xcb` 强制 X11）、融合模式 QIPC 死锁，Debian 13（glibc 2.41）下仍卡死在 `KCEF/wpscloudsvr` 首页——详见第 7 章踩坑 #5 |

#### F. 安卓容器

| 软件 | 类别 | ARM64 安装方式 | 实测状态与备注 |
| --- | --- | --- | --- |
| **Waydroid** | 安卓容器 | 脚本安装 + 离线镜像初始化 | ✅ **7.3.4 内核已内置 `binder`**，无需额外打模块；配合 PC 代理与离线镜像可秒级初始化 |

**核心步骤**：

```bash
# 1) 安装 waydroid（官方源或脚本）
curl -s https://raw.githubusercontent.com/waydroid/waydroid/main/scripts/install-instructions.sh | sudo bash   # 或按官方文档添加 apt 源后 sudo apt install waydroid

# 2) 在 PC 端借助代理下载 arm64_only 系统镜像（走 <PROXY_PORT>）
export http_proxy=http://<PC_IP>:<PROXY_PORT> https_proxy=http://<PC_IP>:<PROXY_PORT>
#   下载 lineage/waydroid 官方 images（ARM64，vanilla）：
#   system.img + vendor.img（arm64_only 版本）

# 3) 离线放入镜像目录，实现秒级初始化（不走 waydroid 在线下载）
sudo cp system.img vendor.img /usr/share/waydroid-extra/images/
sudo waydroid init

# 4) 修改国内 Captive Portal 检测地址（避免联网检测超时）
sudo sed -i 's|connect.rom.miui.com|connect.rom.miui.com|' /var/lib/waydroid/waydroid.cfg 2>/dev/null || true
#   通用做法：编辑 waydroid 配置中 ro.boot.wifi/网络检测 URL 为
#   http://connect.rom.miui.com/generate_204
sudo waydroid session start
```

**验证标准**：`waydroid status` 显示 RUNNING；`waydroid show-full-ui` 打开安卓窗口，可装 APK、联网。

**避坑提示**：

- 下载镜像务必挂 PC 代理（`<PROXY_PORT>`），直接在平板容器内在线下载会超时；
- 镜像放 `/usr/share/waydroid-extra/images/` 后 `waydroid init` 离线秒级完成，不要反复删容器重下；
- Captive Portal 检测地址必须改成 `connect.rom.miui.com/generate_204`（或 `connect.rom.miui.com` 域名下的 generate_204），否则安卓内会提示「已连接但无法访问互联网」且部分应用拒绝联网。

### 5.3 验证标准（整章）

- `apt install` 全部来自 TUNA 且无架构错误（`dpkg --print-architecture` 输出 `arm64`）；
- IBus-Rime 在触屏 OSK 与实体键盘两种输入形态下均可输中文；
- VLC 播放 4K 视频不掉帧（硬解），B 站客户端可登录播放；
- Obsidian / Antigravity / ONLYOFFICE 桌面图标启动正常，Wayland 原生运行；
- Waydroid 安卓窗口可联网、可安装应用。

### 5.4 避坑提示（汇总）

1. 输入法只选 IBus-Rime；Fcitx5 与 GNOME OSK 不联动，勿试。
2. Electron 应用（Obsidian/Antigravity）Wayland 下如出现拖拽异常，加 `--ozone-platform=wayland` 参数。
3. WPS Office 365 ARM64 不要再试，时间是沉没成本（第 7 章 #5）。
4. Typora 无 arm64 旧版，勿寻（第 7 章 #6）。
5. Waydroid 镜像一定走 PC 代理下载后离线放置，容器内在线下载极易超时。
6. PotPlayer、Typora 等 Windows/x86-only 软件不在 ARM64 Linux 生态内，找替代品。

---

## 第 6 章 阶段五：实机性能、120W 快充与温控验证

### 6.1 目标与前提

目标：用可复现的脚本与命令，量化验证这台平板在 Debian 13 下的 GPU/CPU/存储/温控/充电真实水平，确认「权限修复后满血状态」。

前提：已完成第 4 章（尤其 4.4 权限组修复）；安装测试工具：

```bash
sudo apt install glmark2-wayland sysbench btop python3-pip
```

仓库附带两个监控脚本（建议随镜像放入 `/srv/agent-workspace/scripts/`）：

- `scripts/power_supply_monitor.py` —— 读取 `/sys/class/power_supply/*`，输出充电协议、`apdo_max`、`authentic_verified` 等认证字段；
- `scripts/thermal_stress_monitor.py` —— 压测期间采样各 CPU 频率、温度、电池温度，验证是否降频。

### 6.2 核心测试与实测数据

#### 6.2.1 GPU：`FD740`（Adreno 740）glmark2-wayland

```bash
glmark2-wayland
```

| 状态 | 结果 |
| --- | --- |
| 权限缺失（`llvmpipe` CPU 软渲染） | **仅 12 FPS**（几乎不可用） |
| **修复权限组后（硬件渲染）** | **总分 4479** |
| 部分子项（如纹理/着色器轻负载场景） | 最高 **5502 FPS** |

验证标准：`glxinfo | grep renderer`（或 `eglinfo`）显示 Adreno/FD740 而非 `llvmpipe`；`glmark2-wayland` 总分达数千分。

避坑提示：分数掉到个位数/十几 FPS 时，第一时间 `groups` 检查 `video,render` 组（第 7 章 #2），而不是怀疑设备性能。

#### 6.2.2 CPU：sysbench 8 线程

```bash
sysbench cpu --threads=8 --time=60 run
```

实测：**17,261 events/s**（骁龙 8 Gen 2，8 线程）。

#### 6.2.3 存储：UFS 4.0 真实速度（区分 tmpfs 陷阱）

```bash
# 正确做法：写到真实磁盘（家目录在 / 上）
dd if=/dev/zero of=~/test.bin bs=1M count=8192 oflag=direct conv=fdatasync
rm ~/test.bin
```

实测 **UFS 4.0：724 MB/s**（`oflag=direct`，绕过页缓存的真实写速）。

> ⚠️ 陷阱（第 7 章 #7）：如果写到 `/tmp`，Debian 下 `/tmp` 默认是 `tmpfs` **内存盘**，实测 4.1 GB/s——那是内存速度，不是 UFS 速度。

验证标准：测试路径 `df ~/test.bin` 确认落在 `/dev/sda29`（根分区），而非 `tmpfs`。

#### 6.2.4 温控与降频：3 分钟 8 核满载

```bash
# 两个终端分别运行：
python3 scripts/thermal_stress_monitor.py   # 采样频率/温度
stress-ng --cpu 8 --timeout 180s            # 或用 sysbench 持续 180 秒
```

实测结果（3 分钟满载）：

| 指标 | 数值 |
| --- | --- |
| 大核/中核/小核频率 | **2016 / 2803 / 2956 MHz**，全程**零降频** |
| CPU 峰值温度 | **92.7°C** |
| 电池温度 | **仅 29.1°C** |

结论：平板体积下 SoC 温度偏高但调度稳定，电池侧完全无热压力。

#### 6.2.5 120W 快充与 MiPPS 认证

```bash
python3 scripts/power_supply_monitor.py
```

实测关键字段：

| 字段 | 数值 | 含义 |
| --- | --- | --- |
| `apdo_max` | **120** | PD APDO 最高 120W |
| `authentic_verified` | **1** | 原装充电器 **MiPPS 认证通过** |

验证标准：插原装 120W 头后脚本输出 `apdo_max=120, authentic_verified=1`，且 `POWER_NOW` 达到两位数瓦特以上。

### 6.3 验证标准（汇总）

- GPU 硬件渲染分数 ≥ 4000（glmark2-wayland）；
- sysbench 8 线程 events/s 量级 ≥ 1.5 万；
- 真实磁盘直写 ≥ 700 MB/s；
- 3 分钟满载零降频；
- 充电认证字段为 `120` / `1`。

### 6.4 避坑提示

1. 性能「暴跌」几乎总是权限/渲染路径问题（llvmpipe），先查组再怀疑硬件。
2. 存储测速必须写真实磁盘路径（`~/`），`/tmp` 是 tmpfs（第 7 章 #7）。
3. 温控测试请放平板于硬质通风桌面，92.7°C 是 SoC 结温读数，手摸外壳远低于此，但长期满载仍建议散热支架。
4. 充电监控脚本需 root 或 `video`/`plugdev` 组权限读取 `/sys/class/power_supply`，报 Permission denied 时用 `sudo`。

---

## 第 7 章 阶段六：走过的弯路与踩坑复盘（核心避坑清单）

> 本章是整本手册价值最高的部分：每条按「**现象 → 根因 → 解决/结论**」结构复盘，全部为实机真实踩坑。

### 踩坑 #1：Windows `fastboot.exe` 刷原始 `rootfs.img` 报 `std::bad_alloc`

- **现象**：`fastboot flash userdata rootfs.img` 刷 10.7GB 原始镜像时，fastboot 崩溃退出，报 `std::bad_alloc`（内存分配失败）。
- **根因**：Windows 版 fastboot 对超大原始镜像的处理存在内存问题，10.7GB raw ext4 镜像在下载/写入缓冲阶段直接把进程内存打爆。
- **解决/结论**：使用仓库 `scripts/raw2simg.py` 把 10.7GB 原始镜像转换为约 **4.3GB** 标准 Android 稀疏镜像 `rootfs.simg`，先 `fastboot erase userdata`，再刷稀疏镜像（fastboot 自动分 6 段写入），**实测约 114 秒完成**。不要再浪费时间换 USB 口/换线/降 fastboot 版本重试原始镜像。

### 踩坑 #2：新建管理员账户忘记加 `video`/`render` 组 → GPU 退化为 12 FPS CPU 软渲染

- **现象**：新建普通管理员用户后桌面卡顿，`glmark2-wayland` 从数千分跌到 **12 FPS**，`glxinfo` 显示 `llvmpipe`。
- **根因**：新用户不在 `video`/`render` 组，无权访问 GPU 渲染节点（`/dev/dri/*`），Mesa 回退到 llvmpipe 软渲染。
- **解决/结论**：`usermod -aG sudo,video,render,audio,input,plugdev,netdev,bluetooth <USER>` 补齐全部权限组并重新登录；修复后 glmark2 恢复 **4479** 总分。**新建用户的命令里必须一次把组加全**（第 4.4 节）。

### 踩坑 #3：误用 `3389` 连 SSH / RDP 报无法连接

- **现象**：用 3389 端口连 SSH 失败，或分不清 RDP 与 SSH 该用哪个端口/哪种凭据。
- **根因**：**`3389` 是 RDP，`22` 是 SSH**，两套协议、两套凭据体系混为一谈。
- **解决/结论**：SSH 走 22 + 公钥免密（第 4.3 节）；远程桌面走 3389，且系统级 RDP 需先 `sudo grdctl --system rdp set-credentials <USER> '<RDP_PASSWORD>'` 设置专属凭据，`.rdp` 文件里加 `use redirection server name:i:1` 消除证书不安全弹窗（第 4.6 节）。

### 踩坑 #4：屏蔽整个 `pipewire` 排查音频超时，导致 RDP 闪退

- **现象**：为排查音频设备超时问题，直接 disable/mask 了整个 `pipewire` 服务，随后 RDP 连接反复闪退/黑屏无法建立会话。
- **根因**：**Wayland 下 GNOME 远程桌面（RDP）依赖 PipeWire ScreenCast 管道来捕获屏幕**；PipeWire 整个被禁掉后 gnome-remote-desktop 无画面源，会话直接崩溃。
- **解决/结论**：恢复 pipewire；若确需禁用 ALSA 相关音频路径，只加载仓库提供的 **`configs/wireplumber/50-disable-alsa.conf`**（WirePlumber 片段，仅禁用 ALSA 监视/节点），保留 PipeWire 本体与 ScreenCast 功能。

### 踩坑 #5：死磕 WPS Office 365 ARM64

- **现象**：WPS 365 ARM64 版在 Wayland 下无法正常启动/功能残缺；强行折腾后启动卡死在首页。
- **根因（多层叠加）**：
  1. Wayland 下缺 Qt 插件，需要 `QT_QPA_PLATFORM=xcb` 强制走 X11 兼容层；
  2. 融合模式（多组件合一）触发 **QIPC 进程间通信死锁**；
  3. 在 Debian 13（**glibc 2.41**）下，即便绕过前两条，仍卡死在 **`KCEF`（WPS 内嵌 Chromium 容器）+ `wpscloudsvr`** 首页加载，无解。
- **解决/结论**：**放弃 WPS，直接换 ONLYOFFICE Desktop Editors（官方 arm64.deb，界面最像微软 Office）或 LibreOffice（官方源直装）**。别再给国产 ARM64 适配半成品投入时间。

### 踩坑 #6：寻找 Typora 0.11.18 免费旧版

- **现象**：想找 Typora 免费旧版 0.11.18 的 Linux 包。
- **根因**：该版本只发布过 **amd64** 构建，**没有 arm64 版本**，这条路线在架构上就走不通。
- **解决/结论**：直接改用 **Obsidian**（官方 `arm64.tar.gz` 绿色包，功能更强且持续更新）。

### 踩坑 #7：`dd` 写 `/tmp` 误把 tmpfs 内存盘 4.1 GB/s 当成 UFS 4.0 磁盘速度

- **现象**：`dd if=/dev/zero of=/tmp/test.bin oflag=direct` 测出 4.1 GB/s 的「磁盘写速」，远超 UFS 4.0 标称。
- **根因**：Debian 13 下 `/tmp` 默认挂载为 **tmpfs（内存盘）**，写入根本不落盘；测的是内存带宽。
- **解决/结论**：测速必须写到真实磁盘路径——`dd if=/dev/zero of=~/test.bin bs=1M count=8192 oflag=direct conv=fdatasync`，实测 UFS 4.0 真实直写 **724 MB/s**。测速前先 `df <目标路径>` 确认文件系统类型。

### 踩坑 #8：音频 DSP 超时、PMIC 传感器 deferred probe、强断电后卡 Plymouth 无救援

- **现象**：系统日志持续出现音频 DSP（`qcom-apm`）probe 超时；另有 7 个 PMIC 温度告警传感器一直 `deferred probe`；一次强行断电后，设备卡死在 Plymouth 蓝色开机画面，反复重启无效。
- **根因**：高通音频 DSP 固件链路在 Debian 下仍不完善（qcom-apm 超时）；PMIC 部分温度传感器依赖的驱动/固件不可用而延后探测；一旦根文件系统/引导环节损坏，**该平台没有交互式 BIOS、没有 Live USB 救援通道**，用户态完全无法自救。
- **解决/结论**：在无法恢复引导的情况下，**最终决定：完整归档本手册全部经验（即本文档），并将设备恢复出厂 HyperOS**。这条路线的工程价值在于完整记录了「从可行到放弃」的全过程判断依据——**对普通用户而言，出厂 HyperOS 是这台设备唯一稳妥的归宿；对极客而言，这套流程可在下一台设备/下一版内核上复用**。

---

## 结语

这台小米平板 6S Pro（`sheng`）在 Debian 13 上的完整实践证明：骁龙 8 Gen 2 + UFS 4.0 + GNOME Wayland 的 ARM64 平板完全可以达到「日用级」的桌面体验——GPU 硬件渲染 4479 分、8 核满载零降频、UFS 直写 724 MB/s、120W MiPPS 认证快充全部真实可用。

但它的边界同样清晰：**没有 BIOS、没有 Live USB 救援、没有可控的自编译内核兜底**——一旦引导层出问题，唯一的退路就是 fastboot 重刷或恢复出厂。第 7 章的 8 条踩坑就是这条边界线的真实测绘。

把本手册当作下一台设备、下一个内核版本的起点，而不是终点。祝折腾愉快。
