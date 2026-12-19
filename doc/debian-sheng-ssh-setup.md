# 小米平板 6S Pro（Debian 13）SSH 配置指南

> 面向新手，照抄执行即可。平板信息：用户名 `username`，主机名 `xiaomi-sheng`。

---

## 前提检查

- ✅ 平板已刷入 Debian 13 (GNOME)，并已设置过 `ROOTFS_PASSWORD`（即 `username` 的密码）。
- ✅ **平板和 Windows 电脑必须连接同一个 Wi-Fi**（同一局域网）。
  - 可以在平板 GNOME 设置 → Wi-Fi 里确认网络名称，与电脑连接的 Wi-Fi 名称一致。

---

## 第一步：在 Debian 13 平板上安装并开启 OpenSSH 服务

以下命令都在**平板上的终端（Terminal）**中执行。

### 1. 更新软件源并安装 openssh-server

```bash
sudo apt update && sudo apt install -y openssh-server
```

（输入 `username` 的密码，即刷机时设置的 `ROOTFS_PASSWORD`。）

### 2. 设置开机自启并立即启动

```bash
sudo systemctl enable --now ssh
```

### 3. 确认服务运行状态

```bash
sudo systemctl status ssh --no-pager
```

看到 `Active: active (running)` 即为成功。按 `q` 退出查看。

### 4. 查看平板的局域网 IP 地址

```bash
ip -4 -br addr
```

输出类似：

```
lo        UNKNOWN  127.0.0.1/8
wlan0     UP       192.168.1.23/24
```

> 📌 找到 **`wlan0`** 那一行的地址（形如 `192.168.x.x` 或 `10.x.x.x`），这就是平板的局域网 IP。
> 下文用 `<平板IP>` 代替，请替换成你查到的实际 IP，例如 `192.168.1.23`。

### 5. 顺带提醒：512GB 扩容

如果还没做 512GB 存储扩容，连上 SSH 后**直接在电脑上敲下面这条命令**更方便（不用在平板上打字）：

```bash
sudo resize2fs /dev/sda29
```

---

## 第二步：在 Windows 电脑上测试密码登录

在 **Windows PowerShell** 中执行（`Win + X` → 终端/PowerShell）：

```powershell
ssh username@<平板IP>
```

- 首次连接会提示 `Are you sure you want to continue connecting?` → 输入 **`yes`** 回车。
- 提示 `password:` → 输入刷机时设置的 **`ROOTFS_PASSWORD`**（输入时不显示，正常输完回车）。
- 看到提示符变成平板一端（主机名 `xiaomi-sheng`），即登录成功。
- 输入 `exit` 退出。

---

## 第三步：配置 SSH 密钥免密登录（推荐）

### 1. 在 Windows PowerShell 生成密钥（如尚未生成）

```powershell
ssh-keygen -t ed25519 -C "windows-to-sheng"
```

一路回车即可（默认保存到 `C:\Users\你\.ssh\id_ed25519`）。

### 2. 把公钥推送到平板

Windows 默认没有 `ssh-copy-id`，用下面这条 **PowerShell 单行命令**代替（替换 `<平板IP>`）：

```powershell
Get-Content "$env:USERPROFILE\.ssh\id_ed25519.pub" | ssh username@<平板IP> "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
```

（会要求输入最后一次密码，之后就不需要密码了。）

### 3. 验证免密登录

```powershell
ssh username@<平板IP>
```

不再询问密码即成功。

---

## 第四步：配置 `~/.ssh/config` 快捷别名

在 Windows 上编辑（不存在则新建）`C:\Users\你\.ssh\config` 文件：

```powershell
notepad "$env:USERPROFILE\.ssh\config"
```

写入以下内容（替换 `<平板IP>`）：

```
Host sheng
    HostName <平板IP>
    User username
    IdentityFile ~/.ssh/id_ed25519
    ServerAliveInterval 60
```

保存后，以后只需一条命令即可直连平板：

```powershell
ssh sheng
```

---

## 常见问题速查

| 问题 | 排查方法 |
| --- | --- |
| **连接不上 / 超时（Connection timed out）** | ① 确认平板和电脑连的是**同一个 Wi-Fi**；② 登录路由器后台检查是否开启了 **AP 隔离**（客户端隔离），开启则设备间无法互访，请关闭；③ 在平板上确认服务在跑：`sudo systemctl status ssh --no-pager` |
| **IP 变动，`ssh sheng` 失效** | ① 在路由器后台把平板的 MAC 地址绑定 **DHCP 静态 IP**（推荐，一劳永逸）；② 或使用 mDNS：平板上安装 `sudo apt install -y avahi-daemon`，之后直接 `ssh username@xiaomi-sheng.local`（无需知道 IP） |
| **`Connection refused`** | 平板上 ssh 服务没启动：`sudo systemctl enable --now ssh` |
| **配了密钥仍要求密码** | 检查平板上 `~/.ssh` 权限为 `700`、`~/.ssh/authorized_keys` 为 `600`；确认 config 中 `IdentityFile` 路径正确 |
