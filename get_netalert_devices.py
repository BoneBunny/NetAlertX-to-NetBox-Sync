#!/usr/bin/env python3
"""
NetAlertX to NetBox Sync - NetAlertX Inventory Tester
Author: BoneBunny
GitHub: https://github.com/BoneBunny/NetAlertX-to-NetBox-Sync
License: MIT License

Copyright (c) 2026 BoneBunny

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
"""

import argparse
import json
import requests
import ipaddress
import sys
import urllib3
import re

LANG = "en"

MSG = {
    "err_missing_block": {
        "en": "Error: The config file must contain a 'netalertx' block.",
        "de": "Fehler: Die Config-Datei muss einen 'netalertx' Block enthalten.",
        "jp": "エラー：設定ファイルには 'netalertx' ブロックが含まれている必要があります。"
    },
    "fetching": {
        "en": "=> Fetching data from NetAlertX...",
        "de": "=> Hole Daten von NetAlertX...",
        "jp": "=> NetAlertXからデータを取得中..."
    },
    "fetching_limit": {
        "en": "=> Fetching data from NetAlertX (Filtered: {0} - {1})...",
        "de": "=> Hole Daten von NetAlertX (Gefiltert: {0} - {1})...",
        "jp": "=> NetAlertXからデータを取得中（フィルター適用: {0} - {1}）..."
    },
    "err_req": {
        "en": "HTTP Request Error: {0}",
        "de": "HTTP Anfrage-Fehler: {0}",
        "jp": "HTTPリクエストエラー：{0}"
    },
    "err_graphql": {
        "en": "\n[ERROR] NetAlertX GraphQL API reported an error:",
        "de": "\n[FEHLER] NetAlertX GraphQL API meldet einen Fehler:",
        "jp": "\n[エラー] NetAlertX GraphQL APIがエラーを報告しました："
    },
    "col_name": {"en": "Name / FQDN", "de": "Name / FQDN", "jp": "名前 / FQDN"},
    "col_ip": {"en": "IP Address", "de": "IP-Adresse", "jp": "IPアドレス"},
    "col_mac": {"en": "MAC Address", "de": "MAC-Adresse", "jp": "MACアドレス"},
    "col_vendor": {"en": "Vendor", "de": "Hersteller", "jp": "ベンダー"},
    "summary": {
        "en": "Total {0} devices found.",
        "de": "Insgesamt {0} Devices gefunden.",
        "jp": "合計 {0} 個のデバイスが見つかりました。"
    },
    "summary_limit": {
        "en": "Total {0} devices found in range {1} - {2}.",
        "de": "Insgesamt {0} Devices in der Range {1} - {2} gefunden.",
        "jp": "範囲 {1} - {2} で合計 {0} 個のデバイスが見つかりました。"
    }
}

def t(key, *args):
    return MSG[key][LANG].format(*args)

def load_config(filepath):
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading config: {e}")
        sys.exit(1)

def main():
    global LANG
    parser = argparse.ArgumentParser(description="Reads and displays devices from NetAlertX.")
    parser.add_argument('--config', required=True, help="Path to config.json")
    parser.add_argument('--limit', action='store_true', help="Filter devices by the IP range specified in config.json (sync block)")
    parser.add_argument('--de', action='store_true', help="Ausgabe auf Deutsch")
    parser.add_argument('--jp', action='store_true', help="日本語で出力")
    args = parser.parse_args()

    if args.de: LANG = "de"
    elif args.jp: LANG = "jp"

    full_config = load_config(args.config)
    
    if 'netalertx' not in full_config:
        print(t("err_missing_block"))
        sys.exit(1)

    na_config = full_config['netalertx']
    sync_config = full_config.get('sync', {})

    host = na_config.get('host')
    port = na_config.get('port', 20212)
    token = na_config.get('api_token')
    ssl_verify = na_config.get('ssl_verify', True)

    start_ip_str = sync_config.get('start_ip', '10.1.1.100')
    end_ip_str = sync_config.get('end_ip', '10.1.1.199')
    
    if args.limit:
        start_ip = ipaddress.IPv4Address(start_ip_str)
        end_ip = ipaddress.IPv4Address(end_ip_str)
        print(t("fetching_limit", start_ip_str, end_ip_str))
    else:
        print(t("fetching"))

    protocol = "https" if na_config.get('use_ssl', False) else "http"
    url = f"{protocol}://{host}:{port}/graphql"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    
    # Abfrage-Payload
    payload = {"query": "{ devices { devices { devName devFQDN devLastIP devMac devVendor } } }"}

    if ssl_verify is False:
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    try:
        r = requests.post(url, headers=headers, json=payload, verify=ssl_verify, timeout=10)
        r.raise_for_status()
        r_json = r.json()
    except Exception as e:
        print(t("err_req", e))
        sys.exit(1)

    if "errors" in r_json:
        print(t("err_graphql"))
        for err in r_json["errors"]:
            if isinstance(err, dict):
                print(f" - {err.get('message', 'Unknown Error')}")
            else:
                print(f" - {err}")
        sys.exit(1)

    devices_data = r_json.get('data', {}).get('devices', {}).get('devices', [])
    valid_devices = []

    for dev in devices_data:
        ip_str = dev.get('devLastIP')
        if not ip_str: 
            continue
        
        try:
            dev_ip = ipaddress.IPv4Address(ip_str)
            
            # Wenn limit gesetzt ist, ignoriere alles außerhalb der Range
            if args.limit and not (start_ip <= dev_ip <= end_ip):
                continue

            name = dev.get('devName', 'Unbekannt').strip()
            fqdn = dev.get('devFQDN', '').strip()
            mac = dev.get('devMac', '').upper()
            
            raw_vendor = dev.get('devVendor', '')
            vendor = "Generic DHCP Device" if not raw_vendor or 'unknown' in raw_vendor.lower() else raw_vendor.strip()

            # Wir zeigen den FQDN in Klammern an, falls er existiert
            display_name = f"{name} ({fqdn})" if fqdn else name

            valid_devices.append({
                'display_name': display_name,
                'ip_str': ip_str,
                'mac': mac,
                'vendor': vendor,
                'ip_obj': dev_ip
            })
                
        except ipaddress.AddressValueError:
            pass

    # Nach IP sortieren
    valid_devices.sort(key=lambda d: d['ip_obj'])

    # Tabelle zeichnen
    print("\n" + "=" * 105)
    print(f"{t('col_name'):<35} | {t('col_ip'):<15} | {t('col_mac'):<17} | {t('col_vendor')}")
    print("-" * 105)

    for d in valid_devices:
        # Namen auf 34 Zeichen abschneiden, damit die Tabelle nicht bricht
        short_name = d['display_name'][:34]
        print(f"{short_name:<35} | {d['ip_str']:<15} | {d['mac']:<17} | {d['vendor']}")

    print("=" * 105)
    
    if args.limit:
        print(t("summary_limit", len(valid_devices), start_ip_str, end_ip_str))
    else:
        print(t("summary", len(valid_devices)))

if __name__ == "__main__":
    main()
