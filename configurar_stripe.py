"""Crea el webhook de Stripe apuntando a la URL actual del tunel y guarda su secreto."""
import base64
import json
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
ENV = BASE / ".env.prod"
URL_FILE = BASE / "api_url.txt"


def leer_env():
    out = {}
    for linea in ENV.read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.strip().startswith("#"):
            k, v = linea.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


env = leer_env()
clave = env.get("STRIPE_SECRET_KEY", "")
if not clave.startswith("sk_test_") and not clave.startswith("sk_live_"):
    sys.exit("Pon STRIPE_SECRET_KEY (sk_test_...) en .env.prod")
if not env.get("STRIPE_PRECIO_MENSUAL") or not env.get("STRIPE_PRECIO_ANUAL"):
    sys.exit("Pon STRIPE_PRECIO_MENSUAL y STRIPE_PRECIO_ANUAL en .env.prod")
if not URL_FILE.exists():
    sys.exit("Falta api_url.txt; corre url_api.ps1 primero")
url_api = URL_FILE.read_text(encoding="utf-8-sig").strip()

datos = urllib.parse.urlencode([
    ("url", url_api + "/api/pro/webhook/"),
    ("description", "Foraneo en apuros - API local"),
    ("enabled_events[]", "checkout.session.completed"),
    ("enabled_events[]", "checkout.session.async_payment_succeeded"),
    ("enabled_events[]", "invoice.paid"),
]).encode()
auth = base64.b64encode(clave.encode()).decode()
req = urllib.request.Request(
    "https://api.stripe.com/v1/webhook_endpoints", data=datos,
    headers={"Authorization": "Basic " + auth, "Content-Type": "application/x-www-form-urlencoded"},
)
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        resp = json.loads(r.read().decode())
except urllib.error.HTTPError as e:
    sys.exit("Stripe rechazo la peticion: " + e.read().decode()[:500])

secreto = resp.get("secret", "")
if not secreto:
    sys.exit("Stripe no devolvio el secreto del webhook")

lineas = ENV.read_text(encoding="utf-8").splitlines()
salida = []
encontrado = False
for linea in lineas:
    if linea.startswith("STRIPE_WEBHOOK_SECRET="):
        salida.append("STRIPE_WEBHOOK_SECRET=" + secreto)
        encontrado = True
    else:
        salida.append(linea)
if not encontrado:
    salida.append("STRIPE_WEBHOOK_SECRET=" + secreto)
ENV.write_text("\n".join(salida) + "\n", encoding="utf-8")

print("Webhook creado:", resp.get("id"), url_api + "/api/pro/webhook/")
print("Secreto guardado en .env.prod. Reiniciando API...")
subprocess.run([
    "docker", "compose", "-f", "docker-compose.local.yml", "--env-file", ".env.prod",
    "up", "-d", "--force-recreate", "api",
], cwd=BASE)
