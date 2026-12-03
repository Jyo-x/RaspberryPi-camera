# Raspberry Pi 指定 Wi-Fi 自動接続設定手順書
# Raspberry Pi 指定 Wi-Fi 自动连接设置手册

**対象 / 适用环境：** Raspberry Pi 5、Raspberry Pi OS、NetworkManager  
**目的 / 目的：** 指定した Wi-Fi を保存し、起動時に自動接続できるようにする。現在の接続は切り替えない。  
保存指定 Wi-Fi 配置，使树莓派开机时能够自动连接；配置过程中不主动切换当前网络。

---

## 1. 設定内容 / 配置内容

| 項目 / 项目 | 設定 / 设置 |
|---|---|
| Wi-Fi SSID | `24ejxxx` |
| 接続プロファイル / 连接配置名称 | `Campus-WiFi` |
| 認証方式 / 认证方式 | WPA-PSK（通常の Wi-Fi パスワード） |
| 自動接続 / 自动连接 | 有効 / 启用 |
| 優先度 / 优先级 | 既存プロファイルの最高値 + 10 / 现有配置最高优先级 + 10 |
| 即時接続 / 立即连接 | 行わない / 不执行 |

### 優先度の決め方 / 优先级分配方式

スクリプトは、`Campus-WiFi` 以外の接続プロファイルの自動接続優先度を確認し、その最大値に 10 を加えた値を設定する。

脚本会读取除 `Campus-WiFi` 以外的网络配置，找出现有最高自动连接优先级，并在此基础上加 10。

例 / 示例：

- 既存の最高優先度が 30 の場合、新しい優先度は 40。
- 如果现有最高优先级为 30，则新优先级为 40。
- 既存の最高優先度が 50 の場合、新しい優先度は 60。
- 如果现有最高优先级为 50，则新优先级为 60。

これにより、20 や 30 など、すでに使用されている値を固定で指定しない。

这样就不必固定使用已经被占用的 20 或 30。

---

## 2. スクリプトを Raspberry Pi に保存 / 将脚本保存到树莓派

別ファイル `wifi-autoconnect.sh` を Raspberry Pi にコピーする。  
将独立文件 `wifi-autoconnect.sh` 复制到树莓派。

Terminal を開き、スクリプトを保存したフォルダーへ移動する。  
打开 Terminal，进入脚本所在目录。

```bash
cd ~/所在目录
```

例如、ホームディレクトリに保存した場合：  
例如，脚本保存在用户主目录时：

```bash
cd ~
```

---

## 3. 実行権限を付与 / 添加执行权限

```bash
chmod +x wifi-autoconnect.sh
```

この操作により、スクリプトを実行できるようになる。  
执行后，脚本获得可执行权限。

---

## 4. スクリプトを実行 / 运行脚本

```bash
./wifi-autoconnect.sh
```

画面にパスワード入力欄が表示されたら、対象 Wi-Fi のパスワードを入力して Enter を押す。入力中は文字が表示されないが、正常な動作である。

出现密码输入提示后，输入目标 Wi-Fi 的密码并按 Enter。输入时终端不会显示字符，这是正常现象。

**重要 / 重要：** パスワードをスクリプト本文に書き込まない。  
不要把 Wi-Fi 密码直接写进脚本文件。

---

## 5. 設定結果を確認 / 检查配置结果

```bash
nmcli -f NAME,TYPE,AUTOCONNECT,AUTOCONNECT-PRIORITY connection show
```

`Campus-WiFi` の行を確認する。  
检查 `Campus-WiFi` 对应的行。

期待される設定 / 预期设置：

| 項目 / 项目 | 期待値 / 预期值 |
|---|---|
| NAME | `Campus-WiFi` |
| TYPE | `wifi` |
| AUTOCONNECT | `yes` |
| AUTOCONNECT-PRIORITY | 既存最高値 + 10 / 现有最高值 + 10 |

SSID と認証方式も確認する場合：  
如需进一步确认 SSID 和认证方式：

```bash
nmcli -f 802-11-wireless.ssid,802-11-wireless-security.key-mgmt,connection.autoconnect connection show Campus-WiFi
```

---

## 6. 現在の接続を維持 / 保持当前网络连接

このスクリプトは接続プロファイルの作成・変更だけを行い、`nmcli connection up` は実行しない。

此脚本只创建或修改网络配置，不执行 `nmcli connection up`。

したがって、設定作業中に Campus-WiFi へ切り替える操作は行わない。現在の家庭 Wi-Fi 接続と Screen Sharing を維持するための設計である。

因此，配置过程中不会主动切换到校园 Wi-Fi。此设计旨在保持当前家庭 Wi-Fi 和 Screen Sharing。

---

## 7. 学校での起動 / 在学校开机

Raspberry Pi を学校へ持って行き、`24ejxxx` の電波が届く場所で起動する。NetworkManager が保存済みプロファイルを利用して自動接続を試みる。

将树莓派带到学校，在 `24ejxxx` 信号覆盖范围内开机。NetworkManager 会尝试使用已保存的配置自动连接。

**注意 / 注意：**

- 自動接続は、SSID が検出でき、パスワードや学校側のネットワーク条件が正しい場合に限り成功する。
- 只有在能够检测到 SSID，且密码及学校网络条件正确时，自动连接才会成功。
- 優先度が高くても、接続成功が保証されるわけではない。
- 优先级较高不代表一定能够连接成功。
- 同じ SSID の認証方式や学校側の利用規則が変更された場合、追加設定が必要になることがある。
- 如果学校更改了认证方式或网络使用规则，可能需要重新配置。
- この設定は起動時のネットワーク選択に関するもので、稼働中に必ず高優先度ネットワークへ即時切り替える設定ではない。
- 此设置主要影响开机时的网络选择，并不保证运行过程中立即切换到优先级更高的网络。

---

## 8. トラブルシューティング / 故障排查

### プロファイルを確認 / 查看网络配置

```bash
nmcli connection show
```

### Wi-Fi デバイスの状態を確認 / 查看无线网卡状态

```bash
nmcli device status
```

### 利用可能な Wi-Fi を確認 / 扫描可用 Wi-Fi

```bash
nmcli device wifi list
```

### 自動接続設定を確認 / 检查自动连接设置

```bash
nmcli -f NAME,AUTOCONNECT,AUTOCONNECT-PRIORITY connection show
```

接続を手動で有効化するコマンド `nmcli connection up Campus-WiFi` は、現在の遠隔接続を切断する可能性がある。Screen Sharing を維持したい場合、遠隔操作中には実行しない。

手动启用连接的命令 `nmcli connection up Campus-WiFi` 可能导致当前远程连接中断。如果需要保持 Screen Sharing，不要在远程操作期间执行该命令。

---

## 9. スクリプトの設定変更 / 修改脚本参数

スクリプト冒頭の次の 2 行を編集する。  
修改脚本开头的以下两行：

```bash
SSID="24ejxxx"
PROFILE="Campus-WiFi"
```

別の Wi-Fi を設定する場合は、SSID とプロファイル名を変更する。パスワードは実行時に入力する。

如需配置其他 Wi-Fi，修改 SSID 和配置名称即可。密码仍在运行脚本时输入。
