# Raspberry Pi 5 学内 Wi-Fi（WPA2-Enterprise）起動時自動接続設定手順書

本手順書は **Raspberry Pi 5（Raspberry Pi OS / NetworkManager）** を対象とし、自宅ネットワークやリモートデスクトップ（Screen Sharing / SSH）環境下において、「学籍番号・ユーザー名＋パスワード」による認証を必要とする **WPA2-エンタープライズ学内 Wi-Fi（PEAP / MSCHAPv2）** の起動時自動接続を事前設定するためのものである。

### 本手法の特徴

* **現在の接続を維持**：設定プロファイルの書き込みのみを行い、ネットワークの即時切り替えは実行しないため、リモート操作中に接続が切断されない。

* **スクリプト内への平文パスワード非保存**：ターミナルの対話入力を用いてパスワードを読み込むため、コマンド履歴や公開リポジトリへのパスワード漏洩を防止できる。

* **最高優先度の自動割り当て**：既存ネットワークプロファイルの最高優先度を読み取り、自動的に `+10` した値を設定するため、大学での起動時に学内 Wi-Fi へ優先的に接続される。

* **貼り付け時の文字化け防止**：全工程を半角英数字の単一行コマンドで構成しており、Screen Sharing / VNC 環境下で長文スクリプトを貼り付けた際の文字ズレや化けを回避できる。

## 作業前の準備

以下のコマンドを実行する前に、2 つの接続情報を確認しておくこと（**実際の認証情報を公開リポジトリへアップロードしないこと**）。

1. **学内 Wi-Fi ネットワーク名（SSID）**：以降のコマンド内にある `<YOUR_CAMPUS_SSID>` を、大学の Wi-Fi の正確な名称（大文字・小文字を区別）に置換する。

2. **学内 Wi-Fi 認証アカウント**：以降のコマンド内にある `<YOUR_USERNAME>` を、自身の学籍番号またはユーザー名に置換する。

> **ターミナルへの貼り付けに関する注意**：Raspberry Pi デスクトップの Terminal（端末）では、通常 `Ctrl + V` は機能しない。黒い画面内で右クリック → `Paste`（貼り付け）を選択するか、**`Ctrl + Shift + V`** を押下してから Enter キーで実行すること。

## 第 1 段階：Wi-Fi 国コードの確認および設定（5 GHz 帯学内 Wi-Fi の検出漏れ防止）

多くの大学における学内 Wi-Fi は 5 GHz 帯の特定チャネル（W56 帯域等）で運用されている。Raspberry Pi に所在地域の無線国コードが正しく設定されていない場合、学内へ持ち込んだ際に電波を検出できないことがある。

1. 現在の Wi-Fi 国コードを確認する。

   ```bash
   sudo raspi-config nonint get_wifi_country
   ```

2. 出力が空欄、または所在国・地域と異なる場合は、該当する 2 文字の国コードを設定する（例：日本は `JP`、中国本土は `CN`、米国は `US`。本操作により現在の通信は切断されず、次回再起動時から反映される）。

   ```bash
   sudo raspi-config nonint do_wifi_country JP
   ```

* **確認**：再度 `sudo raspi-config nonint get_wifi_country` を実行し、設定した国コードが出力されることを確認する。

## 第 2 段階：既存の同名プロファイルの削除（任意）

過去に `Campus-WiFi` という名称のプロファイルを作成した経緯がある場合は、競合を防ぐため事前に削除しておく。

```bash
sudo nmcli connection delete "Campus-WiFi" 2>/dev/null || true
```

* **確認**：`Campus-WiFi` が見つからない旨のメッセージが表示されても正常であり、プロンプトが復帰すれば次へ進む。

## 第 3 段階：最高自動接続優先度の自動計算

現在の Raspberry Pi に保存されている `Campus-WiFi` 以外の全プロファイルから最高の自動接続優先度を取得し、それに `10` を加算した値を算出する。

```bash
MAX_P=$(nmcli -t --escape no -f NAME,AUTOCONNECT-PRIORITY connection show | awk -F: '$1!="Campus-WiFi" && $NF~/^-?[0-9]+$/ {if($NF>m) m=$NF} END{print m+0}') && echo $((MAX_P + 10))
```

* **確認**：ターミナルに数値（例：`10` や `20`）が出力され、コマンドプロンプトが復帰する。

## 第 4 段階：学内 Wi-Fi パスワードの安全な読み込み

以下のコマンドを実行し、ターミナルの対話プロンプトからパスワードを読み込む。

```bash
read -r -s -p "Campus Password: " P; echo
```

* `Campus Password:` と表示されたら、自身の**学内 Wi-Fi アカウントのパスワード**を入力し、Enter キーを押下する。

* **注意**：Linux ターミナルの仕様（覗き見防止機能）により、**パスワード入力中はカーソルが移動せず、文字や `*` 記号も一切画面に表示されない**。正常な動作であるため、そのまま入力を終えて Enter を押すこと。

* **確認**：Enter 押下後に改行され、コマンドプロンプトが復帰する。

## 第 5 段階：WPA2-Enterprise（PEAP / MSCHAPv2）自動接続プロファイルの作成

**以下のコマンド内にある `<YOUR_CAMPUS_SSID>` および `<YOUR_USERNAME>` を実際の値へ置換した上で**、Raspberry Pi のターミナルへ貼り付けて実行する。

```bash
sudo nmcli connection add type wifi ifname "*" con-name "Campus-WiFi" ssid "<YOUR_CAMPUS_SSID>" wifi-sec.key-mgmt wpa-eap 802-1x.eap peap 802-1x.phase2-auth mschapv2 802-1x.identity "<YOUR_USERNAME>" 802-1x.password "$P" 802-1x.password-flags 0 802-1x.system-ca-certs no connection.autoconnect yes connection.autoconnect-priority "$((MAX_P + 10))" && unset P
```

> **主要パラメータの解説**：
>
> * `802-1x.password-flags 0`：認証情報をシステムレベルで保存する設定。ディスプレイ未接続・デスクトップ未ログインの状態でも、起動時に自動接続できるようになる。
>
> * `unset P`：プロファイル作成直後に、現在のターミナルメモリ上に保持された一時パスワード変数を直ちに消去する。

* **確認**：ターミナルに `Connection 'Campus-WiFi' (...) successfully added.` と出力され、現在のリモート接続（Screen Sharing / SSH）が切断されずに維持されていることを確認する。

## 第 6 段階：保存済み設定パラメータの確認

以下の 2 つのコマンドを順に実行し、設定内容に誤りがないか検証する。

1. 接続プロファイル一覧および優先度の確認：

   ```bash
   nmcli -f NAME,TYPE,AUTOCONNECT,AUTOCONNECT-PRIORITY connection show
   ```

   * **確認**：一覧に `Campus-WiFi` が存在し、`TYPE` が `wifi`、`AUTOCONNECT` が `yes`、かつ `AUTOCONNECT-PRIORITY` が最高値になっていること。

2. エンタープライズ認証の詳細パラメータ確認：

   ```bash
   nmcli -f 802-11-wireless.ssid,802-11-wireless-security.key-mgmt,802-1x.eap,802-1x.phase2-auth,802-1x.identity,802-1x.password-flags,connection.autoconnect connection show Campus-WiFi
   ```

   * **確認**：`ssid` および `identity` が自身の設定値と一致しており、`key-mgmt` が `wpa-eap`、`eap` が `peap`、`phase2-auth` が `mschapv2`、`password-flags` が `0`、`autoconnect` が `yes` であることを確認する。

## 注意事項および大学での接続テスト

1. **リモート操作中は手動有効化を実行しないこと**：
   自宅やリモート接続中に `nmcli connection up Campus-WiFi` を実行すると、ネットワークの強制切り替えが発生し、現在のリモートセッションが即座に切断されるため実行してはならない。

2. **安全なシャットダウン後に電源を抜去すること**：
   第 6 段階の確認がすべて完了したら、以下のコマンドで安全にシャットダウンを行う。

   ```bash
   sudo shutdown -h now
   ```

   基板上の緑色 LED が完全に消灯し、赤色 LED のみの常時点灯になってからさらに 5 秒以上待機した上で電源ケーブルを抜去すること。

3. **大学での稼働確認方法**：
   Raspberry Pi を大学へ持ち込み通電・起動すると、自動的に学内 Wi-Fi への接続が試行される。多くの学内ネットワークでは端末間通信の分離（クライアントアイソレーション）が有効であり、同一 LAN 内の IP アドレスによる直接アクセスが遮断される場合がある。そのため、事前に構成した **Tailscale 管理コンソール** または **Tailscale Funnel の URL** を通じてオンライン状態を確認することを推奨する。