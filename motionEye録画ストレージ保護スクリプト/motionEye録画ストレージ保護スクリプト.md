# motionEye 录像空间保护脚本 / motionEye 録画ストレージ保護スクリプト

适用设备：Raspberry Pi 4B / Raspberry Pi OS / motionEye  
対象機器：Raspberry Pi 4B / Raspberry Pi OS / motionEye

本工具管理的是 **microSD 卡或磁盘上的录像存储空间**，不是 Raspberry Pi 的 RAM（运行内存）。  
このツールが管理するのは、**microSD カードやディスク上の録画保存領域**です。Raspberry Pi の RAM（実行メモリ）は管理しません。

---

## 中文说明

### 1. 功能与清理规则

- 只统计指定 motionEye 媒体目录中的视频文件。
- 视频文件总量超过 **14 GiB** 时，按文件修改时间从旧到新删除，直到预计剩余量降至 **12 GiB** 左右。
- 只处理脚本中列出的常见视频扩展名：`.mp4`、`.m4v`、`.mkv`、`.avi`、`.mov`、`.3gp`、`.h264`、`.mjpeg`、`.mpeg`、`.mpg`、`.ts`、`.webm`。
- 不删除图片、日志、配置文件、数据库、系统文件、普通用户文件或 Tailscale 文件。
- 跳过最近 **10 分钟**内有修改的视频，以降低误删仍在写入的录像的风险。
- systemd 定时器在开机约 5 分钟后首次运行，之后每 10 分钟检查一次。

> 注意：脚本只会在配置的媒体目录及其子目录内查找文件。请勿把媒体目录或安全目录设置为 `/`、`/home`、`/var`、`/mnt` 等宽泛路径。

### 2. 确认 motionEye 的真实录像目录

在树莓派 Terminal 中执行：

```bash
sudo grep -n 'media_path' /etc/motioneye/motioneye.conf
```

motionEye 常见的默认媒体目录是：

```text
/var/lib/motioneye
```

但摄像头也可能在 motionEye 设置中使用单独的文件保存目录。请同时检查 motionEye 摄像头设置中的 **File Storage / Root Directory（文件存储目录）**，确认录像实际写入的位置。

如果实际录像目录不是 `/var/lib/motioneye`，请编辑 `motioneye_video_guard.py`，将 `MEDIA_DIR` 和 `SAFE_ROOT` 都改为已经确认的录像目录。两项默认值应保持一致；只有在确实需要把媒体目录放在安全目录的子目录中时，才调整为对应的父目录。

**不要在没有确认路径的情况下启用实际删除。**

### 3. 安装文件

将 ZIP 文件解压，并在树莓派上打开包含以下文件的目录：

- `motioneye_video_guard.py`
- `motioneye-video-guard.service`
- `motioneye-video-guard.timer`

在该目录的 Terminal 中依次执行：

```bash
sudo install -m 755 motioneye_video_guard.py /usr/local/sbin/motioneye_video_guard.py
sudo install -m 644 motioneye-video-guard.service /etc/systemd/system/motioneye-video-guard.service
sudo install -m 644 motioneye-video-guard.timer /etc/systemd/system/motioneye-video-guard.timer
```

### 4. 启用开机自动检查

初始配置为模拟模式 `DRY_RUN = True`，只列出拟删除文件，不会真正删除。

执行：

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now motioneye-video-guard.timer
```

### 5. 首次模拟运行并检查日志

手动触发一次检查：

```bash
sudo systemctl start motioneye-video-guard.service
```

查看日志：

```bash
sudo journalctl -u motioneye-video-guard.service -n 80 --no-pager
```

请确认：

1. `Monitoring video directory` 显示的是你刚才确认的真实录像目录。
2. 如果超过 14 GiB，`Would delete` 后列出的每个路径都确实是可以删除的监控录像。
3. 如果显示 `Below limit`，表示当前视频总量未超过 14 GiB，因此无需清理。

如果目录不正确，先停止定时器并修正脚本，不要启用实际删除：

```bash
sudo systemctl disable --now motioneye-video-guard.timer
```

### 6. 确认无误后启用自动删除

编辑脚本：

```bash
sudo nano /usr/local/sbin/motioneye_video_guard.py
```

找到：

```python
DRY_RUN = True
```

确认录像目录与模拟删除清单完全正确后，改为：

```python
DRY_RUN = False
```

保存后，手动执行一次：

```bash
sudo systemctl start motioneye-video-guard.service
sudo journalctl -u motioneye-video-guard.service -n 80 --no-pager
```

之后定时器会在开机约 5 分钟后运行，并每 10 分钟自动检查。超过 14 GiB 时才会尝试删除，清理目标为约 12 GiB。

### 7. 查看、停止和重新启用

查看定时器：

```bash
systemctl list-timers --all | grep motioneye-video-guard
```

停止并禁用自动清理：

```bash
sudo systemctl disable --now motioneye-video-guard.timer
```

重新启用：

```bash
sudo systemctl enable --now motioneye-video-guard.timer
```

### 8. 重要限制

- **14 GiB 是指定目录内、符合扩展名列表的视频文件合计上限，不是整张 SD 卡的总使用量上限。**
- 触发清理时，脚本按最早修改的视频优先删除，目标为约 12 GiB，以避免在阈值附近频繁触发。
- 最近 10 分钟内修改的视频会被跳过。如果可删除的视频不足，脚本可能暂时无法降到目标值，下一轮检查会再次尝试。
- 只识别脚本列出的扩展名。若实际录像格式不在列表中，先确认文件类型，再谨慎添加扩展名。
- 该脚本不保证在所有情况下都能将整张 SD 卡控制在某个容量以内；系统更新、日志、缓存和其他文件不在清理范围内。
- 建议定期检查日志及录像目录，并保留重要录像的独立备份。

---

## 日本語の説明

### 1. 機能と削除ルール

- motionEye の指定メディアディレクトリ内にある動画ファイルだけを集計します。
- 動画ファイルの合計容量が **14 GiB** を超えた場合、更新日時の古い動画から削除し、残りの容量が **約 12 GiB** になることを目指します。
- 対象はスクリプトに登録された一般的な動画拡張子のみです：`.mp4`、`.m4v`、`.mkv`、`.avi`、`.mov`、`.3gp`、`.h264`、`.mjpeg`、`.mpeg`、`.mpg`、`.ts`、`.webm`。
- 画像、ログ、設定ファイル、データベース、OS ファイル、一般ユーザーのファイル、Tailscale のファイルは削除しません。
- 直近 **10 分以内**に更新された動画は、録画中の可能性があるため削除対象から除外します。
- systemd タイマーは起動後約 5 分で初回実行し、その後 10 分ごとに確認します。

> 注意：スクリプトが検索するのは、設定したメディアディレクトリとそのサブディレクトリだけです。メディアディレクトリや安全確認用ディレクトリに `/`、`/home`、`/var`、`/mnt` などの広い範囲を指定しないでください。

### 2. motionEye の実際の録画保存先を確認する

Raspberry Pi の Terminal で次のコマンドを実行します。

```bash
sudo grep -n 'media_path' /etc/motioneye/motioneye.conf
```

motionEye の一般的なデフォルト保存先は次のとおりです。

```text
/var/lib/motioneye
```

ただし、カメラごとに別の保存先が設定されている場合があります。motionEye のカメラ設定にある **File Storage / Root Directory（ファイル保存先）** も確認し、録画ファイルが実際に保存される場所を特定してください。

実際の保存先が `/var/lib/motioneye` ではない場合は、`motioneye_video_guard.py` を編集し、`MEDIA_DIR` と `SAFE_ROOT` の両方を確認済みの録画保存先に変更してください。通常、この 2 つは同じパスにします。メディアディレクトリを安全確認用ディレクトリの配下に置く必要がある場合に限り、`SAFE_ROOT` をその親ディレクトリに設定してください。

**保存先を確認する前に、実際の削除を有効にしないでください。**

### 3. ファイルをインストールする

ZIP ファイルを展開し、次の 3 ファイルがあるディレクトリを Raspberry Pi 上で開きます。

- `motioneye_video_guard.py`
- `motioneye-video-guard.service`
- `motioneye-video-guard.timer`

そのディレクトリの Terminal で、次のコマンドを順番に実行します。

```bash
sudo install -m 755 motioneye_video_guard.py /usr/local/sbin/motioneye_video_guard.py
sudo install -m 644 motioneye-video-guard.service /etc/systemd/system/motioneye-video-guard.service
sudo install -m 644 motioneye-video-guard.timer /etc/systemd/system/motioneye-video-guard.timer
```

### 4. 起動時の自動チェックを有効にする

初期設定はシミュレーションモード `DRY_RUN = True` です。削除予定のファイルをログに表示するだけで、実際には削除しません。

次のコマンドを実行します。

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now motioneye-video-guard.timer
```

### 5. 最初にシミュレーションを実行してログを確認する

手動でチェックを 1 回実行します。

```bash
sudo systemctl start motioneye-video-guard.service
```

ログを確認します。

```bash
sudo journalctl -u motioneye-video-guard.service -n 80 --no-pager
```

次の点を確認してください。

1. `Monitoring video directory` に表示されるパスが、確認済みの実際の録画保存先と一致していること。
2. 14 GiB を超えている場合、`Would delete` の後に表示される各ファイルが、削除してよい監視録画であること。
3. `Below limit` と表示された場合、動画の合計容量は 14 GiB 以下であり、削除は不要です。

保存先が間違っている場合は、タイマーを停止してからスクリプトを修正してください。実削除は有効にしないでください。

```bash
sudo systemctl disable --now motioneye-video-guard.timer
```

### 6. 内容を確認した後、自動削除を有効にする

スクリプトを編集します。

```bash
sudo nano /usr/local/sbin/motioneye_video_guard.py
```

次の行を探します。

```python
DRY_RUN = True
```

録画保存先とシミュレーション結果が正しいことを十分に確認してから、次のように変更します。

```python
DRY_RUN = False
```

保存後、手動で 1 回実行します。

```bash
sudo systemctl start motioneye-video-guard.service
sudo journalctl -u motioneye-video-guard.service -n 80 --no-pager
```

以降は、起動後約 5 分で初回チェックを行い、その後 10 分ごとに自動確認します。動画の合計容量が 14 GiB を超えた場合にのみ削除を試み、約 12 GiB まで減らすことを目指します。

### 7. タイマーの確認・停止・再開

タイマーの状態を確認します。

```bash
systemctl list-timers --all | grep motioneye-video-guard
```

自動削除を停止して無効にします。

```bash
sudo systemctl disable --now motioneye-video-guard.timer
```

再度有効にします。

```bash
sudo systemctl enable --now motioneye-video-guard.timer
```

### 8. 重要な制限事項

- **14 GiB は、指定ディレクトリ内にある対象拡張子の動画ファイル合計容量の上限です。SD カード全体の使用容量の上限ではありません。**
- 削除が始まると、更新日時が最も古い動画から削除し、約 12 GiB まで減らすことを目指します。これにより、上限付近で削除が頻繁に繰り返されることを防ぎます。
- 直近 10 分以内に更新された動画は削除しません。削除可能な古い動画が不足している場合、目標容量まで減らせないことがあります。その場合は次回のチェックで再度試行します。
- 登録された拡張子の動画だけが対象です。実際の録画形式が一覧にない場合は、ファイル形式を確認してから慎重に拡張子を追加してください。
- このスクリプトは、どのような場合でも SD カード全体の使用容量を一定以下に保つものではありません。OS の更新ファイル、ログ、キャッシュ、その他のファイルは削除対象外です。
- ログと録画保存先を定期的に確認し、重要な録画は別の場所にもバックアップしてください。
