
# === English ===

# NetAlertX to NetBox Sync

This project synchronizes detected network devices from **NetAlertX** directly into **NetBox**, the Source of Truth for your network. It performs a **two-way sync** (Create, Update, Delete) for a specifically defined DHCP/IP range.

Licensed under the **MIT License**.

## 🚀 Features

* **Automatic Prerequisites:** Automatically creates missing Sites, Device Roles (`Generic DHCP Device`), Manufacturers, and Device Types in NetBox.
* **Dynamic Vendor Mapping:** Extracts the manufacturer (`devVendor`) from NetAlertX, creates it in NetBox if missing, and assigns a specific Device Type (`[Vendor] Generic DHCP Node`) to the device.
* **IP Filtering & Safe Delete:** Synchronizes only devices within a defined IP range. Orphaned NetBox devices are **only deleted if their IP falls within this range**. Your statically managed devices remain untouched!
* **Smart Updates:** Checks MAC addresses, IPs, and FQDNs. If an IP or FQDN changes in NetAlertX, it updates the interface in NetBox and sets the new IP as the *Primary IPv4*.
* **FQDN / DNS Name Support:** Transfers the `devFQDN` of the device into the *DNS Name* field of the IP address in NetBox.
* **Central Configuration:** All parameters, credentials, and ranges are managed via a single `config.json`.
* **Multi-Language CLI:** Console output is available in English (default), German (`--de`), and Japanese (`--jp`).

---

## 🛠️ Prerequisites

* Python 3.x
* `requests` library (`pip install requests`)
* NetAlertX API Token (Read permissions are sufficient)
* NetBox API Token (**Write** permissions required)

---

## ⚙️ Configuration (`config.json`)

Create a file named `config.json` in the root directory. Adjust the IPs, tokens, and ranges according to your network setup.

> ⚠️ **Important:** Add `config.json` to your `.gitignore` file to prevent leaking API tokens!

```json
{
    "netalertx": {
        "host": "192.168.178.200",
        "port": 20212,
        "api_token": "YOUR_NETALERTX_API_TOKEN",
        "use_ssl": false,
        "ssl_verify": false
    },
    "netbox": {
        "url": "[https://netbox.example.com](https://netbox.example.com)",
        "api_token": "YOUR_NETBOX_API_TOKEN",
        "ssl_verify": false
    },
    "sync": {
        "site_name": "Homelab",
        "subnet_prefix": "24",
        "start_ip": "192.168.178.100",
        "end_ip": "192.168.178.199"
    }
}
```

---

## 🚦 Usage

You can change the console output language for any script by appending `--de` (German) or `--jp` (Japanese).

### 1. Check Prerequisites (Run Once)
Checks and creates missing base dependencies (Site, Role, generic Manufacturer).
```bash
python3 check_netbox_prereqs.py --config config.json
```

### 2. Sync Manufacturers (Optional)
Extracts all vendors from NetAlertX and ensures they exist as Manufacturers in NetBox. *(Note: The main sync script does this automatically, but this is a handy standalone tool).*
```bash
python3 sync_manufacturers.py --config config.json
```

### 3. The Main Sync
Performs the actual synchronization between NetAlertX and NetBox (Create, Update, Delete). Can be scheduled via a cronjob.
```bash
python3 sync_to_netbox.py --config config.json
```

---

## 📂 NetBox Structure After Sync

* **Device:** Created using the NetAlertX name, linked to the detected NetAlertX Vendor.
* **Interface:** Universally named `net` and assigned the detected MAC address.
* **IPAM:** The IP is created, bound to the `net` interface, and set as the *Primary IPv4*. The `devFQDN` is saved in the *DNS Name* field.


# === Deutsch ===

# NetAlertX to NetBox Sync

Dieses Projekt synchronisiert erkannte Netzwerkgeräte aus **NetAlertX** direkt in **NetBox**, der Source of Truth für das Netzwerk. Es handelt sich um einen **Zwei-Wege-Sync** (Create, Update, Delete) für einen exakt definierten DHCP/IP-Bereich.

Lizenziert unter der **MIT Lizenz**.

## 🚀 Features

* **Automatische Voraussetzungen:** Legt fehlende Sites, Device Roles (`Generic DHCP Device`), Hersteller und Device Types in NetBox selbstständig an.
* **Dynamisches Hersteller-Mapping (Vendors):** Liest den Hersteller (`devVendor`) aus NetAlertX aus, legt diesen in NetBox an und weist dem Gerät den passenden Device Type (`[Vendor] Generic DHCP Node`) zu.
* **IP-Filterung & Safe Delete:** Synchronisiert nur Geräte innerhalb der definierten IP-Range. Karteileichen in NetBox werden **nur gelöscht, wenn ihre IP ebenfalls in diese Range fällt**. Manuell gepflegte statische Geräte bleiben absolut unberührt!
* **Intelligentes Update:** Prüft MAC-Adressen, IPs und FQDNs. Ändern sich Werte in NetAlertX, wird das Interface in NetBox aktualisiert.
* **FQDN / DNS-Name Support:** Überträgt den `devFQDN` des Geräts sauber in das Feld *DNS Name* der IP-Adresse im NetBox IPAM.
* **Zentrale Konfiguration:** Alle Parameter, Zugangsdaten und Ranges werden über eine zentrale `config.json` verwaltet.
* **Mehrsprachige CLI:** Die Konsolenausgabe ist auf Englisch (Standard), Deutsch (`--de`) und Japanisch (`--jp`) verfügbar.

---

## 🛠️ Voraussetzungen

* Python 3.x
* Bibliothek `requests` (`pip install requests`)
* Ein API-Token in NetAlertX (Leserechte genügen)
* Ein API-Token in NetBox (**Schreibrechte / Write** erforderlich)

---

## ⚙️ Konfiguration (`config.json`)

Erstelle eine `config.json` im Hauptverzeichnis. Passe IPs, Tokens und die Range entsprechend deines Netzwerks an.

> ⚠️ **Wichtig:** Füge die `config.json` unbedingt zu deiner `.gitignore` hinzu, damit keine Tokens ins Repository gepusht werden!

```json
{
    "netalertx": {
        "host": "192.168.178.200",
        "port": 20212,
        "api_token": "DEIN_NETALERTX_API_TOKEN",
        "use_ssl": false,
        "ssl_verify": false
    },
    "netbox": {
        "url": "[https://netbox.example.com](https://netbox.example.com)",
        "api_token": "DEIN_NETBOX_API_TOKEN",
        "ssl_verify": false
    },
    "sync": {
        "site_name": "Homelab",
        "subnet_prefix": "24",
        "start_ip": "192.168.178.100",
        "end_ip": "192.168.178.199"
    }
}
```

---

## 🚦 Nutzung

Du kannst die Ausgabesprache bei jedem Skript mit `--de` (Deutsch) oder `--jp` (Japanisch) ändern.

### 1. Voraussetzungen prüfen (Einmalig)
Prüft und erstellt die Grundstrukturen (Site, Role, generischer Hersteller).
```bash
python3 check_netbox_prereqs.py --config config.json --de
```

### 2. Hersteller synchronisieren (Optional)
Liest alle Hersteller aus NetAlertX und legt sie in NetBox an. *(Hinweis: Das Haupt-Skript macht das auch automatisch, dies ist eher ein praktisches Standalone-Tool).*
```bash
python3 sync_manufacturers.py --config config.json --de
```

### 3. Der Haupt-Sync
Führt den eigentlichen Abgleich zwischen NetAlertX und NetBox durch (Create, Update, Delete). Ideal für Cronjobs.
```bash
python3 sync_to_netbox.py --config config.json --de
```

---

## 📂 Struktur in NetBox nach dem Sync

* **Device:** Wird mit dem Namen aus NetAlertX angelegt und an den erkannten Hersteller (Vendor) gebunden.
* **Interface:** Bekommt pauschal den Namen `net` und die erkannte MAC-Adresse.
* **IPAM:** Die IP wird angelegt, an das Interface `net` gebunden und am Device als *Primary IPv4* gesetzt. Der `devFQDN` landet im Feld *DNS Name*.


# === Japanese ===

# NetAlertX から NetBox への同期 (NetAlertX to NetBox Sync)

このプロジェクトは、**NetAlertX** で検出されたネットワークデバイスを、ネットワークの Source of Truth である **NetBox** に直接同期します。指定された DHCP/IP 範囲に対する**双方向同期**（作成、更新、削除）を実行します。

**MIT ライセンス**の下で公開されています。

## 🚀 機能 (Features)

* **自動前提条件設定:** NetBox に不足しているサイト (Site)、デバイスロール (`Generic DHCP Device`)、メーカー、およびデバイスタイプを自動的に作成します。
* **動的ベンダーマッピング:** NetAlertX からメーカー (`devVendor`) を抽出し、NetBox に作成して、デバイスに適切なデバイスタイプ (`[Vendor] Generic DHCP Node`) を割り当てます。
* **IP フィルタリングと安全な削除:** 定義された IP 範囲内のデバイスのみを同期します。NetBox 上の孤立したデバイスは、**その IP がこの範囲内にある場合のみ削除されます**。静的に管理されているデバイスは影響を受けません！
* **スマートアップデート:** MAC アドレス、IP、および FQDN をチェックします。NetAlertX で値が変更された場合、NetBox のインターフェースと IP 情報を自動的に更新します。
* **FQDN / DNS 名のサポート:** デバイスの `devFQDN` を NetBox の IP アドレスの *DNS Name* フィールドに転送します。
* **一元化された設定:** すべてのパラメータ、認証情報、および IP 範囲は、単一の `config.json` ファイルで管理されます。
* **多言語 CLI:** コンソールの出力は、英語（デフォルト）、ドイツ語 (`--de`)、および日本語 (`--jp`) に対応しています。

---

## 🛠️ 前提条件 (Prerequisites)

* Python 3.x
* `requests` ライブラリ (`pip install requests`)
* NetAlertX の API トークン (読み取り権限で十分です)
* NetBox の API トークン (**書き込み (Write)** 権限が必要です)

---

## ⚙️ 設定 (Configuration: `config.json`)

ルートディレクトリに `config.json` という名前のファイルを作成します。ネットワーク環境に合わせて、IP、トークン、IP 範囲を調整してください。

> ⚠️ **重要:** API トークンを誤ってリポジトリにプッシュしないように、必ず `config.json` を `.gitignore` ファイルに追加してください！

```json
{
    "netalertx": {
        "host": "192.168.178.200",
        "port": 20212,
        "api_token": "YOUR_NETALERTX_API_TOKEN",
        "use_ssl": false,
        "ssl_verify": false
    },
    "netbox": {
        "url": "[https://netbox.example.com](https://netbox.example.com)",
        "api_token": "YOUR_NETBOX_API_TOKEN",
        "ssl_verify": false
    },
    "sync": {
        "site_name": "Homelab",
        "subnet_prefix": "24",
        "start_ip": "192.168.178.100",
        "end_ip": "192.168.178.199"
    }
}
```

---

## 🚦 使用方法 (Usage)

コマンドに `--de`（ドイツ語）または `--jp`（日本語）を追加することで、出力言語を変更できます。

### 1. 前提条件の確認 (初回のみ実行)
NetBox に基本構造（サイト、ロール、一般的なメーカー）が存在することを確認・作成します。
```bash
python3 check_netbox_prereqs.py --config config.json --jp
```

### 2. メーカーの同期 (オプション)
NetAlertX からすべてのベンダーを抽出し、NetBox にメーカーとして存在することを確認します。（注: メインの同期スクリプトもこれを自動的に実行しますが、これは便利なスタンドアロンツールです）。
```bash
python3 sync_manufacturers.py --config config.json --jp
```

### 3. メイン同期スクリプト
NetAlertX と NetBox の間で実際の同期を実行します（作成、更新、削除）。Cronjob でのスケジュール実行に最適です。
```bash
python3 sync_to_netbox.py --config config.json --jp
```

---

## 📂 同期後の NetBox の構造

* **デバイス (Device):** NetAlertX の名前を使用して作成され、検出されたベンダーにリンクされます。
* **インターフェース (Interface):** 共通して `net` という名前が付けられ、MAC アドレスが割り当てられます。
* **IPAM:** IP が作成され、`net` インターフェースにバインドされ、*Primary IPv4* として設定されます。`devFQDN` は *DNS Name* フィールドに保存されます。