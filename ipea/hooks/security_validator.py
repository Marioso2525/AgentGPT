"""
Security Validator Hook — IPEA
Bloquea operaciones destructivas fuera del directorio IPEA autorizado.
"""

import os
import sys
import re
import logging
from pathlib import Path
from datetime import datetime

logging.basicConfig(
    filename=os.path.join(os.path.dirname(__file__), "../history/security.log"),
    level=logging.WARNING,
    format="%(asctime)s [SECURITY] %(message)s",
)

IPEA_DIR = os.environ.get("IPEA_DIR", str(Path.home() / ".pai-engineering"))
PROJECT_ROOT = Path(__file__).resolve().parents[2]

BLOCKED_PATTERNS = [
    r"rm\s+-rf",
    r"rmdir\s+/s",
    r"del\s+/f",
    r"format\s+c:",
    r"DROP\s+TABLE",
    r"DROP\s+DATABASE",
    r"TRUNCATE\s+TABLE",
    r"shutil\.rmtree",
    r"os\.remove.*\.(py|ts|json|env)",
]

PROTECTED_PATHS = [
    PROJECT_ROOT / "ipea" / "standards",
    PROJECT_ROOT / "ipea" / "templates",
    PROJECT_ROOT / "ipea" / "hooks",
    PROJECT_ROOT / ".env",
    PROJECT_ROOT / "CLAUDE.md",
]


def validate_command(command: str) -> tuple[bool, str]:
    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, command, re.IGNORECASE):
            msg = f"BLOQUEADO: patron peligroso detectado '{pattern}' en: {command[:80]}"
            logging.warning(msg)
            return False, msg
    return True, "OK"


def validate_path(path: str) -> tuple[bool, str]:
    target = Path(path).resolve()
    for protected in PROTECTED_PATHS:
        if target == protected.resolve():
            msg = f"BLOQUEADO: intento de modificar ruta protegida: {path}"
            logging.warning(msg)
            return False, msg
    return True, "OK"


def log_operation(operation: str, details: str):
    logging.info(f"OP={operation} | {details}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: security_validator.py <comando>")
        sys.exit(1)

    cmd = " ".join(sys.argv[1:])
    ok, msg = validate_command(cmd)
    if not ok:
        print(f"[IPEA SECURITY] {msg}", file=sys.stderr)
        sys.exit(1)
    print(f"[IPEA SECURITY] Comando validado: {cmd[:60]}")
