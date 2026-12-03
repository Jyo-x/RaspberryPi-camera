#!/usr/bin/env bash
# Raspberry Pi Wi-Fi Auto-Connect Profile Setup
# Adds or updates one WPA-PSK Wi-Fi profile without activating it.

set -Eeuo pipefail

# -------- User-configurable settings --------
SSID="24ejxxx"
PROFILE="Campus-WiFi"
# --------------------------------------------

if ! command -v nmcli >/dev/null 2>&1; then
    echo "错误 / Error: nmcli（NetworkManager）が見つかりません。"
    exit 1
fi

echo "Wi-Fi 設定 / Wi-Fi configuration"
echo "SSID: ${SSID}"
echo "プロファイル / Profile: ${PROFILE}"
echo

read -r -s -p "Wi-Fi パスワード / Wi-Fi password: " WIFI_PASSWORD
printf '\n'

if [[ -z "${WIFI_PASSWORD}" ]]; then
    echo "エラー / Error: パスワードが空です。"
    exit 1
fi

# Find the highest autoconnect priority among all profiles except this one.
MAX_PRIORITY=0
while IFS=: read -r name priority; do
    [[ -z "${name}" ]] && continue
    [[ "${name}" == "${PROFILE}" ]] && continue
    [[ "${priority}" =~ ^-?[0-9]+$ ]] || continue
    if (( priority > MAX_PRIORITY )); then
        MAX_PRIORITY="${priority}"
    fi
done < <(nmcli -t --escape no -f NAME,AUTOCONNECT-PRIORITY connection show)

NEW_PRIORITY=$((MAX_PRIORITY + 10))

# Check whether the target profile already exists.
if nmcli -t --escape no -f NAME connection show | grep -Fxq -- "${PROFILE}"; then
    echo "既存プロファイルを更新します / Updating existing profile..."
    nmcli connection modify "${PROFILE}" \
        connection.type 802-11-wireless \
        802-11-wireless.ssid "${SSID}" \
        802-11-wireless-security.key-mgmt wpa-psk \
        802-11-wireless-security.psk "${WIFI_PASSWORD}" \
        connection.autoconnect yes \
        connection.autoconnect-priority "${NEW_PRIORITY}"
else
    echo "新しいプロファイルを作成します / Creating new profile..."
    nmcli connection add \
        type wifi \
        ifname "*" \
        con-name "${PROFILE}" \
        ssid "${SSID}" \
        wifi-sec.key-mgmt wpa-psk \
        wifi-sec.psk "${WIFI_PASSWORD}" \
        connection.autoconnect yes \
        connection.autoconnect-priority "${NEW_PRIORITY}"
fi

unset WIFI_PASSWORD

echo
echo "設定完了 / Configuration completed."
echo "SSID: ${SSID}"
echo "Profile: ${PROFILE}"
echo "Autoconnect: yes"
echo "Assigned priority: ${NEW_PRIORITY}"
echo
echo "注意 / Note:"
echo "このスクリプトは Wi-Fi を直ちに有効化・接続しません。"
echo "This script does NOT activate the Wi-Fi profile or switch networks."
echo "現在の接続と Screen Sharing はこの操作によって切断されません。"
echo "The current connection and Screen Sharing are not intentionally interrupted."
echo
echo "確認 / Verify:"
nmcli -f NAME,TYPE,AUTOCONNECT,AUTOCONNECT-PRIORITY connection show
