"""
Engineering Context Loader Hook — IPEA
Carga automáticamente normativas, plantillas e historial al iniciar sesión.
"""

import os
import json
from pathlib import Path
from datetime import datetime

IPEA_ROOT = Path(__file__).resolve().parents[1]


def load_standards_index() -> dict:
    index = {}
    standards_dir = IPEA_ROOT / "standards"
    for norm_dir in standards_dir.iterdir():
        if norm_dir.is_dir():
            files = list(norm_dir.glob("*.json")) + list(norm_dir.glob("*.md"))
            index[norm_dir.name] = [f.name for f in files]
    return index


def load_active_project() -> dict | None:
    projects_dir = IPEA_ROOT / "projects"
    active_file = projects_dir / "active_project.json"
    if active_file.exists():
        with open(active_file, encoding="utf-8") as f:
            return json.load(f)
    return None


def set_active_project(name: str, discipline: str, client: str = "", description: str = ""):
    projects_dir = IPEA_ROOT / "projects"
    projects_dir.mkdir(parents=True, exist_ok=True)
    project = {
        "name": name,
        "discipline": discipline,
        "client": client,
        "description": description,
        "activated_at": datetime.now().isoformat(),
    }
    with open(projects_dir / "active_project.json", "w", encoding="utf-8") as f:
        json.dump(project, f, ensure_ascii=False, indent=2)
    project_dir = projects_dir / name
    project_dir.mkdir(exist_ok=True)
    print(f"[CONTEXT] Proyecto activo: {name} | Disciplina: {discipline}")


def load_context_summary() -> dict:
    standards = load_standards_index()
    project = load_active_project()
    history_dir = IPEA_ROOT / "history" / "calculations"
    calc_count = len(list(history_dir.glob("*.json"))) if history_dir.exists() else 0
    templates_dir = IPEA_ROOT / "templates"
    template_count = sum(1 for _ in templates_dir.rglob("*") if _.is_file()) if templates_dir.exists() else 0
    return {
        "ipea_root": str(IPEA_ROOT),
        "active_project": project,
        "standards_loaded": list(standards.keys()),
        "calculations_in_history": calc_count,
        "templates_available": template_count,
        "loaded_at": datetime.now().isoformat(),
    }


def print_context_banner():
    ctx = load_context_summary()
    print("=" * 60)
    print("  EngineeringAI — IPEA Context Loader")
    print("=" * 60)
    proj = ctx["active_project"]
    if proj:
        print(f"  Proyecto:    {proj['name']}")
        print(f"  Disciplina:  {proj['discipline']}")
        print(f"  Cliente:     {proj.get('client', 'N/A')}")
    else:
        print("  Proyecto:    [Sin proyecto activo]")
    print(f"  Normas:      {', '.join(ctx['standards_loaded']) or 'Ninguna cargada'}")
    print(f"  Historial:   {ctx['calculations_in_history']} cálculos")
    print(f"  Plantillas:  {ctx['templates_available']} archivos")
    print("=" * 60)


if __name__ == "__main__":
    print_context_banner()
