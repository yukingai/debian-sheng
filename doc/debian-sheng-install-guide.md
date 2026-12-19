# 小米平板 6S Pro（sheng）安装 Debian 13 双系统完整教程

> 适用方案：[`ianchb/debian-sheng`](https://github.com/ianchb/debian-sheng)（Debian 13 Trixie，社区公认最稳定版本）  
> 参考上游文档：[`code002-2/Xiaomi-pad-6s-pro-Linux`](https://github.com/code002-2/Xiaomi-pad-6s-pro-Linux)  
> 推荐模式：**双系统（Dual Boot，保留原厂 HyperOS 兜底）**

---

## ⚠️ 刷机前必读警告

1. **全量备份数据**：双系统重分区需要删除并重建 `userdata` 分区，**平板内所有个人数据、应用、照片都会清空**，原厂 HyperOS 会恢复出厂状态，请务必提前备份！
2. **保持电量充足**：操作前确保平板电量 ≥ 60%，并使用连接稳定的 USB 数据线直连电脑主板 USB 口。
3. **确认当前启动槽位**：本教程默认你的 HyperOS 运行在 **槽位 A（`a`）**，将 Debian 刷入 **槽位 B（`b`）**。刷写前请先在 Fastboot 模式下执行 `fastboot getvar current-slot` 确认；如果当前是 `b`，后续所有 `_b` / `set_active b` 命令请对应改为 `_a` / `set_active a`。

---

## 第 0 步：准备工具与环境

在开始前，请先确认以下 4 项已就绪：

1. **平板已解锁 Bootloader**（你已完成）。
2. **电脑已安装 ADB 与 Fastboot**：下载 Google 官方 [Android Platform-Tools](https://developer.android.com/tools/releases/platform-tools)，解压后能在命令行运行 `adb version` 和 `fastboot --version`。
3. **平板已刷入 TWRP Recovery**（用于进入 Recovery 执行 `parted` 重分区）。
4. **开启 USB 调试**：平板在 HyperOS「设置 → 我的设备 → 全部参数与信息」连续点击 OS 版本号开启开发者选项，然后在「更多设置 → 开发者选项」中开启 **USB 调试**。

---

## 第 1 步：获取 Debian 13 镜像（`boot.img` 与 `rootfs.img`）

你有两种方式获取镜像，**推荐方式 A**（可自定义用户名、密码、中文语言和桌面）：

### 方式 A：通过 GitHub Actions 云端定制（推荐）

1. 打开仓库：https://github.com/ianchb/debian-sheng
2. 点击右上角 **Fork**，将仓库复制到你自己的 GitHub 账号下。
3. **设置登录密码（推荐）**：
   - 进入你 Fork 后的仓库 → 点击上方 **Settings** → 左侧 **Secrets and variables** → **Actions** → 点击 **New repository secret**。
   - Name 填：`ROOTFS_PASSWORD`
   - Secret 填：你想设置的开机密码与 `root` 密码（不设置的话会回退为默认密码 `password`）。
4. **启用并运行构建**：
   - 点击仓库上方的 **Actions** 标签页，如果提示禁用，点击 `I understand my workflows, go ahead and enable them`。
   - 左侧栏选择 **Build RootFS** → 右侧点击 **Run workflow** 下拉菜单。
   - 推荐填写的参数如下（其余保持默认即可）：

| 参数 | 推荐值 | 说明 |
|---|---|---|
| **Debian Version** | `trixie` | Debian 13（最稳定） |
| **Desktop Environment** | `GNOME`（或 `KDE Plasma`） | 触屏平板体验推荐 GNOME，偏传统 PC 习惯选 KDE |
| **Autologin** | `true` | 开机自动登录 |
| **Username** | 自定义（如 `mi`） | 你的普通用户名 |
| **Hostname** | `xiaomi-sheng` | 主机名，默认即可 |
| **System language** | `zh_CN.UTF-8` | 中文系统界面 |
| **Boot mode** | `dual (linux)` | **双系统必选**（独立 `linux` 分区） |
| **Quiet boot** | `true` | 开启开机动画 |
| **Kernel source** | `prebuilt` | 使用官方预编译主线内核，省时稳妥 |

5. 点击绿色 **Run workflow**，等待构建完成（通常 10～20 分钟）。
6. 构建完成后点进该次运行记录，在页面底部 **Artifacts** 区域下载压缩包，解压得到 **`boot.img`** 和 **`rootfs.img`**。

### 方式 B：直接下载社区成品（不想自己构建）

打开汇总仓库 Releases 页面：https://github.com/code002-2/Xiaomi-pad-6s-pro-Linux/releases  
下载 Debian 13 的 **双系统（文件名带 `dual`）** `boot-*.img` 与 `rootfs-*.img`。

---

## 第 2 步：进入 TWRP 并划出 `linux` 双系统分区

> 💡 这一步会把 `userdata` 一分为二：前半段继续给 HyperOS，后半段新建 `linux` 分区给 Debian。

1. 平板连上电脑，在电脑终端执行命令重启到 TWRP：
   ```bash
   adb reboot recovery
   ```
2. 进入 TWRP 后，打开电脑终端进入平板 Shell：
   ```bash
   adb shell
   ```
3. 检查 TWRP 是否已内置 `parted`：
   ```bash
   which parted
   ```
   - 如果输出路径（如 `/sbin/parted`），直接运行 `parted /dev/block/sda`。
   - 如果提示未找到，先 `exit` 退出 shell，在电脑上推送你准备好的 ARM64 `parted` 文件：
     ```bash
     adb push <你的parted路径> /sdcard/parted
     adb shell
     chmod +x /sdcard/parted
     /sdcard/parted /dev/block/sda
     ```
4. 进入 `(parted)` 交互界面后，**先查看并核对分区表**：
   ```text
   print
   ```
   - 找到最右侧名称为 **`userdata`** 的那一行，记下它最左边的 **分区编号（通常是 `29`）** 以及它的 **Start 起始偏移（通常是 `12.7GB`）**。
   - ⚠️ **切勿盲目照抄数字**：如果屏幕显示的 `userdata` 编号或起始值不同，请以你屏幕上的实际数值为准！
5. 删除旧 `userdata` 并新建双系统分区（以下假设 `userdata` 编号为 `29`、起始为 `12.7GB`）：
   ```text
   rm 29
   ```
   按你的平板总容量，**三选一**执行对应的两条 `mkpart` 命令（你也可以自行调整比例，只要给 `linux` 留足 ≥ 32GB 即可）：
   - **256GB 版本**（HyperOS 128GB + Linux 128GB）：
     ```text
     mkpart userdata ext4 12.7GB 140.7GB
     mkpart linux ext4 140.7GB -0MB
     ```
   - **512GB 版本**（HyperOS 256GB + Linux 256GB）：
     ```text
     mkpart userdata ext4 12.7GB 262.35GB
     mkpart linux ext4 262.35GB -0MB
     ```
   - **1TB 版本**（HyperOS 512GB + Linux 512GB）：
     ```text
     mkpart userdata ext4 12.7GB 524.7GB
     mkpart linux ext4 524.7GB -0MB
     ```
6. 再次输入 `print` 核对结果：确认 **`29` 为 `userdata`**、**`30` 为 `linux`**，无误后输入 `quit` 退出 `parted`。

---

## 第 3 步：Fastboot 刷写 Debian 镜像并启动

1. 退出 `adb shell` 并重启到 Fastboot（Bootloader）模式：
   ```bash
   exit
   adb reboot bootloader
   ```
2. 确认设备已连接且当前槽位为 `a`：
   ```bash
   fastboot devices
   fastboot getvar current-slot
   ```
3. 切换到存放 `boot.img` 和 `rootfs.img` 的目录，依次执行以下命令刷入槽位 B（若文件名带后缀，请替换为实际文件名）：
   ```bash
   # 1. 擦除槽位 B 的 dtbo（避免设备树冲突）
   fastboot erase dtbo_b

   # 2. 将 Debian 内核刷入槽位 B 的 boot 分区
   fastboot flash boot_b boot.img

   # 3. 将 Debian 根文件系统刷入新建的 linux 分区（文件较大，需等待几分钟）
   fastboot flash linux rootfs.img

   # 4. 切换活动槽位到 B 并重启
   fastboot set_active b
   fastboot reboot
   ```

等待重启后，平板就会进入 **Debian 13** 桌面！

---

## 第 4 步：首次进入 Debian 必做两件事

### 1. 扩展根分区容量（必做）

默认刷入的 `rootfs.img` 只有约 8GB 可用空间。进入 Debian 桌面后，打开终端执行扩容命令：

```bash
sudo resize2fs /dev/sda30
```

完成后运行 `df -h`，确认根目录 `/` 已扩展到你刚才划出的完整容量。

### 2. 检查官方 Pogo Pin 键盘（如使用官方键盘）

- 每次重启进入 Linux 后，如果键盘无响应，**重新插拔一次背部 Pogo Pin 触点**即可触发认证。
- 可在终端检查认证服务状态：
  ```bash
  sudo systemctl status sheng-devauth
  ```
  看到 `Sent pad token to kernel driver!` 即表示认证成功。
- ⚠️ **2026 年 11 月后升级过新版 HyperOS 的用户注意**：如果出现「键盘背光和麦克风灯正常，但按键与触控板无输入」，请按官方修复文档操作：  
  https://github.com/code002-2/Xiaomi-pad-6s-pro-Linux/blob/main/docs/键盘认证修复.md

---

## 第 5 步：如何在 Debian 与 HyperOS 之间来回切换？

### 方法一：通用方式（Fastboot 槽位切换，无需 Root）

平板关机后按住 **音量减 + 电源键** 进入 Fastboot 模式，连接电脑执行：

- **切回原厂 HyperOS（槽位 A）**：
  ```bash
  fastboot set_active a
  fastboot reboot
  ```
- **切回 Debian Linux（槽位 B）**：
  ```bash
  fastboot set_active b
  fastboot reboot
  ```

### 方法二：平板端一键切换（需 Android 已 Root）

如果你给 HyperOS 刷了 Root（如 Magisk / KernelSU），可在 HyperOS 中配合社区工具 **WoaManager** 实现免电脑一键互切，详细说明见：  
https://github.com/code002-2/Xiaomi-pad-6s-pro-Linux/blob/main/docs/切换操作系统.md

---

## 附：遇到异常怎么兜底？

- **Linux 启动失败 / 卡屏**：长按电源键强制关机 → 按住「音量减 + 电源键」进 Fastboot → 执行 `fastboot set_active a` 和 `fastboot reboot` 即可立即回到原厂 HyperOS。
- **彻底恢复原厂单系统**：使用小米官方线刷包（MiFlash，注意选择「全部删除」，**不要**勾选「全部删除并 Lock」以免误回锁）即可恢复出厂分区表。
