"""
History System Hook — IPEA
Registra decisiones técnicas, cálculos y resultados de forma persistente.
"""

import os
import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Any

IPEA_ROOT = Path(__file__).resolve().parents[1]
HISTORY_DIR = IPEA_ROOT / "history"


def _ensure_dirs():
    for sub in ["calculations", "decisions", "projects", "learnings", "revisions"]:
        (HISTORY_DIR / sub).mkdir(parents=True, exist_ok=True)


def _generate_id(content: str) -> str:
    return hashlib.sha256(content.encode()).hexdigest()[:12]


def record_calculation(
    discipline: str,
    calc_type: str,
    inputs: dict[str, Any],
    outputs: dict[str, Any],
    norm: str = "",
    project: str = "general",
):
    _ensure_dirs()
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    entry_id = _generate_id(f"{discipline}{calc_type}{ts}")
    record = {
        "id": entry_id,
        "timestamp": datetime.now().isoformat(),
        "discipline": discipline,
        "calc_type": calc_type,
        "project": project,
        "norm": norm,
        "inputs": inputs,
        "outputs": outputs,
    }
    path = HISTORY_DIR / "calculations" / f"{ts}_{discipline}_{calc_type}_{entry_id}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
    print(f"[HISTORY] Cálculo registrado: {path.name}")
    return entry_id


def record_decision(
    title: str,
    description: str,
    rationale: str,
    discipline: str = "general",
    project: str = "general",
):
    _ensure_dirs()
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    entry_id = _generate_id(f"{title}{ts}")
    record = {
        "id": entry_id,
        "timestamp": datetime.now().isoformat(),
        "discipline": discipline,
        "project": project,
        "title": title,
        "description": description,
        "rationale": rationale,
    }
    path = HISTORY_DIR / "decisions" / f"{ts}_{discipline}_{entry_id}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
    print(f"[HISTORY] Decisión registrada: {path.name}")
    return entry_id


def get_recent_calculations(discipline: str = None, limit: int = 10) -> list[dict]:
    _ensure_dirs()
    calc_dir = HISTORY_DIR / "calculations"
    files = sorted(calc_dir.glob("*.json"), reverse=True)
    results = []
    for f in files:
        with open(f, encoding="utf-8") as fp:
            data = json.load(fp)
        if discipline and data.get("discipline") != discipline:
            continue
        results.append(data)
        if len(results) >= limit:
            break
    return results


def get_project_history(project: str) -> list[dict]:
    all_calcs = get_recent_calculations(limit=200)
    return [c for c in all_calcs if c.get("project") == project]


if __name__ == "__main__":
    test_id = record_calculation(
        discipline="electrical",
        calc_type="voltage_drop",
        inputs={"voltage": 220, "current": 30, "length": 50, "conductor": "Cu"},
        outputs={"drop_v": 2.1, "drop_pct": 0.95, "status": "CUMPLE"},
        norm="NOM-001-SEDE-2012",
        project="TEST_PROJECT",
    )
    print(f"Test ID: {test_id}")
    recent = get_recent_calculations("electrical", 5)
    print(f"Últimos {len(recent)} cálculos eléctricos recuperados.")
