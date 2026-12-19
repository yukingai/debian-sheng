# 小米平板 6S Pro（Debian 13 GNOME Wayland）IBus-Rime + 雾凇拼音 + VLC 安装说明

## 1. 安装软件包

```bash
sudo apt install -y ibus-rime vlc
```

如果默认源太慢，可临时切换到清华大学 TUNA 的 Debian 13 `trixie` 镜像（装完可改回）：

```bash
sudo cp /etc/apt/sources.list /etc/apt/sources.list.bak
echo "deb https://mirrors.tuna.tsinghua.edu.cn/debian/ trixie main non-free-firmware" | sudo tee /etc/apt/sources.list
echo "deb https://mirrors.tuna.tsinghua.edu.cn/debian/ trixie-updates main non-free-firmware" | sudo tee -a /etc/apt/sources.list
echo "deb https://mirrors.tuna.tsinghua.edu.cn/debian-security/ trixie-security main non-free-firmware" | sudo tee -a /etc/apt/sources.list
sudo apt update
```

## 2. 启用雾凇拼音（IBus-Rime）

- 雾凇拼音词库与 `default.custom.yaml` 已预部署到 `~/.config/ibus/rime/`，安装完 `ibus-rime` 后无需再下载。
- 刷新部署使其生效：

```bash
ibus restart
```

若 `ibus restart` 无响应，注销后重新登录即可。

- 在 GNOME 中添加输入法：**设置 → 键盘 → 输入源 → 「+」→ 汉语（中国）→ 汉语（Rime）**，添加后用 `Super+Space` 切换输入法。
- 左 `Shift` 可临时切换中英文。

## 3. VLC

安装完成后直接从应用列表打开 VLC 即可，无需额外配置。

> 如果 VLC 在 Wayland 下画面黑屏或缩放异常，可在偏好设置 → 视频里切输出模块。
