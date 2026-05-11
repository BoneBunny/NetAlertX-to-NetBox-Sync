#!/usr/bin/env python3
"""
NetAlertX to NetBox Sync - Main Synchronizer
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
import ipaddress
import sys
import urllib3
import re

LANG = "en"

MSG = {
    "fetching_na": {"en": "=> Fetching data from NetAlertX...", "de": "=> Hole Daten von NetAlertX...", "jp": "=> NetAlertXからデータを取得中..."},
    "prep_vendors": {"en": "=> Syncing Manufacturers and Device Types...", "de": "=> Synchronisiere Hersteller und Geräte-Typen...", "jp": "=> メーカーとデバイスタイプを同期中..."},
    "read_nb": {"en": "=> Reading current inventory from NetBox...", "de": "=> Lese aktuellen Bestand aus NetBox...", "jp": "=> NetBoxから現在のインベントリを読み込んでいます..."},
    "start_sync": {"en": "\n=> Starting Synchronization...", "de": "\n=> Starte Synchronisation...", "jp": "\n=> 同期を開始します..."},
    "act_del": {"en": "   [DELETE] Deleting '{0}' (Orphaned DHCP device)...", "de": "   [DELETE] Lösche '{0}' (Verwaistes DHCP Gerät)...", "jp": "   [削除] '{0}' を削除しています (孤立)..."},
    "act_add": {"en": "   [ADD]    Creating '{0}' (Vendor: {1})...", "de": "   [ADD]    Lege '{0}' an (Hersteller: {1})...", "jp": "   [追加]   '{0}' を作成中 (ベンダー: {1})..."},
    "act_upd": {"en": "   [UPDATE] '{0}' has been updated.", "de": "   [UPDATE] '{0}' wurde aktualisiert.", "jp": "   [更新]   '{0}' が更新されました。"},
    "act_skip": {"en": "   [SKIP]   '{0}' is up to date.", "de": "   [SKIP]   '{0}' ist aktuell.", "jp": "   [スキップ] '{0}' は最新です。"},
    "sync_done": {"en": "\n=> Synchronization successfully completed!", "de": "\n=> Synchronisation erfolgreich abgeschlossen!", "jp": "\n=> 同期が正常に完了しました！"},
    "abort_empty": {"en": "Abort: No devices found in NetAlertX for the configured range.", "de": "Abbruch: Keine Geräte in NetAlertX in der konfigurierten Range gefunden.", "jp": "中止：設定された範囲内にNetAlertXデバイスが見つかりません。"},
    "found_devices": {"en": "   Found {0} relevant devices in NetAlertX.", "de": "   {0} relevante Devices in NetAlertX gefunden.", "jp": "   NetAlertXで {0} 個の関連デバイスが見つかりました。"}
}

def t(key, *args):
    return MSG[key][LANG].format(*args)

def slugify(text):
    slug = re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')
    return slug[:100] if slug else "unknown"

def load_config(filepath):
    try:
        with open(filepath, 'r') as f: return json.load(f)
    except Exception: sys.exit(1)

def get_netbox_core_ids(base_url, headers, ssl_verify, site_name):
    res = requests.get(f"{base_url}/api/dcim/sites/", headers=headers, params={"name": site_name}, verify=ssl_verify).json()
    if not res.get('results'): sys.exit(f"Error: Site '{site_name}' missing in NetBox.")
    site_id = res['results'][0]['id']

    res = requests.get(f"{base_url}/api/dcim/device-roles/", headers=headers, params={"name": "Generic DHCP Device"}, verify=ssl_verify).json()
    if not res.get('results'): sys.exit("Error: Role 'Generic DHCP Device' missing.")
    role_id = res['results'][0]['id']

    return site_id, role_id

def ensure_vendors_and_device_types(base_url, headers, ssl_verify, unique_vendors):
    print(t("prep_vendors"))
    
    # Vorhandene Hersteller abrufen
    mfg_results = requests.get(f"{base_url}/api/dcim/manufacturers/?limit=0", headers=headers, verify=ssl_verify).json().get('results', [])
    # Mapping sowohl auf Name als auch auf Slug aufbauen, um Schreibweisen-Probleme abzufangen
    mfg_map = {m['name']: m['id'] for m in mfg_results}
    mfg_slug_map = {m['slug']: m['id'] for m in mfg_results}

    # Vorhandene Device Types abrufen
    dt_results = requests.get(f"{base_url}/api/dcim/device-types/?limit=0", headers=headers, verify=ssl_verify).json().get('results', [])
    dt_map = {dt['manufacturer']['id']: dt['id'] for dt in dt_results if dt['model'] == "Generic DHCP Node"}

    vendor_to_dt = {}
    
    for vendor in unique_vendors:
        vendor_slug = slugify(vendor)
        mfg_id = None
        
        # 1. Hersteller zuweisen oder anlegen
        if vendor in mfg_map:
            mfg_id = mfg_map[vendor]
        elif vendor_slug in mfg_slug_map:
            mfg_id = mfg_slug_map[vendor_slug]
        else:
            r = requests.post(f"{base_url}/api/dcim/manufacturers/", headers=headers, json={"name": vendor, "slug": vendor_slug}, verify=ssl_verify)
            if r.status_code == 201:
                mfg_id = r.json()['id']
                mfg_map[vendor] = mfg_id
                mfg_slug_map[vendor_slug] = mfg_id
            else:
                print(f"\n[FEHLER] NetBox API hat den Hersteller '{vendor}' abgelehnt: {r.text}")
                sys.exit(1)

        # 2. Device Type zuweisen oder anlegen
        if mfg_id not in dt_map:
            dt_slug = slugify(f"{vendor}-generic-dhcp-node")
            r = requests.post(f"{base_url}/api/dcim/device-types/", headers=headers, json={"model": "Generic DHCP Node", "slug": dt_slug, "manufacturer": mfg_id}, verify=ssl_verify)
            if r.status_code == 201:
                dt_map[mfg_id] = r.json()['id']
            else:
                print(f"\n[FEHLER] NetBox API hat den Device-Type für '{vendor}' abgelehnt: {r.text}")
                sys.exit(1)

        vendor_to_dt[vendor] = dt_map[mfg_id]

    return vendor_to_dt

def get_netalertx_devices(na_config, sync_config):
    host = na_config.get('host')
    port = na_config.get('port', 20212)
    token = na_config.get('api_token')
    ssl_verify = na_config.get('ssl_verify', True)
    start_ip = ipaddress.IPv4Address(sync_config.get('start_ip', '10.1.1.100'))
    end_ip = ipaddress.IPv4Address(sync_config.get('end_ip', '10.1.1.199'))

    url = f"{'https' if na_config.get('use_ssl', False) else 'http'}://{host}:{port}/graphql"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    
    payload = {"query": "{ devices { devices { devName devFQDN devLastIP devMac devVendor } } }"}

    print(t("fetching_na"))
    try:
        r = requests.post(url, headers=headers, json=payload, verify=ssl_verify, timeout=10)
        r.raise_for_status()
        r_json = r.json()
    except Exception as e:
        print(f"HTTP Request Error: {e}")
        sys.exit(1)

    if "errors" in r_json:
        print(f"\n[FEHLER] NetAlertX GraphQL API meldet einen Fehler:")
        for err in r_json["errors"]:
            if isinstance(err, dict):
                print(f" - {err.get('message', 'Unbekannter Fehler')}")
            else:
                print(f" - {err}")
        sys.exit(1)

    valid_devices = {}
    unique_vendors = set()

    for dev in r_json.get('data', {}).get('devices', {}).get('devices', []):
        ip_str = dev.get('devLastIP')
        if not ip_str: continue
        try:
            dev_ip = ipaddress.IPv4Address(ip_str)
            if start_ip <= dev_ip <= end_ip:
                
                name = dev.get('devName', 'Unbekannt').strip()
                
                fqdn = dev.get('devFQDN', '').strip()
                fqdn = re.sub(r'[^a-zA-Z0-9\.\-]', '', fqdn)
                
                raw_vendor = dev.get('devVendor', '')
                if not raw_vendor or 'unknown' in raw_vendor.lower():
                    vendor = "Generic DHCP Device"
                else:
                    vendor = raw_vendor.strip()
                
                unique_vendors.add(vendor)

                valid_devices[name] = {
                    'name': name, 'ip': ip_str, 'mac': dev.get('devMac', '').upper(), 
                    'fqdn': fqdn, 'vendor': vendor
                }
        except ipaddress.AddressValueError:
            pass

    print(t("found_devices", len(valid_devices)))
    return valid_devices, sorted(list(unique_vendors))

def assign_ip_and_set_primary(base_url, headers, ssl_verify, dev_id, intf_id, ip_cidr, fqdn):
    search = requests.get(f"{base_url}/api/ipam/ip-addresses/", headers=headers, params={"address": ip_cidr}, verify=ssl_verify).json()
    ip_payload = {"address": ip_cidr, "assigned_object_type": "dcim.interface", "assigned_object_id": intf_id, "dns_name": fqdn}
    
    if search.get('count', 0) > 0:
        ip_id = search['results'][0]['id']
        requests.patch(f"{base_url}/api/ipam/ip-addresses/{ip_id}/", headers=headers, json=ip_payload, verify=ssl_verify)
    else:
        ip_id = requests.post(f"{base_url}/api/ipam/ip-addresses/", headers=headers, json=ip_payload, verify=ssl_verify).json()['id']
    requests.patch(f"{base_url}/api/dcim/devices/{dev_id}/", headers=headers, json={"primary_ip4": ip_id}, verify=ssl_verify)

def sync_to_netbox(na_devices, unique_vendors, nb_config, sync_config):
    base_url = nb_config.get('url', '').rstrip('/')
    headers = {"Authorization": f"Token {nb_config.get('api_token')}", "Content-Type": "application/json", "Accept": "application/json"}
    ssl_verify = nb_config.get('ssl_verify', True)
    subnet_prefix = str(sync_config.get('subnet_prefix', '24'))
    
    start_ip = ipaddress.IPv4Address(sync_config.get('start_ip', '10.1.1.100'))
    end_ip = ipaddress.IPv4Address(sync_config.get('end_ip', '10.1.1.199'))

    if ssl_verify is False: urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    site_id, role_id = get_netbox_core_ids(base_url, headers, ssl_verify, sync_config.get('site_name', 'Homelab'))
    vendor_dt_map = ensure_vendors_and_device_types(base_url, headers, ssl_verify, unique_vendors)

    print(t("read_nb"))
    nb_devices = {dev['name']: dev for dev in requests.get(f"{base_url}/api/dcim/devices/", headers=headers, params={"role_id": role_id, "site_id": site_id, "limit": 0}, verify=ssl_verify).json().get('results', [])}

    print(t("start_sync"))
    
    for name, nb_dev in nb_devices.items():
        if name not in na_devices:
            prim_ip = nb_dev.get('primary_ip4')
            if not prim_ip or not prim_ip.get('address'): continue
            try:
                if not (start_ip <= ipaddress.IPv4Address(prim_ip['address'].split('/')[0]) <= end_ip): continue
            except ipaddress.AddressValueError: continue

            dev_id = nb_dev['id']
            print(t("act_del", name))
            for ip_obj in requests.get(f"{base_url}/api/ipam/ip-addresses/", headers=headers, params={"device_id": dev_id}, verify=ssl_verify).json().get('results', []):
                requests.delete(f"{base_url}/api/ipam/ip-addresses/{ip_obj['id']}/", headers=headers, verify=ssl_verify)
            requests.delete(f"{base_url}/api/dcim/devices/{dev_id}/", headers=headers, verify=ssl_verify)

    for name, na_dev in na_devices.items():
        ip, mac, fqdn, vendor = na_dev['ip'], na_dev['mac'], na_dev['fqdn'], na_dev['vendor']
        dt_id = vendor_dt_map[vendor]
        target_ip = f"{ip}/{subnet_prefix}"
        mac_valid = bool(mac and len(mac) == 17)

        if name not in nb_devices:
            print(t("act_add", name, vendor))
            r_dev = requests.post(f"{base_url}/api/dcim/devices/", headers=headers, json={"name": name, "device_type": dt_id, "role": role_id, "site": site_id, "status": "active"}, verify=ssl_verify)
            if r_dev.status_code != 201: continue
            dev_id = r_dev.json()['id']
            
            intf_payload = {"device": dev_id, "name": "net", "type": "other"}
            if mac_valid: intf_payload["mac_address"] = mac
            r_intf = requests.post(f"{base_url}/api/dcim/interfaces/", headers=headers, json=intf_payload, verify=ssl_verify)
            if r_intf.status_code == 201:
                assign_ip_and_set_primary(base_url, headers, ssl_verify, dev_id, r_intf.json()['id'], target_ip, fqdn)
        else:
            nb_dev = nb_devices[name]
            dev_id = nb_dev['id']
            changes_made = False
            
            if nb_dev['device_type']['id'] != dt_id:
                requests.patch(f"{base_url}/api/dcim/devices/{dev_id}/", headers=headers, json={"device_type": dt_id}, verify=ssl_verify)
                changes_made = True

            intfs = requests.get(f"{base_url}/api/dcim/interfaces/", headers=headers, params={"device_id": dev_id}, verify=ssl_verify).json().get('results', [])
            net_intf = next((i for i in intfs if i['name'] == 'net'), None)

            if not net_intf:
                intf_payload = {"device": dev_id, "name": "net", "type": "other"}
                if mac_valid: intf_payload["mac_address"] = mac
                intf_id = requests.post(f"{base_url}/api/dcim/interfaces/", headers=headers, json=intf_payload, verify=ssl_verify).json().get('id')
                changes_made = True
            else:
                intf_id = net_intf['id']
                if mac_valid and net_intf.get('mac_address') != mac:
                    requests.patch(f"{base_url}/api/dcim/interfaces/{intf_id}/", headers=headers, json={"mac_address": mac}, verify=ssl_verify)
                    changes_made = True

            current_primary = nb_dev.get('primary_ip4')
            needs_ip_update = False
            
            if not current_primary:
                needs_ip_update = True
            else:
                if current_primary.get('address') != target_ip:
                    needs_ip_update = True
                elif current_primary.get('dns_name', '') != fqdn:
                    needs_ip_update = True

            if intf_id and needs_ip_update:
                for old_ip in requests.get(f"{base_url}/api/ipam/ip-addresses/", headers=headers, params={"device_id": dev_id}, verify=ssl_verify).json().get('results', []):
                    if old_ip['address'] != target_ip:
                        requests.delete(f"{base_url}/api/ipam/ip-addresses/{old_ip['id']}/", headers=headers, verify=ssl_verify)
                
                assign_ip_and_set_primary(base_url, headers, ssl_verify, dev_id, intf_id, target_ip, fqdn)
                changes_made = True

            if changes_made: print(t("act_upd", name))
            else: print(t("act_skip", name))

    print(t("sync_done"))

def main():
    global LANG
    parser = argparse.ArgumentParser(description="NetAlertX to NetBox Sync")
    parser.add_argument('--config', required=True, help="Path to config.json")
    parser.add_argument('--de', action='store_true', help="Ausgabe auf Deutsch")
    parser.add_argument('--jp', action='store_true', help="日本語で出力")
    args = parser.parse_args()

    if args.de: LANG = "de"
    elif args.jp: LANG = "jp"

    full_config = load_config(args.config)
    sync_config = full_config.get('sync', {})

    na_devices, unique_vendors = get_netalertx_devices(full_config.get('netalertx',{}), sync_config)
    
    if not na_devices: 
        print(t("abort_empty"))
        sys.exit(0)

    sync_to_netbox(na_devices, unique_vendors, full_config.get('netbox',{}), sync_config)

if __name__ == "__main__":
    main()
