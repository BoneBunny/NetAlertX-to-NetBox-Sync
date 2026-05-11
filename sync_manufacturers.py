#!/usr/bin/env python3
"""
NetAlertX to NetBox Sync - Manufacturer/Vendor Synchronizer
Author: Bonebunny
GitHub: https://github.com/BoneBunny/NetAlertX-to-NetBox-Sync
License: MIT License

Copyright (c) 2026 Bonebunny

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
import sys
import urllib3
import re

LANG = "en"

MSG = {
    "fetching_na": {
        "en": "=> Fetching devices from NetAlertX...",
        "de": "=> Lade Geräte aus NetAlertX...",
        "jp": "=> NetAlertXからデバイスを取得中..."
    },
    "extracting": {
        "en": "=> Extracting and sorting unique vendors...",
        "de": "=> Extrahiere und sortiere einzigartige Hersteller...",
        "jp": "=> 固有のベンダーを抽出して並べ替え中..."
    },
    "fetching_nb": {
        "en": "=> Fetching existing manufacturers from NetBox...",
        "de": "=> Lade existierende Hersteller aus NetBox...",
        "jp": "=> NetBoxから既存のメーカーを取得中..."
    },
    "creating_mfg": {
        "en": "   [ADD] Creating missing manufacturer: '{0}'...",
        "de": "   [ADD] Lege fehlenden Hersteller an: '{0}'...",
        "jp": "   [追加] 不足しているメーカーを作成中: '{0}'..."
    },
    "done": {
        "en": "\n=> Vendor synchronization completed!",
        "de": "\n=> Hersteller-Synchronisation abgeschlossen!",
        "jp": "\n=> ベンダーの同期が完了しました！"
    }
}

def t(key, *args):
    return MSG[key][LANG].format(*args)

def slugify(text):
    """Erzeugt einen URL-freundlichen String (Slug)."""
    slug = re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')
    return slug[:50] if slug else "unknown-vendor"

def load_config(filepath):
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading config: {e}")
        sys.exit(1)

def main():
    global LANG
    parser = argparse.ArgumentParser(description="NetAlertX Vendors to NetBox Manufacturers")
    parser.add_argument('--config', required=True, help="Path to config.json")
    parser.add_argument('--de', action='store_true', help="Ausgabe auf Deutsch")
    parser.add_argument('--jp', action='store_true', help="日本語で出力")
    args = parser.parse_args()

    if args.de: LANG = "de"
    elif args.jp: LANG = "jp"

    config = load_config(args.config)
    na_conf = config.get('netalertx', {})
    nb_conf = config.get('netbox', {})

    if not na_conf or not nb_conf:
        print("Config error: 'netalertx' and 'netbox' blocks required.")
        sys.exit(1)

    ssl_verify_na = na_conf.get('ssl_verify', True)
    ssl_verify_nb = nb_conf.get('ssl_verify', True)
    
    if not ssl_verify_na or not ssl_verify_nb:
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    # 1. Fetch from NetAlertX
    print(t("fetching_na"))
    host = na_conf.get('host')
    port = na_conf.get('port', 20212)
    protocol = "https" if na_conf.get('use_ssl', False) else "http"
    url_na = f"{protocol}://{host}:{port}/graphql"
    headers_na = {"Authorization": f"Bearer {na_conf.get('api_token')}", "Content-Type": "application/json"}
    payload = {"query": "{ devices { devices { devVendor } } }"}

    try:
        r_na = requests.post(url_na, headers=headers_na, json=payload, verify=ssl_verify_na)
        r_na.raise_for_status()
        na_data = r_na.json().get('data', {}).get('devices', {}).get('devices', [])
    except Exception as e:
        print(f"NetAlertX Error: {e}")
        sys.exit(1)

    # 2. Extract and sanitize vendors
    print(t("extracting"))
    unique_vendors = set()
    for dev in na_data:
        v = dev.get('devVendor', '')
        if not v or 'unknown' in v.lower():
            unique_vendors.add("Generic DHCP Device")
        else:
            unique_vendors.add(v.strip())
            
    # Wir fügen den Fallback zur Sicherheit immer hinzu
    unique_vendors.add("Generic DHCP Device")
    sorted_vendors = sorted(list(unique_vendors))

    # 3. Fetch from NetBox
    print(t("fetching_nb"))
    base_url = nb_conf.get('url', '').rstrip('/')
    headers_nb = {"Authorization": f"Token {nb_conf.get('api_token')}", "Content-Type": "application/json", "Accept": "application/json"}
    
    nb_mfg = []
    url_nb = f"{base_url}/api/dcim/manufacturers/?limit=0"
    try:
        r_nb = requests.get(url_nb, headers=headers_nb, verify=ssl_verify_nb)
        r_nb.raise_for_status()
        nb_mfg = {m['name']: m['id'] for m in r_nb.json().get('results', [])}
    except Exception as e:
        print(f"NetBox Error: {e}")
        sys.exit(1)

    # 4. Create missing
    for vendor in sorted_vendors:
        if vendor not in nb_mfg:
            print(t("creating_mfg", vendor))
            payload = {"name": vendor, "slug": slugify(vendor)}
            requests.post(f"{base_url}/api/dcim/manufacturers/", headers=headers_nb, json=payload, verify=ssl_verify_nb)

    print(t("done"))

if __name__ == "__main__":
    main()
