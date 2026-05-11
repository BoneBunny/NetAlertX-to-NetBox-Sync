#!/usr/bin/env python3
"""
NetAlertX to NetBox Sync - Prerequisites Checker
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
import sys
import urllib3

LANG = "en"

MSG = {
    "file_not_found": {
        "en": "Error: File '{0}' not found.",
        "de": "Fehler: Die Datei '{0}' wurde nicht gefunden.",
        "jp": "エラー：ファイル '{0}' が見つかりません。"
    },
    "invalid_json": {
        "en": "Error: File '{0}' is not valid JSON.",
        "de": "Fehler: Die Datei '{0}' ist kein gültiges JSON.",
        "jp": "エラー：ファイル '{0}' は有効なJSONではありません。"
    },
    "err_api_unreachable": {
        "en": "[ERROR] Cannot reach NetBox API ({0}): {1}",
        "de": "[FEHLER] Kann NetBox API nicht erreichen ({0}): {1}",
        "jp": "[エラー] NetBox APIに到達できません ({0}): {1}"
    },
    "ok_exists": {
        "en": "[OK] {0}: '{1}' already exists (ID: {2}).",
        "de": "[OK] {0}: '{1}' existiert bereits (ID: {2}).",
        "jp": "[OK] {0}: '{1}' はすでに存在します (ID: {2})。"
    },
    "info_creating": {
        "en": "[INFO] {0}: '{1}' not found. Creating...",
        "de": "[INFO] {0}: '{1}' nicht gefunden. Lege es an...",
        "jp": "[情報] {0}: '{1}' が見つかりません。作成中..."
    },
    "success_created": {
        "en": "  -> [SUCCESS] Successfully created (ID: {0}).",
        "de": "  -> [ERFOLG] Erfolgreich angelegt (ID: {0}).",
        "jp": "  -> [成功] 正常に作成されました (ID: {0})。"
    },
    "err_create": {
        "en": "  -> [ERROR] Could not create object.",
        "de": "  -> [FEHLER] Konnte Objekt nicht anlegen.",
        "jp": "  -> [エラー] オブジェクトを作成できませんでした。"
    },
    "err_status": {
        "en": "  -> Status Code: {0}, Response: {1}",
        "de": "  -> Status Code: {0}, Antwort: {1}",
        "jp": "  -> ステータスコード: {0}, 応答: {1}"
    },
    "err_post": {
        "en": "[ERROR] POST request failed: {0}",
        "de": "[FEHLER] POST Request fehlgeschlagen: {0}",
        "jp": "[エラー] POSTリクエストが失敗しました: {0}"
    },
    "err_missing_block": {
        "en": "Error: The config file must contain a 'netbox' block.",
        "de": "Fehler: Die Config-Datei muss einen 'netbox' Block enthalten.",
        "jp": "エラー：設定ファイルには 'netbox' ブロックが含まれている必要があります。"
    },
    "err_missing_creds": {
        "en": "Error: 'url' and 'api_token' must be present in the NetBox config.",
        "de": "Fehler: 'url' und 'api_token' müssen in der NetBox Config vorhanden sein.",
        "jp": "エラー：NetBox設定には 'url' と 'api_token' が存在する必要があります。"
    },
    "start_check": {
        "en": "--- Starting NetBox Prerequisites Check ---",
        "de": "--- Starte NetBox Voraussetzungs-Check ---",
        "jp": "--- NetBoxの前提条件チェックを開始します ---"
    },
    "all_ready": {
        "en": "ALL READY! NetBox is now prepared for sync.",
        "de": "ALLES BEREIT! Die NetBox ist nun für den Sync vorbereitet.",
        "jp": "すべて準備完了！ NetBoxの同期準備が整いました。"
    },
    "ids_used": {
        "en": "The found IDs will be used automatically by the sync script.",
        "de": "Die gefundenen IDs werden vom Sync-Skript automatisch genutzt.",
        "jp": "見つかったIDは同期スクリプトによって自動的に使用されます。"
    }
}

def t(key, *args):
    return MSG[key][LANG].format(*args)

def load_config(filepath):
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(t("file_not_found", filepath))
        sys.exit(1)
    except json.JSONDecodeError:
        print(t("invalid_json", filepath))
        sys.exit(1)

def check_or_create_netbox_obj(api_url, headers, endpoint, search_param, search_value, payload, verify):
    search_url = f"{api_url}{endpoint}"
    clean_ep = endpoint.strip('/')
    
    try:
        response = requests.get(search_url, headers=headers, params={search_param: search_value}, verify=verify, timeout=10)
        response.raise_for_status()
        results = response.json().get('results', [])
    except requests.exceptions.RequestException as e:
        print(t("err_api_unreachable", clean_ep, e))
        sys.exit(1)

    if results:
        obj_id = results[0]['id']
        print(t("ok_exists", clean_ep, search_value, obj_id))
        return obj_id

    print(t("info_creating", clean_ep, search_value))
    
    try:
        post_response = requests.post(search_url, headers=headers, json=payload, verify=verify, timeout=10)
        if post_response.status_code == 201:
            new_id = post_response.json().get('id')
            print(t("success_created", new_id))
            return new_id
        else:
            print(t("err_create"))
            print(t("err_status", post_response.status_code, post_response.text))
            sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(t("err_post", e))
        sys.exit(1)

def main():
    global LANG
    parser = argparse.ArgumentParser(description="Checks and creates NetBox prerequisites.")
    parser.add_argument('--config', required=True, help="Path to the config.json")
    parser.add_argument('--de', action='store_true', help="Ausgabe auf Deutsch")
    parser.add_argument('--jp', action='store_true', help="日本語で出力")
    args = parser.parse_args()

    if args.de: LANG = "de"
    elif args.jp: LANG = "jp"

    full_config = load_config(args.config)
    if 'netbox' not in full_config:
        print(t("err_missing_block"))
        sys.exit(1)

    nb_config = full_config['netbox']
    sync_config = full_config.get('sync', {})
    base_url = nb_config.get('url', '').rstrip('/')
    token = nb_config.get('api_token')
    ssl_verify = nb_config.get('ssl_verify', True)
    
    site_name = sync_config.get('site_name', 'Homelab')
    site_slug = site_name.lower().replace(' ', '-')

    if not all([base_url, token]):
        print(t("err_missing_creds"))
        sys.exit(1)

    if ssl_verify is False: urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    headers = {"Authorization": f"Token {token}", "Content-Type": "application/json", "Accept": "application/json"}

    print(t("start_check"))
    check_or_create_netbox_obj(base_url, headers, "/api/dcim/sites/", "name", site_name, {"name": site_name, "slug": site_slug}, ssl_verify)
    check_or_create_netbox_obj(base_url, headers, "/api/dcim/device-roles/", "name", "Generic DHCP Device", {"name": "Generic DHCP Device", "slug": "generic-dhcp-device", "color": "9e9e9e"}, ssl_verify)
    mfg_id = check_or_create_netbox_obj(base_url, headers, "/api/dcim/manufacturers/", "slug", "generic-dhcp", {"name": "Generic DHCP", "slug": "generic-dhcp"}, ssl_verify)
    check_or_create_netbox_obj(base_url, headers, "/api/dcim/device-types/", "model", "Generic DHCP Node", {"model": "Generic DHCP Node", "slug": "generic-dhcp-node", "manufacturer": mfg_id}, ssl_verify)

    print("-" * 42)
    print(t("all_ready"))
    print(t("ids_used"))

if __name__ == "__main__":
    main()
