#!/usr/bin/env python
"""
Utilitário CLI para Reset de Senha Corporativa (SQLite Local + Supabase Cloud).
Uso:
    python scripts/reset_password.py
    python scripts/reset_password.py Admincasagrande
    python scripts/reset_password.py admincasagrande --password "Casagrande@2026"
"""

import argparse
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from database.connection import get_db, init_db  # noqa: E402
from database.repository import reset_usuario_password, seed_default_users  # noqa: E402


def load_env_file(env_path: Path) -> dict:
    values = {}
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            values[k.strip()] = v.strip().strip('"').strip("'")
    return values


def reset_in_supabase(clean_username: str, supabase_url: str, supabase_key: str) -> tuple[bool, str]:
    pwd_row = urllib.parse.quote(f"pwd_hash:{clean_username}", safe="")
    url_del = f"{supabase_url.rstrip('/')}/rest/v1/perfis_usuarios?username=eq.{pwd_row}"
    headers = {
        "apikey": supabase_key,
        "Authorization": f"Bearer {supabase_key}",
        "Prefer": "return=minimal",
    }
    try:
        req_del = urllib.request.Request(url_del, headers=headers, method="DELETE")
        with urllib.request.urlopen(req_del, timeout=10):
            pass

        url_patch = (
            f"{supabase_url.rstrip('/')}/rest/v1/perfis_usuarios"
            f"?username=eq.{urllib.parse.quote(clean_username, safe='')}"
        )
        patch_headers = {**headers, "Content-Type": "application/json"}
        req_patch = urllib.request.Request(
            url_patch,
            data=b'{"primeiro_acesso": false}',
            headers=patch_headers,
            method="PATCH",
        )
        with urllib.request.urlopen(req_patch, timeout=10):
            pass

        return True, "Registro pwd_hash removido e perfil sincronizado no Supabase."
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}: {e.read().decode('utf-8', errors='replace')}"
    except Exception as e:
        return False, f"Supabase indisponível/pausado no momento ({e}). O reset automático por época será aplicado assim que o projeto for reativado."


def main():
    parser = argparse.ArgumentParser(description="Reseta a senha de uma conta corporativa CSG.")
    parser.add_argument(
        "username",
        nargs="?",
        default="admincasagrande",
        help="Identificador da conta (padrão: admincasagrande)",
    )
    parser.add_argument(
        "--password",
        default="Casagrande@2026",
        help="Nova senha a definir (padrão: Casagrande@2026)",
    )
    args = parser.parse_args()

    clean_username = args.username.strip().lower()
    db_url = f"sqlite:///{(BASE_DIR / 'telemetria.db').as_posix()}"

    init_db(db_url)
    with get_db(db_url) as session:
        seed_default_users(session)
        updated = reset_usuario_password(session, clean_username, raw_password=args.password)
        if not updated:
            print(f"[ERRO] Conta '{args.username}' não encontrada no banco local telemetria.db.")
            sys.exit(1)
        print(
            f"[OK] Banco Local (telemetria.db): senha da conta '{updated.username}' "
            f"(role={updated.role}) redefinida com sucesso."
        )

    env_vals = load_env_file(BASE_DIR / ".env")
    supa_url = os.getenv("SUPABASE_URL") or env_vals.get("SUPABASE_URL", "https://rmtacyjdumcwmasksvqz.supabase.co")
    supa_key = os.getenv("SUPABASE_KEY") or env_vals.get("SUPABASE_KEY", "sb_publishable_EpVfAIR5fdX3J3Jo3bUY8Q_1gwerDPe")

    ok, msg = reset_in_supabase(clean_username, supa_url, supa_key)
    status_tag = "[OK]" if ok else "[AVISO]"
    print(f"{status_tag} Supabase Cloud: {msg}")


if __name__ == "__main__":
    main()
