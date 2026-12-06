#!/usr/bin/env python3
"""Genera los headers firmados que exige FastAPI (H-03).

Uso:
  curl ... $(python3 scripts/firma_headers.py 10 10)

Lee IDENTITY_SECRET del .env del proyecto (o del entorno) y emite argumentos
listos para curl. La firma caduca a los 300 s, así que se genera en cada llamada.
"""

import hashlib
import hmac
import os
import sys
import time
from pathlib import Path


def _secreto() -> str:
    for ruta in (Path(".env"), Path(__file__).resolve().parents[1] / ".env"):
        if ruta.is_file():
            for linea in ruta.read_text(encoding="utf-8", errors="ignore").splitlines():
                if linea.strip().startswith("IDENTITY_SECRET="):
                    return linea.split("=", 1)[1].strip()
    return os.environ.get("IDENTITY_SECRET", "")


def main() -> int:
    if len(sys.argv) < 3:
        print("Uso: firma_headers.py <usuario_id> <rol> [nombre]", file=sys.stderr)
        return 2

    usuario_id, rol = sys.argv[1], sys.argv[2]
    nombre = sys.argv[3] if len(sys.argv) > 3 else "Demo"

    secreto = _secreto()
    if not secreto:
        print("Falta IDENTITY_SECRET", file=sys.stderr)
        return 1

    ts = str(int(time.time()))
    firma = hmac.new(
        secreto.encode("utf-8"),
        f"{usuario_id}|{rol}|{ts}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    print(
        f"-H X-Usuario-Id:{usuario_id} "
        f"-H X-Usuario-Rol:{rol} "
        f"-H X-Usuario-Nombre:{nombre} "
        f"-H X-Usuario-Ts:{ts} "
        f"-H X-Usuario-Firma:{firma}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
