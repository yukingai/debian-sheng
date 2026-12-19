# 小米平板 6S Pro（12+512GB）Debian 13 单系统刷机指南

> 适用方案：[`yukingai/debian-sheng`](https://github.com/yukingai/debian-sheng)（已从 `ianchb/debian-sheng` Fork）  
> 模式：**单系统（Single Boot / `single (userdata)`）——512GB 全盘空间划给 Debian 13**  
> 优势：**无需刷 TWRP、无需 `parted` 手动重分区**，直接复用原厂 512GB `userdata` 分区，4 条 `fastboot` 命令即可完成！

---

## ⚠️ 刷前必须确认（2 件事）

1. **全量备份平板数据**：单系统会直接覆盖 `userdata` 与 `boot` 分区，**平板内原厂 HyperOS 与所有数据都会清空**。
2. **如果你有官方磁吸键盘**：在刷掉 HyperOS 之前，请先在当前 HyperOS 系统里**正常插拔一次官方键盘**（确保系统把在线认证密钥刷新写入 `persist` 分区，供后续 Linux 复用）。

---

## 第 1 步：在你的 GitHub 仓库触发云端构建

我已经通过 GitHub MCP 把仓库 Fork 到了你的账号下：  
https://github.com/yukingai/debian-sheng

因为 GitHub MCP 不支持设置 Actions Secret 和手动触发 Workflow，请你在浏览器完成这 3 下点击：

1. **设置开机密码（推荐）**：
   - 打开：https://github.com/yukingai/debian-sheng/settings/secrets/actions
   - 点击 **New repository secret**：
     - Name：`ROOTFS_PASSWORD`
     - Secret：你的自定义密码（不设置则默认密码为 `password`）
2. **启用并运行构建**：
   - 打开：https://github.com/yukingai/debian-sheng/actions
   - 如果提示禁用，点击 `I understand my workflows, go ahead and enable them`。
   - 左侧栏点 **Build RootFS** → 右侧点 **Run workflow**，按下面参数选择：

| 参数 | 选择值 | 说明 |
|---|---|---|
| **Debian Version** | `trixie` | Debian 13 稳定版 |
| **Desktop Environment** | `GNOME`（或 `KDE Plasma`） | 平板触控推荐 GNOME，键鼠办公习惯可选 KDE |
| **Autologin** | `true` | 开机自动登录 |
| **Username** | 自定义（如 `yuking`） | 你的系统用户名 |
| **System language** | `zh_CN.UTF-8` | 中文界面 |
| **Boot mode** | **`single (userdata)`** | **关键！单系统全盘 512GB 必选此项** |
| **Quiet boot** | `true` | 开启开机动画 |
| **Kernel source** | `prebuilt` | 官方预编译主线内核 |

3. 点击绿色 **Run workflow**，等待约 10～20 分钟构建完成。
4. 构建完成后点进该次运行记录，在底部 **Artifacts** 下载产物压缩包并解压，得到 **`boot.img`** 和 **`rootfs.img`**（例如放到 `D:\agent-workspace\2026\12\17\images\`）。

---

## 第 2 步：平板进入 Fastboot 并连接电脑

1. 平板完全关机。
2. 长按 **音量减 + 电源键**，直到屏幕出现 **FASTBOOT** 字样后松手。
3. 用稳定的 USB 数据线连接电脑（你的电脑已检测到 `D:\platform-tools\fastboot.exe`）。

---

## 第 3 步：Fastboot 刷写（可让我直接帮你执行）

在存放 `boot.img` 和 `rootfs.img` 的目录执行：

```bash
# 1. 确认设备已识别
fastboot devices

# 2. 擦除 A/B 双槽位的 dtbo
fastboot erase dtbo_ab

# 3. 刷入单系统内核 boot.img
fastboot flash boot boot.img

# 4. 刷入根文件系统到 512GB userdata 分区（耗时几分钟，请耐心等待）
fastboot flash userdata rootfs.img

# 5. 重启进入 Debian 13
fastboot reboot
```

---

## 第 4 步：首次进入 Debian 扩容全盘 512GB（必做）

默认刷入的 `rootfs.img` 镜像只占约 8GB，首次开机进入 Debian 桌面后，打开终端执行：

```bash
sudo resize2fs /dev/sda29
```

执行完成后输入 `df -h` 验证，根分区 `/` 就会显示完整的 ~480GB+ 可用空间。

---

## 附：日后想换回原厂 HyperOS 怎么办？

单系统随时可以通过小米官方线刷包（MiFlash）恢复原厂 HyperOS：
- 刷机时选择 **「全部删除」**，**切勿勾选「全部删除并 Lock」**（防止误回锁 BL）。
