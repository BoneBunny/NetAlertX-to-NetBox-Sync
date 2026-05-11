import json
import urllib.request
import ssl

# 1. Config laden (Stelle sicher, dass die config.json im selben Ordner liegt)
with open('config.json', 'r') as f:
    config = json.load(f)

nx = config['netalertx']
protocol = "https" if nx.get('use_ssl') else "http"
base_url = f"{protocol}://{nx['host']}:{nx['port']}"

# 2. Endpoint definieren
# Nutze "new" für ein Template aller Felder oder eine echte MAC-Adresse
endpoint = f"{base_url}/device/new"

# 3. Request mit Auth-Header bauen
req = urllib.request.Request(endpoint)
req.add_header("Authorization", f"Bearer {nx['api_token']}")

# SSL Context anpassen, basierend auf deiner 'ssl_verify' Einstellung
ctx = ssl.create_default_context()
if not nx.get('ssl_verify', True):
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

# 4. API abfragen und formatiert ausgeben
try:
    with urllib.request.urlopen(req, context=ctx) as response:
        data = json.loads(response.read().decode('utf-8'))
        # Gibt das JSON übersichtlich (mit Einrückungen) im Terminal aus
        print(json.dumps(data, indent=4))
except urllib.error.HTTPError as e:
    print(f"HTTP Fehler: {e.code} - {e.reason}")
except Exception as e:
    print(f"Fehler bei der API-Abfrage: {e}")
