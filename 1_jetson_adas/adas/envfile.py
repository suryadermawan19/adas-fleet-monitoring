"""Pembaca file .env sederhana (tanpa dependensi, kompatibel Python 3.6)."""
import os


def load_env(path=".env"):
    values = {}
    if not os.path.exists(path):
        return values
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            values[key] = val
            os.environ.setdefault(key, val)
    return values
