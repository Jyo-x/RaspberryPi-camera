# Raspberry Pi 5 校园网（WPA2-Enterprise）开机自动连接配置手册

本手册适用于 **Raspberry Pi 5（Raspberry Pi OS / NetworkManager）**，用于在家庭网络或远程桌面（Screen Sharing / SSH）环境下，提前为树莓派配置需要「学号/用户名 + 密码」认证的 **WPA2-企业级校园网（PEAP / MSCHAPv2）** 开机自动连接。

### 本方案特点
* **不中断当前连接**：仅写入配置，不立即切换网络，远程操作过程中不会掉线。
* **不保存明文密码在脚本中**：通过终端安全交互读入密码，避免密码泄露到命令历史或公开仓库。
* **自动分配最高优先级**：自动读取现有网络配置的最高优先级并加 `10`，确保在学校开机时优先连接校园网。
* **防粘贴乱码**：全程采用纯英文单行短命令，避免在 Screen Sharing / VNC 环境下粘贴长脚本时出现字符错位。

---

## 操作前准备

在执行以下命令前，请先确认你已准备好两项信息（**请勿将真实信息上传至公开仓库**）：
1. **校园网 Wi-Fi 名称（SSID）**：下文命令中请将 `<YOUR_CAMPUS_SSID>` 替换为学校 Wi-Fi 的准确名称（区分大小写）。
2. **校园网认证账号**：下文命令中请将 `<YOUR_USERNAME>` 替换为你的学号或校园网用户名。

> **终端粘贴提示**：在树莓派桌面的 Terminal（终端）中，`Ctrl + V` 通常无效，请在黑色窗口内**右键 → `Paste`（粘贴）**或使用 **`Ctrl + Shift + V`**，然后按回车执行。

---

## 第一步：确认并设置 Wi-Fi 国家码（防止搜不到 5 GHz 校园网）

许多高校校园网运行在 5 GHz 特定信道（如 W56 频段）。若树莓派未正确设置所在地区的无线国家码，带到学校后可能无法扫描到该信号。

1. 查看当前 Wi-Fi 国家码：
   ```bash
   sudo raspi-config nonint get_wifi_country
   ```

2. 若输出为空或与你所在国家/地区不符，请将其设为对应的两位国家代码（例如日本为 `JP`，中国大陆为 `CN`，美国为 `US`；此操作不会断开当前网络，重启后生效）：
   ```bash
   sudo raspi-config nonint do_wifi_country JP
   ```

* **验证**：再次运行 `sudo raspi-config nonint get_wifi_country`，确认输出为你设定的国家代码。

---

## 第二步：清理旧的同名配置（可选）

如果此前尝试创建过名为 `Campus-WiFi` 的配置，先将其清理干净，避免冲突：

```bash
sudo nmcli connection delete "Campus-WiFi" 2>/dev/null || true
```

* **验证**：若提示找不到 `Campus-WiFi` 属于正常现象，光标回到命令行提示符即可继续。

---

## 第三步：自动计算最高自动连接优先级

读取当前树莓派中除 `Campus-WiFi` 外所有已保存网络的最高优先级，并在此基础上加 `10`：

```bash
MAX_P=$(nmcli -t --escape no -f NAME,AUTOCONNECT-PRIORITY connection show | awk -F: '$1!="Campus-WiFi" && $NF~/^-?[0-9]+$/ {if($NF>m) m=$NF} END{print m+0}') && echo $((MAX_P + 10))
```

* **验证**：终端输出一个数字（例如 `10` 或 `20`），并回到命令行提示符。

---

## 第四步：安全读入校园网密码

运行以下命令，通过终端交互方式读入密码：

```bash
read -r -s -p "Campus Password: " P; echo
```

* 出现 `Campus Password:` 提示后，直接输入你的**校园网账号密码**并按回车。
* **注意**：Linux 终端输入密码时**光标不会移动，屏幕上也不会显示任何字符或 `*` 号**，这是正常的防窥机制，输完直接按回车即可。
* **验证**：按回车后自动换行，光标重新回到命令行提示符。

---

## 第五步：写入 WPA2-Enterprise（PEAP / MSCHAPv2）自动连接配置

**请先将下面命令中的 `<YOUR_CAMPUS_SSID>` 和 `<YOUR_USERNAME>` 替换为你的真实信息**，再粘贴到树莓派终端执行：

```bash
sudo nmcli connection add type wifi ifname "*" con-name "Campus-WiFi" ssid "<YOUR_CAMPUS_SSID>" wifi-sec.key-mgmt wpa-eap 802-1x.eap peap 802-1x.phase2-auth mschapv2 802-1x.identity "<YOUR_USERNAME>" 802-1x.password "$P" 802-1x.password-flags 0 802-1x.system-ca-certs no connection.autoconnect yes connection.autoconnect-priority "$((MAX_P + 10))" && unset P
```

> **参数说明**：
> * `802-1x.password-flags 0`：将凭据保存为系统级，确保树莓派在无显示器、未登录桌面时也能开机自动连接。
> * `unset P`：配置写入完成后立刻清除当前终端内存中的临时密码变量。

* **验证**：终端输出 `Connection 'Campus-WiFi' (...) successfully added.`，且当前的远程连接（Screen Sharing / SSH）保持不断开。

---

## 第六步：核对已保存的配置参数

依次运行以下两条命令，确认配置无误：

1. 查看连接列表与优先级：
   ```bash
   nmcli -f NAME,TYPE,AUTOCONNECT,AUTOCONNECT-PRIORITY connection show
   ```
   * **验证**：列表中出现 `Campus-WiFi`，`TYPE` 为 `wifi`，`AUTOCONNECT` 为 `yes`，且 `AUTOCONNECT-PRIORITY` 为当前最高值。

2. 查看企业级认证详细参数：
   ```bash
   nmcli -f 802-11-wireless.ssid,802-11-wireless-security.key-mgmt,802-1x.eap,802-1x.phase2-auth,802-1x.identity,802-1x.password-flags,connection.autoconnect connection show Campus-WiFi
   ```
   * **验证**：确认输出中的 `ssid`、`identity` 与你的设置一致，且 `key-mgmt` 为 `wpa-eap`、`eap` 为 `peap`、`phase2-auth` 为 `mschapv2`、`password-flags` 为 `0`、`autoconnect` 为 `yes`。

---

## 注意事项与到校测试

1. **远程操作期间切勿手动启用该配置**：
   请**不要**在家或远程连接时运行 `nmcli connection up Campus-WiFi`，否则会强制切换网络并立刻断开当前的远程会话。
2. **安全关机后再断电带去学校**：
   确认第六步全部无误后，执行安全关机命令：
   ```bash
   sudo shutdown -h now
   ```
   等待树莓派主板绿色指示灯彻底熄灭、仅剩红灯常亮后再多等 5 秒，方可拔掉电源线。
3. **到校后验证方式**：
   将树莓派带到学校通电开机后，它会自动尝试连接校园网。由于多数高校校园网存在设备间隔离（可能无法直接通过局域网 IP 访问），建议通过已配置好的 **Tailscale 管理后台** 或 **Tailscale Funnel 网址** 确认树莓派是否成功上线。