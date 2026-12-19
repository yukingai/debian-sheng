# Xiaomi Pad 6S Pro (`sheng`) Deep-Dive Debian 13 Complete Hands-On Guide (English Edition)

> Styled after the UniXNU tutorial site: progressively numbered phases, each chapter following the clean engineering-manual structure of
> **"Goals & Prerequisites → Core Steps/Commands → Verification → Pitfalls"**.
> Every step in this guide has been verified on real hardware; dead ends are fully post-mortemed in Chapter 7.
>
> Chinese full edition: [guide_zh_CN.md](guide_zh_CN.md) (chapter numbering and content mirror this document exactly).

---

## Table of Contents

- [Chapter 1: Preliminary Disclaimers and Scope of Applicability](#chapter-1-preliminary-disclaimers-and-scope-of-applicability)
- [Chapter 2: Phase One — Building the Debian 13 Image in the Cloud (GitHub Actions)](#chapter-2-phase-one--building-the-debian-13-image-in-the-cloud-github-actions)
- [Chapter 3: Phase Two — Flashing the Image and the Windows `std::bad_alloc` Rescue Plan](#chapter-3-phase-two--flashing-the-image-and-the-windows-stdbad_alloc-rescue-plan)
- [Chapter 4: Phase Three — Desktop Initialization, Remote Access, and Basic Tuning](#chapter-4-phase-three--desktop-initialization-remote-access-and-basic-tuning)
- [Chapter 5: Phase Four — Field-Tested Software Matrix for ARM64 Debian 13](#chapter-5-phase-four--field-tested-software-matrix-for-arm64-debian-13)
- [Chapter 6: Phase Five — Real-World Performance, 120W Fast Charging, and Thermal Verification](#chapter-6-phase-five--real-world-performance-120w-fast-charging-and-thermal-verification)
- [Chapter 7: Phase Six — Dead Ends and Post-Mortems (The Core Pitfall Checklist)](#chapter-7-phase-six--dead-ends-and-post-mortems-the-core-pitfall-checklist)
- [Closing Remarks](#closing-remarks)

> Placeholder conventions: `<TABLET_IP>` = the tablet's LAN IP; `<PC_IP>` = the PC's LAN IP;
> `<USER>` = the regular admin user you create; `<PROXY_PORT>` = the proxy port on the PC.
> This guide contains no real IPs, usernames, serial numbers, public keys, or passwords.

---

## Chapter 1: Preliminary Disclaimers and Scope of Applicability

### 1.1 Goals & Prerequisites

The goal of this guide: flash a **fully usable, daily-drivable Debian 13 (trixie) GNOME desktop** onto a **Xiaomi Pad 6S Pro (device codename `sheng`, Snapdragon 8 Gen 2, UFS 4.0, 120W fast charging, 3:2 144Hz display)**, and complete the full engineering workflow of remote access, Chinese input, software ecosystem setup, and performance verification.

**Who this is for:**

- Geeks / Linux enthusiasts who want to run a native GNU/Linux desktop on an ARM64 mobile device.
- Android internals learners who want to understand bootloader, A/B partitions, fastboot, sparse images, binder, and other low-level mechanisms.
- Flashing hobbyists with multiple prior flashes who understand that flashing wipes all data and accept that the device may be bricked.

**Who should walk away (and pick an x86 laptop instead):**

| Deal-breaker | Explanation |
| --- | --- |
| No interactive BIOS | There is no x86-style BIOS/UEFI setup screen; once something goes wrong there is no graphical boot menu to fall back on |
| No Live USB rescue | You cannot plug in a USB stick and boot a Live environment to rescue data like on a PC; the only rescue path is a fastboot reflash |
| No data guarantee | Flashing necessarily wipes userdata; after a system crash, a forced power-off can leave the device stuck on the boot logo with no self-recovery |
| Daily driver | If this tablet is your everyday media/notes device, do not flash it — restoring stock HyperOS is the only safe outcome |

In one sentence: **treat it as an experiment unit you can break, and one whose breaking you can shrug off.** Only read on if that premise holds.

### 1.2 Environment Requirements

| Item | Requirement |
| --- | --- |
| Device | Xiaomi Pad 6S Pro, **Bootloader unlocked** (apply via Xiaomi's official unlock tool and wait out the unlock period), codename `sheng` |
| PC OS | Windows 10/11 (the fastboot/SSH/RDP flows in this guide are all benchmarked on the Windows side) |
| PC tools | Android `platform-tools` (including `adb.exe` / `fastboot.exe`); adding them to `PATH` is recommended |
| Script runtime | Python 3 (for the repo's own `scripts/raw2simg.py` image conversion, `scripts/power_supply_monitor.py`, `scripts/thermal_stress_monitor.py`, etc.) |
| Network | Access to GitHub (for building the image); tablet-side access to the LAN and package mirrors |
| Data | Tablet data backed up, or confirmed disposable |

### 1.3 Verification

```powershell
adb devices          # Lists the device with status "device" (tap Allow on the tablet first if unauthorized)
fastboot --version   # Prints a version number, confirming fastboot works
python --version     # Python 3.x
```

Confirm the tablet is unlocked:

```bash
adb shell getprop ro.boot.flash.locked   # Output 0 means unlocked
adb reboot bootloader
fastboot devices                          # Device is listed in bootloader mode
```

### 1.4 Pitfalls

- **Do not** attempt any flash commands on a device whose bootloader is still locked — `fastboot flash` will be rejected outright and may hang.
- Bootloader unlocking **wipes data once** and forfeits official OTA warranty — think it through first.
- Download the latest `platform-tools` from the official Android site; old `fastboot.exe` builds have bugs with large images and dynamic partitions.
- Replace the placeholders (`<TABLET_IP>`, etc.) throughout with your own actual values; never put real IPs, usernames, or serial numbers into any public document or repository.

---

## Chapter 2: Phase One — Building the Debian 13 Image in the Cloud (GitHub Actions)

### 2.1 Goals & Prerequisites

This phase does not require you to own a Linux build machine: **the entire Debian 13 rootfs build runs in GitHub Actions in the cloud**; locally you only download the artifacts and flash them.

Prerequisites:

- A GitHub account;
- Access to the target source repository (which provides the Actions workflows, the kernel and device adaptation, and the `scripts/` toolset);
- A local archive extraction tool (for `boot-*.zip` / `rootfs-*.zip`).

### 2.2 Core Steps

#### 2.2.1 Fork the Repository

1. Open the source repository → **Fork** (top right) → Create fork; you now have your own `<YOUR_GITHUB_NAME>/<REPO>`.

#### 2.2.2 Set the `ROOTFS_PASSWORD` Secret

The build workflow needs the password of the default root user inside the rootfs (used for first login):

1. Go to your forked repository → **Settings → Secrets and variables → Actions**;
2. **New repository secret**: Name = `ROOTFS_PASSWORD`, Secret = a strong password of your own;
3. Save. The value is only injected into the cloud build environment and never appears in plaintext in logs.

#### 2.2.3 Enable Actions

Go to the **Actions** tab; if you see "workflows are disabled", click **I understand my workflows, go ahead and enable them**.

#### 2.2.4 Trigger the `Build RootFS` Workflow (Recommended Parameter Table)

Go to **Actions → Build RootFS → Run workflow** and fill in the inputs as presented by the UI. Recommended parameters:

| Parameter | Recommended value | Notes |
| --- | --- | --- |
| Debian release codename | `trixie` | i.e. Debian 13, current stable |
| Desktop environment | `GNOME` | Best support for Wayland, `grdctl` system-level RDP, and the touchscreen on-screen keyboard |
| Default locale | `zh_CN.UTF-8` | Chinese system + Chinese input method environment in one shot |
| Partition scheme | `single (userdata)` | Recommended: dedicate the whole userdata to Linux; advanced users may pick `dual (linux)` for a dual-boot setup (HyperOS and Linux side by side, but half the space and higher complexity) |
| Kernel source | `prebuilt` | Use the repo's prebuilt kernel — fastest build, highest success rate (self-built kernels are only for when you need custom drivers) |

Click **Run workflow** and wait for the build to finish (typically 15–30 minutes, depending on the GitHub runner).

#### 2.2.5 Download and Extract the Artifacts

1. At the bottom of a successful run page, the **Artifacts** section yields two archives:
   - `boot-*.zip` — the boot image (kernel + dtb/initramfs, etc.);
   - `rootfs-*.zip` — the Debian root filesystem raw image `rootfs.img` (about **10.7 GB**);
2. Download both into one local directory, e.g. `D:\sheng-debian\`;
3. Extract each — you get `boot.img` and `rootfs.img`.

### 2.3 Verification

- The workflow turns green (build succeeded);
- Artifacts contain both `boot-*.zip` and `rootfs-*.zip`;
- After extraction, `rootfs.img` is about 10.7 GB (`Get-Item .\rootfs.img | % Length` should be on the order of 10.7×2^30 bytes) and `boot.img` is tens of MB;
- After first flash, you can log in as root with `ROOTFS_PASSWORD` (verified in Chapter 3).

### 2.4 Pitfalls

- Forgetting to set the `ROOTFS_PASSWORD` secret is the most common cause of build failures / login failures — create it before triggering anything.
- There is no undo for the wrong partition scheme: `single (userdata)` erases HyperOS; if you want to keep dual boot, you must choose `dual (linux)`.
- `rootfs.img` exceeding GitHub's single-file display limit is normal; trust the Actions logs and the Artifact.
- Artifacts have a retention window — download them promptly after the build.
- Do not paste or search for anyone's secrets in Actions logs, and **never** put your real passwords into commit history.

---

## Chapter 3: Phase Two — Flashing the Image and the Windows `std::bad_alloc` Rescue Plan

### 3.1 Goals & Prerequisites

Goal: successfully flash `boot.img` and the 10.7 GB `rootfs.img` onto the tablet (single-boot occupying the entire userdata, slot b), and complete the first-boot resize.

**Heads-up on this chapter's big dead end**: on Windows, `fastboot.exe` crashes with a **`std::bad_alloc` out-of-memory failure** when flashing the raw 10.7 GB `rootfs.img` directly. The proven fix is to first convert the raw image into a standard Android sparse image with the repo's `scripts/raw2simg.py`, then flash it in chunks.

Prerequisites:

- `boot.img` and `rootfs.img` from Chapter 2 are in place;
- Python 3 is available;
- The tablet can enter bootloader mode (`adb reboot bootloader`).

### 3.2 Core Steps

#### 3.2.1 Convert: Raw Image → Android Sparse Image

```powershell
cd D:\sheng-debian
python .\scripts\raw2simg.py .\rootfs.img .\rootfs.simg
```

- Input: the 10.7 GB raw `rootfs.img`;
- Output: a standard Android sparse image `rootfs.simg` of about **4.3 GB** (the sparse format skips the free blocks of the ext4 filesystem, hence the large size reduction).

#### 3.2.2 Partition and Flash (Complete Command List for Single-Boot `slot b`)

Put the tablet into bootloader mode:

```powershell
adb reboot bootloader
fastboot devices
```

> The following is the **single-boot** command list: Linux owns userdata exclusively (with the current partition layout it lands in the slot-b userdata region). Re-confirm your data is backed up before running.

```powershell
:: 1) Flash the boot image
fastboot flash boot_a boot.img
fastboot flash boot_b boot.img

:: 2) Critical: erase userdata first, then flash rootfs
fastboot erase userdata

:: 3) Flash the sparse image: fastboot automatically splits the simg by max-download-size into ~6 chunks written at high speed
::    (measured: the whole flash completed in about 114 seconds; the raw image simply could not be flashed on Windows at all)
fastboot flash userdata rootfs.simg

:: 4) Reboot into Debian
fastboot reboot
```

#### 3.2.3 First Boot and Resize

First boot walks through initramfs → GNOME GDM login. Sign in as root with `ROOTFS_PASSWORD` (or the build script's default account), open a terminal, and run the **resize check** (the image is generated to the partition cap; after first boot ext4 needs to be manually extended to fill the whole userdata):

```bash
sudo resize2fs /dev/sda29 && df -h /
```

`df -h /` should show the root partition's capacity close to the actual usable space of userdata (about 200+ GB depending on the model's storage).

### 3.3 Verification

- After `raw2simg.py`, `rootfs.simg` is about 4.3 GB;
- `fastboot flash userdata rootfs.simg` runs without any `std::bad_alloc`, all 6 chunks report `OKAY` in sequence, total time about 114 seconds;
- After reboot you see GRUB/initramfs → Plymouth → the GNOME GDM login screen;
- `resize2fs /dev/sda29` succeeds and `df -h /` shows the root partition filling userdata;
- Touchscreen, Wi-Fi, and speakers work (confirm in the GNOME first-run wizard / Settings).

### 3.4 Pitfalls

- **`std::bad_alloc` is this chapter's biggest trap**: Windows `fastboot.exe` runs out of memory processing the 10.7 GB raw image and crashes with `std::bad_alloc`. **Do not retry the raw image over and over** — converting to sparse is the only proven way forward (see Pitfall #1 in Chapter 7).
- Do not skip `fastboot erase userdata`; otherwise flashing the sparse image may fail verification because of leftover super/encrypted data on the target partition.
- Keep the USB connection stable throughout (plug directly into a motherboard USB port, not a hub); a mid-flash disconnect corrupts partitions and bricks the tablet with no way to self-rescue.
- Before `fastboot reboot`, verify `fastboot getvar current_slot` / the partition table matches your chosen scheme; for single boot, flashing both `boot_a` and `boot_b` is the safest option.
- If first boot hangs on Plymouth for more than 5–10 minutes with no disk activity, Pitfall #8 in Chapter 7 concludes: **there is no USB-stick rescue** — only a fastboot reflash. Save the commands in Section 3.2 as a script before you start.
- The `/dev/sda29` partition number must be confirmed against the actual output of `lsblk` / `sudo fdisk -l /dev/sda`; single/dual schemes produce different numbers — do not copy blindly from other tutorials.

---

## Chapter 4: Phase Three — Desktop Initialization, Remote Access, and Basic Tuning

> Everything in this chapter **has been verified working on the actual device**. For easy reuse, execute Sections 4.2–4.10 in order, in one pass.

### 4.1 Goals & Prerequisites

Goal: bring the freshly flashed bare system to a "daily-drivable" state — usable touchscreen keyboard, passwordless SSH, correct permissions for a regular admin account, Windows-native Remote Desktop connectivity, zram/power-saving/network behavior appropriate for a mobile device, and downloads + apt mirrors on an accelerated mirror.

Prerequisites: the Chapter 3 system boots and you can log in; tablet and PC are on the same LAN; the PC has an OpenSSH client (built into Windows 11).

### 4.2 Enabling the Touchscreen On-Screen Keyboard (GNOME)

**Core steps**: on the tablet, open
**Settings → Accessibility → Typing → Screen Keyboard** and toggle it on.

**Verification**: tap the GNOME Activities search box or any text field — the OSK slides up from the bottom of the screen.

**Pitfalls**: the OSK only ships an English layout by default; Chinese input relies on the IBus-Rime integration in Chapter 5. **Do not** install Fcitx5 — it cannot integrate with GNOME's native touchscreen on-screen keyboard (see Chapter 7).

### 4.3 Passwordless SSH and a Quick Alias

**Core steps** (run on the Windows PC):

```powershell
:: 1) Generate a key (skip if you already have one)
ssh-keygen -t ed25519

:: 2) Upload the public key to the tablet (enter the root or temp-user password once)
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh root@<TABLET_IP> "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"

:: 3) Edit ~/.ssh/config to add a quick alias
```

Example `%USERPROFILE%\.ssh\config`:

```sshconfig
Host sheng
    HostName <TABLET_IP>
    User root
    Port 22
    IdentityFile ~/.ssh/id_ed25519
```

From then on, `ssh sheng` logs in without a password.

**Verification**: `ssh sheng "uname -a"` prints kernel info (ARM64 Debian) without prompting for a password.

**Pitfalls**:

- The SSH port is **22**, not RDP's 3389 (Chapter 7 Pitfall #3: trying SSH on 3389 will always fail).
- Public key contents are sensitive; always redact them in docs/screenshots. This guide includes no real public keys.

### 4.4 Creating a Regular Admin User (Critical Permission Groups)

**Core steps** (as root):

```bash
useradd -m -s /bin/bash -G sudo,video,render,audio,input,plugdev,netdev,bluetooth <USER>
passwd <USER>
```

Or add the groups to an existing user:

```bash
usermod -aG sudo,video,render,audio,input,plugdev,netdev,bluetooth <USER>
```

**Verification**:

```bash
groups <USER>          # Should list all 7 groups above
glxinfo | grep renderer   # Should show Adreno (FD740) hardware rendering, not llvmpipe
```

**Pitfalls (one of the most important items in this guide)**:

- **Missing the `video` / `render` groups makes the GPU fall back to `llvmpipe` CPU software rendering** — the desktop turns into a slideshow and `glmark2` drops from several thousand points to 12 FPS (Chapter 7 Pitfall #2). Run `groups` to verify immediately after creating the user.
- Remember to add the `sudo` group, or the new user cannot even install software.

### 4.5 Switching on GDM Auto-Login

Let the tablet boot straight into `<USER>`'s desktop session (no password prompt — far more practical in tablet form):

Edit `/etc/gdm3/daemon.conf` and add in the `[daemon]` section:

```ini
[daemon]
AutomaticLoginEnable = true
AutomaticLogin = <USER>
```

**Verification**: after `sudo systemctl restart gdm3` (or a reboot) the tablet goes straight to `<USER>`'s desktop with no login screen.

**Pitfalls**: auto-login means anyone who gets hold of the tablet enters your session — turn it off in public. Keep the original comment lines when editing the config so you can revert.

### 4.6 Windows-Native `mstsc` Connecting to GNOME System-Level Remote Login

GNOME's built-in `gnome-remote-desktop` supports system-level RDP (at the login-screen level, not just a user session).

**Core steps**:

```bash
:: 1) Set system-level RDP credentials (choose your own; do not reuse a real production password)
sudo grdctl --system rdp enable
sudo grdctl --system rdp set-credentials <USER> '<RDP_PASSWORD>'
:: 2) View the certificate fingerprint (mstsc will ask you to accept it on first connect)
sudo grdctl --system rdp get-credentials
```

On Windows, create a `sheng.rdp` file (or save a connection from `mstsc` and edit it); key lines:

```ini
full address:s:<TABLET_IP>
username:s:<USER>
use redirection server name:i:1
```

> **`use redirection server name:i:1` is the key to eliminating the "The identity of the remote computer cannot be verified" security warning** — this single line fixes GNOME system-level RDP's certificate/hostname mismatch.

Double-click `sheng.rdp`, enter the credentials, and you get a full GNOME Wayland session (resolution auto-adapts).

**Verification**: `mstsc` connects into a full GNOME desktop with no certificate warning popup; audio and clipboard redirection work.

**Pitfalls**:

- System-level RDP credentials are set by `grdctl --system rdp set-credentials` — they are **not** the user's login password;
- If RDP repeatedly crashes on connect / fails to connect, check whether someone disabled the entire `pipewire` "for troubleshooting" — **under Wayland, RDP depends on PipeWire ScreenCast**. The correct fix is to disable only ALSA output (`configs/wireplumber/50-disable-alsa.conf`); see Chapter 7 Pitfall #4;
- 3389 is RDP, 22 is SSH — do not mix them up.

### 4.7 zram Compressed Swap

**Core steps**: install `systemd-zram-generator` and configure the `zstd` compression algorithm:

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

**Verification**:

```bash
zramctl    # Shows zram0, algorithm zstd, size about half of RAM
swapon --show
```

**Pitfalls**: UFS writes are fast, but under sustained heavy load zram preserves flash lifespan better than swapping to UFS. Do not set `zram-size` to `ram` (that erases the benefit of compressed swap).

### 4.8 Cross-User Shared Workspace `/srv/agent-workspace`

The standard way to share files between multiple users (root and the regular admin):

```bash
sudo mkdir -p /srv/agent-workspace
sudo chmod 2777 /srv/agent-workspace
sudo chown root:root /srv/agent-workspace
ln -s /srv/agent-workspace ~/<USER>/agent-workspace
ln -s /srv/agent-workspace /root/agent-workspace
```

`2777` = read/write/execute for all users + `setgid` (new files inherit the directory's group, avoiding cross-user permission clashes).

**Verification**: `ls -ld /srv/agent-workspace` shows permission bits `drwxrwsrwx`; different users successfully write files into the same directory.

**Pitfalls**: `2777` means files in this directory are visible to all local users — put sensitive data in each user's home directory and encrypt it. The symlinks in home directories exist so `cd ~/agent-workspace` feels natural.

### 4.9 Anti-Disconnect on Screen-Off / Lock / Suspend + Wi-Fi Power-Save Off + Fixed MAC

In tablet form, screen-off defaults to lock/suspend, which drops SSH/RDP. The field-proven anti-disconnect configuration:

```bash
:: gsettings: disable auto screen-off, auto lock, auto suspend (run inside the user session)
gsettings set org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type 'nothing'
gsettings set org.gnome.settings-daemon.plugins.power sleep-inactive-battery-type 'nothing'
gsettings set org.gnome.desktop.session idle-delay 0
gsettings set org.gnome.desktop.screensaver lock-enabled false
```

Wi-Fi power-save off (`wifi.powersave = 2` means disable power saving):

```bash
sudo tee /etc/NetworkManager/conf.d/wifi-powersave.conf >/dev/null <<'EOF'
[connection]
wifi.powersave = 2
EOF
sudo systemctl restart NetworkManager
```

Pin the Wi-Fi MAC (prevent per-reboot MAC randomization from changing the IP):

```bash
nmcli connection modify "$(nmcli -g GENERAL.CONNECTION device show wlan0)" 802-11-wireless.mac-address "$(nmcli -g GENERAL.HWADDR device show wlan0)"
nmcli connection modify "$(nmcli -g GENERAL.CONNECTION device show wlan0)" wifi.cloned-mac-address permanent
sudo reboot
```

**Verification**:

- The SSH session survives the tablet idling for half an hour;
- `iw dev wlan0 get power_save` outputs `Power save: off`;
- After reboot, `ip a show wlan0` keeps the same MAC and IP (a router-side DHCP static lease makes this even more solid).

**Pitfalls**: disabling screen-off increases power draw and a (very small) burn-in risk — acceptable for an experiment unit. For long battery life, do not leave the device permanently on 120W direct power while fully charged and hot.

### 4.10 Multi-Threaded Downloads and Domestic Mirrors

**aria2c multi-threaded downloads** (16 threads + 16 connections + resume):

```bash
sudo apt install aria2
aria2c -x 16 -s 16 -c <URL>
```

**Switching to the TUNA domestic mirror** (Debian 13 trixie):

```bash
sudo sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list
# Or write it directly:
sudo tee /etc/apt/sources.list >/dev/null <<'EOF'
deb https://mirrors.tuna.tsinghua.edu.cn/debian/ trixie main contrib non-free non-free-firmware
deb https://mirrors.tuna.tsinghua.edu.cn/debian/ trixie-updates main contrib non-free non-free-firmware
deb https://mirrors.tuna.tsinghua.edu.cn/debian-security/ trixie-security main contrib non-free non-free-firmware
EOF
sudo apt update
```

**Verification**: `apt update` finishes in seconds and hits the TUNA domain; `aria2c` downloads large files dramatically faster than single-threaded `wget`.

**Pitfalls**: since trixie, the official repos include the `non-free-firmware` component — omitting it leaves some firmware packages unresolvable. `aria2c` gives little benefit on small files; use it mainly for images/large packages.

---

## Chapter 5: Phase Four — Field-Tested Software Matrix for ARM64 Debian 13

### 5.1 Goals & Prerequisites

Goal: turn the system into a software ecosystem that is **genuinely usable** on an ARM64 tablet. Every entry below is a field-tested result (✅ verified working; ⚠️ usable with conditions; ❌ unusable / not recommended).

Prerequisites: Chapter 4 basic tuning is complete (regular admin user, TUNA mirror, aria2c).

### 5.2 The Software Matrix

#### A. Basic Desktop Bundle (Straight from the Official Repos)

| Software | Category | ARM64 install method | Field-tested status & notes |
| --- | --- | --- | --- |
| `nautilus` | File manager | `sudo apt install nautilus` | ✅ GNOME native, good touch operation |
| `chromium` | Browser | `sudo apt install chromium` | ✅ Debian's official ARM64 build, hardware acceleration works |
| `gnome-system-monitor` | System monitor | `sudo apt install gnome-system-monitor` | ✅ |
| `gnome-disk-utility` | Disk tool | `sudo apt install gnome-disk-utility` | ✅ Visual confirmation of UFS 4.0 read/write |
| `fonts-noto-cjk` | Chinese fonts | `sudo apt install fonts-noto-cjk` | ✅ Essential for Chinese rendering — install first |
| `btop` | Terminal monitor | `sudo apt install btop` | ✅ Per-core frequencies/temps at a glance across all 8 cores |
| `gnome-shell-extension-manager` | Extension manager | `sudo apt install gnome-shell-extension-manager` | ✅ Pair with **Dash to Dock** (taskbar-style dock) and **Vitals** (top-bar resource display) |

#### B. Chinese Input Method (Covering Touchscreen OSK + Physical Keyboard)

| Software | Category | ARM64 install method | Field-tested status & notes |
| --- | --- | --- | --- |
| **IBus-Rime + Rime Ice (rime-ice)** | Input method | `sudo apt install ibus-rime`, then fetch the `rime-ice` config into `~/.config/ibus/rime/` | ✅ **The only field-tested scheme compatible with both GNOME's touchscreen on-screen keyboard and a physical keyboard**; pair with the repo's `configs/rime/default.custom.yaml` preset (simplified characters, candidate count, Chinese/English switching, etc.) |

**Pitfall**: **Fcitx5 cannot integrate with GNOME's native touchscreen on-screen keyboard** (when the OSK pops up it does not route through Fcitx5's input engine, so you cannot type Chinese via touch). Do not waste time trying — see the Chapter 7 post-mortem.

**Core commands**:

```bash
sudo apt install ibus-rime
mkdir -p ~/.config/ibus/rime
git clone --depth 1 https://github.com/iDvelTheTime/rime-ice.git /tmp/rime-ice || true
# Common mirror paths (if the repo above is unavailable, pick any one):
# https://github.com/rimeinn/rime-ice
cp /tmp/rime-ice/*.yaml /tmp/rime-ice/opencc/* ~/.config/ibus/rime/ 2>/dev/null
cp <REPO>/configs/rime/default.custom.yaml ~/.config/ibus/rime/
ibus restart
gsettings set org.gnome.desktop.input-sources sources "[('xkb','us'),('ibus','rime')]"
```

**Verification**: with both the OSK and a physical keyboard, `Ctrl+Space` brings up Rime and simplified Chinese input works in both.

#### C. Media Playback

| Software | Category | ARM64 install method | Field-tested status & notes |
| --- | --- | --- | --- |
| **VLC** | Video player | `sudo apt install vlc` | ✅ First choice, hardware decoding for all formats |
| MPV | Video player | `sudo apt install mpv` | ✅ Lightweight, Wayland-native |
| Celluloid | Video player | `sudo apt install celluloid` | ✅ GNOME-styled MPV frontend |
| **bilibili-linux** | Bilibili client | Download the **`arm64.deb`** from [msojocs/bilibili-linux](https://github.com/msojocs/bilibili-linux) Releases, `sudo dpkg -i` | ✅ Native Linux port of Bilibili; the ARM64 package installs and works |
| wiliwili | Bilibili client | Grab the arm64 build from GitHub Releases | ✅ Alternative; lightweight third-party Bilibili client |
| PotPlayer | Video player | — | ❌ **Windows x64 only**, no Linux build — stop looking |

#### D. Markdown and Development

| Software | Category | ARM64 install method | Field-tested status & notes |
| --- | --- | --- | --- |
| **Obsidian** | Markdown notes | Download the **`arm64.tar.gz` portable package** from the website / GitHub Releases; extract and run | ✅ Official ARM64 build available; extract to `~/opt/` plus a `.desktop` file and you're done |
| **Antigravity Desktop** | AI IDE / development | Download the official **`linux-arm/Antigravity.tar.gz`**, extract and run | ✅ Official ARM64 Linux build available |
| **Gemini** | AI assistant | Standalone Chromium window: `chromium --app=https://gemini.google.com` | ✅ Nothing to install; the `--app` flag gives a chrome-less standalone window |
| Typora | Markdown | — | ❌ The free legacy 0.11.18 build is **amd64-only, no arm64 build** (Chapter 7 Pitfall #6) — switch to Obsidian instead |

Obsidian install example:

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

#### E. Office Suites

| Software | Category | ARM64 install method | Field-tested status & notes |
| --- | --- | --- | --- |
| **ONLYOFFICE Desktop Editors** | Office suite | Download the **`arm64.deb`** from the website / GitHub Releases, `sudo apt install ./onlyoffice-*.deb` | ✅ **Recommended**: the UI closest to Microsoft Office, with good docx/xlsx/pptx compatibility |
| LibreOffice | Office suite | `sudo apt install libreoffice` | ✅ Straight from the official repos, stable and universal |
| WPS Office 365 ARM64 | Office suite | Official arm64 package | ❌ **Not recommended**: missing Wayland plugins (needs `QT_QPA_PLATFORM=xcb` to force X11), fused-mode QIPC deadlock, and on Debian 13 (glibc 2.41) it still hangs on the `KCEF/wpscloudsvr` landing page — see Chapter 7 Pitfall #5 |

#### F. Android Container

| Software | Category | ARM64 install method | Field-tested status & notes |
| --- | --- | --- | --- |
| **Waydroid** | Android container | Script install + offline image initialization | ✅ **The 7.3.4 kernel already ships with `binder`**, no extra module needed; with a PC proxy and offline images, initialization completes in seconds |

**Core steps**:

```bash
# 1) Install waydroid (official repo or script)
curl -s https://raw.githubusercontent.com/waydroid/waydroid/main/scripts/install-instructions.sh | sudo bash   # or add the apt repo per official docs, then sudo apt install waydroid

# 2) On the PC side, use the proxy to download the arm64_only system images (via <PROXY_PORT>)
export http_proxy=http://<PC_IP>:<PROXY_PORT> https_proxy=http://<PC_IP>:<PROXY_PORT>
#   Download the official lineage/waydroid images (ARM64, vanilla):
#   system.img + vendor.img (arm64_only variant)

# 3) Place the images offline for second-level initialization (skip waydroid's online download)
sudo cp system.img vendor.img /usr/share/waydroid-extra/images/
sudo waydroid init

# 4) Point the Captive Portal check at a domestic URL (avoids connectivity-check timeouts)
sudo sed -i 's|connect.rom.miui.com|connect.rom.miui.com|' /var/lib/waydroid/waydroid.cfg 2>/dev/null || true
#   General approach: edit the ro.boot.wifi / network-check URL in the waydroid config to
#   http://connect.rom.miui.com/generate_204
sudo waydroid session start
```

**Verification**: `waydroid status` shows RUNNING; `waydroid show-full-ui` opens the Android window, where you can install APKs and reach the network.

**Pitfalls**:

- Always download the images through the PC proxy (`<PROXY_PORT>`); downloading online from inside the tablet's container times out easily;
- After the images sit in `/usr/share/waydroid-extra/images/`, `waydroid init` completes offline in seconds — do not repeatedly delete the container and re-download;
- The Captive Portal check URL must be changed to `connect.rom.miui.com/generate_204` (or any generate_204 under the `connect.rom.miui.com` domain), otherwise Android reports "connected but no internet access" and some apps refuse to go online.

### 5.3 Verification (Whole Chapter)

- All `apt install`s come from TUNA with no architecture errors (`dpkg --print-architecture` outputs `arm64`);
- IBus-Rime inputs Chinese under both the touchscreen OSK and a physical keyboard;
- VLC plays 4K video without dropped frames (hardware decode); the Bilibili client logs in and plays;
- Obsidian / Antigravity / ONLYOFFICE launch from their desktop icons and run natively on Wayland;
- The Waydroid Android window can reach the network and install apps.

### 5.4 Pitfalls (Summary)

1. For input method, only choose IBus-Rime; Fcitx5 does not integrate with the GNOME OSK — do not try.
2. For Electron apps (Obsidian/Antigravity), add `--ozone-platform=wayland` if drag-and-drop misbehaves under Wayland.
3. Do not try WPS Office 365 ARM64 again — the time is sunk cost (Chapter 7 #5).
4. Typora has no legacy arm64 build — stop searching (Chapter 7 #6).
5. Always download Waydroid images via the PC proxy and place them offline; in-container online downloads time out easily.
6. Windows/x86-only software like PotPlayer and Typora simply does not exist in the ARM64 Linux ecosystem — find alternatives.

---

## Chapter 6: Phase Five — Real-World Performance, 120W Fast Charging, and Thermal Verification

### 6.1 Goals & Prerequisites

Goal: use reproducible scripts and commands to quantitatively verify this tablet's real GPU/CPU/storage/thermal/charging capabilities under Debian 13, confirming "full-blooded state after the permission fix".

Prerequisites: Chapter 4 is complete (especially the 4.4 permission-group fix); install the test tools:

```bash
sudo apt install glmark2-wayland sysbench btop python3-pip
```

The repo ships two monitoring scripts (recommended to place into `/srv/agent-workspace/scripts/` along with the image):

- `scripts/power_supply_monitor.py` — reads `/sys/class/power_supply/*` and reports the charging protocol, `apdo_max`, `authentic_verified`, and other authentication fields;
- `scripts/thermal_stress_monitor.py` — samples per-CPU frequencies, temperatures, and battery temperature during a stress test to verify whether throttling occurs.

### 6.2 Core Tests and Field Data

#### 6.2.1 GPU: `FD740` (Adreno 740) glmark2-wayland

```bash
glmark2-wayland
```

| State | Result |
| --- | --- |
| Missing permissions (`llvmpipe` CPU software rendering) | **Only 12 FPS** (nearly unusable) |
| **After the permission-group fix (hardware rendering)** | **Total score 4479** |
| Selected sub-tests (light-load texture/shader scenes) | Up to **5502 FPS** |

Verification: `glxinfo | grep renderer` (or `eglinfo`) shows Adreno/FD740 rather than `llvmpipe`; `glmark2-wayland` total score reaches the thousands.

Pitfalls: when the score collapses to single-digit/low-teens FPS, check the `video,render` groups with `groups` first (Chapter 7 #2) instead of doubting the hardware.

#### 6.2.2 CPU: sysbench, 8 Threads

```bash
sysbench cpu --threads=8 --time=60 run
```

Field result: **17,261 events/s** (Snapdragon 8 Gen 2, 8 threads).

#### 6.2.3 Storage: Real UFS 4.0 Speed (Avoiding the tmpfs Trap)

```bash
# Correct approach: write to real disk (home directory lives on /)
dd if=/dev/zero of=~/test.bin bs=1M count=8192 oflag=direct conv=fdatasync
rm ~/test.bin
```

Field result **UFS 4.0: 724 MB/s** (`oflag=direct`, the real write rate bypassing the page cache).

> ⚠️ Trap (Chapter 7 #7): if you write to `/tmp`, on Debian `/tmp` defaults to a `tmpfs` **RAM disk** — measured 4.1 GB/s. That is memory speed, not UFS speed.

Verification: `df ~/test.bin` confirms the test path lands on `/dev/sda29` (the root partition), not on `tmpfs`.

#### 6.2.4 Thermals and Throttling: 3 Minutes of Full Load on All 8 Cores

```bash
# Run in two separate terminals:
python3 scripts/thermal_stress_monitor.py   # Sample frequencies/temperatures
stress-ng --cpu 8 --timeout 180s            # Or use sysbench for 180 continuous seconds
```

Field results (3 minutes at full load):

| Metric | Value |
| --- | --- |
| Prime/mid/little core frequencies | **2016 / 2803 / 2956 MHz**, with **zero throttling** throughout |
| Peak CPU temperature | **92.7°C** |
| Battery temperature | **Only 29.1°C** |

Conclusion: in tablet volume the SoC runs hot but the scheduler stays stable; the battery side sees no thermal pressure at all.

#### 6.2.5 120W Fast Charging and MiPPS Authentication

```bash
python3 scripts/power_supply_monitor.py
```

Key field-tested fields:

| Field | Value | Meaning |
| --- | --- | --- |
| `apdo_max` | **120** | PD APDO tops out at 120W |
| `authentic_verified` | **1** | Original charger **passes MiPPS authentication** |

Verification: with the original 120W charger plugged in, the script outputs `apdo_max=120, authentic_verified=1`, and `POWER_NOW` reaches double-digit watts or more.

### 6.3 Verification (Summary)

- GPU hardware-rendering score ≥ 4000 (glmark2-wayland);
- sysbench 8-thread events/s on the order of ≥ 15,000;
- Real disk direct-write ≥ 700 MB/s;
- Zero throttling across 3 minutes of full load;
- Charging authentication fields read `120` / `1`.

### 6.4 Pitfalls

1. A performance "collapse" is almost always a permission/rendering-path problem (llvmpipe) — check groups before blaming hardware.
2. Storage benchmarks must write to a real disk path (`~/`); `/tmp` is tmpfs (Chapter 7 #7).
3. Run thermal tests with the tablet on a hard, ventilated desk. 92.7°C is the SoC junction reading; the chassis feels far cooler to the touch, but for sustained full load a cooling stand is still advisable.
4. The charging monitor script needs root or `video`/`plugdev` group membership to read `/sys/class/power_supply`; use `sudo` if you hit Permission denied.

---

## Chapter 7: Phase Six — Dead Ends and Post-Mortems (The Core Pitfall Checklist)

> This chapter is the most valuable part of the guide: each item follows the "**Symptom → Root Cause → Fix/Conclusion**" structure, and all of them are real field-tested dead ends.

### Pitfall #1: Windows `fastboot.exe` crashes with `std::bad_alloc` flashing the raw `rootfs.img`

- **Symptom**: flashing the 10.7 GB raw image with `fastboot flash userdata rootfs.img`, fastboot crashes and exits with `std::bad_alloc` (memory allocation failure).
- **Root cause**: the Windows fastboot build has memory-handling problems with oversized raw images; a 10.7 GB raw ext4 image blows up the process memory during the download/write buffering stage.
- **Fix/Conclusion**: use the repo's `scripts/raw2simg.py` to convert the 10.7 GB raw image into an about **4.3 GB** standard Android sparse image `rootfs.simg`, run `fastboot erase userdata` first, then flash the sparse image (fastboot automatically splits it into 6 chunks) — **measured completion in about 114 seconds**. Stop wasting time swapping USB ports/cables or downgrading fastboot to retry the raw image.

### Pitfall #2: New admin account missing the `video`/`render` groups → GPU falls back to 12 FPS CPU software rendering

- **Symptom**: after creating a regular admin user, the desktop stutters and `glmark2-wayland` collapses from several thousand points to **12 FPS**; `glxinfo` shows `llvmpipe`.
- **Root cause**: the new user is not in the `video`/`render` groups, has no access to the GPU render nodes (`/dev/dri/*`), and Mesa falls back to llvmpipe software rendering.
- **Fix/Conclusion**: `usermod -aG sudo,video,render,audio,input,plugdev,netdev,bluetooth <USER>` to add all permission groups, then log in again; after the fix glmark2 recovers to a **4479** total score. **The user-creation command must include all groups in one shot** (Section 4.4).

### Pitfall #3: Using `3389` for SSH / confusing RDP with SSH credentials

- **Symptom**: SSH on port 3389 fails, or confusion over which port/credential set belongs to RDP vs SSH.
- **Root cause**: **`3389` is RDP, `22` is SSH** — two protocols and two credential systems treated as one.
- **Fix/Conclusion**: SSH goes over 22 with passwordless public-key login (Section 4.3); remote desktop goes over 3389, and system-level RDP needs its own credentials set first via `sudo grdctl --system rdp set-credentials <USER> '<RDP_PASSWORD>'`, plus `use redirection server name:i:1` in the `.rdp` file to kill the certificate warning (Section 4.6).

### Pitfall #4: Masking the entire `pipewire` while debugging audio timeouts breaks RDP

- **Symptom**: while troubleshooting an audio device timeout, the entire `pipewire` service was disabled/masked; afterward RDP connections repeatedly crashed to desktop / black-screened and no session could be established.
- **Root cause**: **under Wayland, GNOME Remote Desktop (RDP) depends on the PipeWire ScreenCast pipeline to capture the screen**; with PipeWire fully disabled, gnome-remote-desktop has no video source and the session crashes outright.
- **Fix/Conclusion**: restore pipewire; if you genuinely need to disable ALSA-related audio paths, load only the repo-provided **`configs/wireplumber/50-disable-alsa.conf`** (a WirePlumber fragment that disables only ALSA monitoring/nodes), keeping PipeWire itself and ScreenCast intact.

### Pitfall #5: Grinding away at WPS Office 365 ARM64

- **Symptom**: WPS 365 ARM64 fails to start properly / has missing features under Wayland; after forced tinkering it hangs on the landing page at startup.
- **Root cause (compounding layers)**:
  1. Missing Qt plugins under Wayland; it needs `QT_QPA_PLATFORM=xcb` to force the X11 compatibility layer;
  2. Fused mode (multiple components merged into one) triggers a **QIPC inter-process communication deadlock**;
  3. On Debian 13 (**glibc 2.41**), even bypassing the first two, it still hangs on the **`KCEF` (WPS's embedded Chromium container) + `wpscloudsvr`** landing page. No fix exists.
- **Fix/Conclusion**: **abandon WPS and switch directly to ONLYOFFICE Desktop Editors (official arm64.deb, the UI closest to Microsoft Office) or LibreOffice (straight from the official repos)**. Stop investing time in half-finished domestic ARM64 ports.

### Pitfall #6: Hunting for the free legacy Typora 0.11.18

- **Symptom**: looking for a Linux package of Typora's free legacy version 0.11.18.
- **Root cause**: that version was only ever released as an **amd64** build; **no arm64 version exists**, so this route is architecturally a dead end.
- **Fix/Conclusion**: switch directly to **Obsidian** (official `arm64.tar.gz` portable package, more capable and actively updated).

### Pitfall #7: Mistaking `dd`-to-`/tmp` tmpfs RAM-disk 4.1 GB/s for UFS 4.0 disk speed

- **Symptom**: `dd if=/dev/zero of=/tmp/test.bin oflag=direct` reports a 4.1 GB/s "disk write rate", far above UFS 4.0's rating.
- **Root cause**: on Debian 13, `/tmp` is mounted as **tmpfs (a RAM disk)** by default; the writes never touch flash — you measured memory bandwidth.
- **Fix/Conclusion**: benchmarks must write to a real disk path — `dd if=/dev/zero of=~/test.bin bs=1M count=8192 oflag=direct conv=fdatasync` measured a real UFS 4.0 direct-write rate of **724 MB/s**. Run `df <target path>` to confirm the filesystem type before benchmarking.

### Pitfall #8: Audio DSP timeouts, PMIC sensors stuck in deferred probe, and a forced power-off that bricked boot with no rescue

- **Symptom**: the system log keeps showing audio DSP (`qcom-apm`) probe timeouts; 7 PMIC thermal-alarm sensors stay in `deferred probe` forever; after one forced power-off, the device froze on the blue Plymouth boot splash and repeated reboots did nothing.
- **Root cause**: the Qualcomm audio DSP firmware chain remains incomplete on Debian (qcom-apm timeouts); some PMIC temperature sensors defer probing because their drivers/firmware are unavailable; once the root filesystem or boot chain is damaged, **this platform has no interactive BIOS and no Live USB rescue channel** — userspace has no way to save itself.
- **Fix/Conclusion**: with boot unrecoverable, **the final decision was: fully archive the entire body of experience in this guide (i.e., this document) and restore the device to stock HyperOS**. The engineering value of this route lies in completely documenting the judgment trail "from viable to abandoned" — **for ordinary users, stock HyperOS is the only safe end state for this device; for hackers, this whole workflow is reusable on the next device / next kernel version**.

---

## Closing Remarks

This full practice run of Debian 13 on the Xiaomi Pad 6S Pro (`sheng`) proves that an ARM64 tablet with Snapdragon 8 Gen 2 + UFS 4.0 + GNOME Wayland can genuinely reach a "daily-driver" desktop experience — GPU hardware rendering at 4479 points, zero throttling across 8 fully loaded cores, UFS direct writes at 724 MB/s, and 120W MiPPS-authenticated fast charging, all confirmed working.

But its boundaries are equally clear: **no BIOS, no Live USB rescue, no controllable self-built kernel fallback** — once the boot layer breaks, the only way out is a fastboot reflash or restoring stock. The 8 pitfalls in Chapter 7 are the real survey of that boundary line.

Treat this guide as the starting point for the next device and the next kernel version, not the end. Happy hacking.
