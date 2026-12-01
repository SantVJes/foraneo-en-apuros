"""Importa el esquema cartwise de Supabase al Postgres local.

Pon SUPABASE_DB_URL en .env.prod con la URL de "Session pooler" de Supabase,
por ejemplo:
postgresql://cartwise_app.<ref>:<clave>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require
"""
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

BASE = Path(__file__).resolve().parent
ENV = BASE / ".env.prod"
DUMP = BASE / "respaldos" / "supabase-cartwise.dump"
RED = BASE / "respaldos"


def leer_env():
    out = {}
    for linea in ENV.read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.strip().startswith("#"):
            k, v = linea.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


env = leer_env()
url = env.get("SUPABASE_DB_URL", "")
if not url:
    sys.exit("Falta SUPABASE_DB_URL en .env.prod")

u = urlparse(url)
if not u.hostname or not u.username:
    sys.exit("SUPABASE_DB_URL no válida")

password = unquote(u.password or "")
host, port = u.hostname, str(u.port or 5432)
user = unquote(u.username)
dbname = u.path.lstrip("/") or "postgres"

RED.mkdir(exist_ok=True)
DUMP.unlink(missing_ok=True)

print("Exportando esquema cartwise desde Supabase...")
dump = [
    "docker", "run", "--rm", "--network", "foraneo-en-apuros_default",
    "-v", f"{RED}:/respaldos",
    "-e", f"PGPASSWORD={password}",
    "postgres:17-alpine", "pg_dump",
    "-h", host, "-p", port, "-U", user, "-d", dbname,
    "-n", "cartwise", "--no-owner", "--no-privileges", "--no-tablespaces",
    "-Fc", "-f", "/respaldos/supabase-cartwise.dump",
]
r = subprocess.run(dump)
if r.returncode or not DUMP.exists():
    sys.exit("Falló pg_dump. Revisa la URL, el puerto y que el rol vea el esquema cartwise.")

print(f"Dump: {DUMP.stat().st_size} bytes. Restaurando en foraneo-db...")
restore = [
    "docker", "exec", "-i", "-e", f"PGPASSWORD={env.get('POSTGRES_PASSWORD','')}",
    "foraneo-db", "pg_restore", "--clean", "--if-exists",
    "--no-owner", "--no-privileges", "-U", "cartwise", "-d", "cartwise",
]
with DUMP.open("rb") as f:
    r = subprocess.run(restore, stdin=f)
sys.exit(r.returncode)
