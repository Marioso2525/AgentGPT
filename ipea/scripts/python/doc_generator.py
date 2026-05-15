"""
Document Generator — IPEA Documentation Skill
Genera memorias de cálculo en Markdown y HTML. Requiere python-docx para Word.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

IPEA_ROOT = Path(__file__).resolve().parents[2]
REPORTS_DIR = IPEA_ROOT / "templates" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def generate_markdown_report(
    title: str,
    project: str,
    discipline: str,
    sections: list[dict[str, Any]],
    norm: str = "",
    author: str = "EngineeringAI",
) -> str:
    ts = datetime.now().strftime("%d/%m/%Y %H:%M")
    lines = [
        f"# {title}",
        f"",
        f"| Campo | Valor |",
        f"|-------|-------|",
        f"| Proyecto | {project} |",
        f"| Disciplina | {discipline} |",
        f"| Normativa | {norm or 'N/A'} |",
        f"| Generado por | {author} — IPEA |",
        f"| Fecha | {ts} |",
        f"",
        "---",
        "",
    ]

    for section in sections:
        heading = section.get("heading", "Sección")
        lines.append(f"## {heading}")
        lines.append("")

        if "text" in section:
            lines.append(section["text"])
            lines.append("")

        if "table" in section:
            table = section["table"]
            if table.get("headers") and table.get("rows"):
                header_row = "| " + " | ".join(str(h) for h in table["headers"]) + " |"
                sep_row = "| " + " | ".join("---" for _ in table["headers"]) + " |"
                lines.append(header_row)
                lines.append(sep_row)
                for row in table["rows"]:
                    lines.append("| " + " | ".join(str(c) for c in row) + " |")
                lines.append("")

        if "items" in section:
            for item in section["items"]:
                lines.append(f"- {item}")
            lines.append("")

        if "results" in section:
            for key, val in section["results"].items():
                lines.append(f"**{key}:** `{val}`")
            lines.append("")

        if "conclusion" in section:
            status = section.get("status", "")
            icon = "✓" if "CUMPLE" in status.upper() else "✗"
            lines.append(f"> {icon} **{status}** — {section['conclusion']}")
            lines.append("")

        lines.append("---")
        lines.append("")

    lines.append(f"*Documento generado automáticamente por EngineeringAI — IPEA v1.0*")
    return "\n".join(lines)


def save_report(content: str, filename: str) -> Path:
    path = REPORTS_DIR / filename
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"[DOC] Reporte guardado: {path}")
    return path


def generate_electrical_memory(calc_data: dict) -> str:
    circuit = calc_data.get("circuit", {})
    sections = [
        {
            "heading": "1. Datos del Circuito",
            "table": {
                "headers": ["Parámetro", "Valor", "Unidad"],
                "rows": [
                    ["Nombre", circuit.get("name", "N/A"), "—"],
                    ["Tensión", circuit.get("voltage", "—"), "V"],
                    ["Corriente nominal", circuit.get("current_nominal", "—"), "A"],
                    ["Conductor", f"{circuit.get('conductor_awg', '—')} AWG {circuit.get('conductor_material', '—')}", "—"],
                    ["Aislamiento", circuit.get("insulation", "—"), "—"],
                    ["Longitud", circuit.get("length_m", "—"), "m"],
                    ["Fases", circuit.get("phases", "—"), "—"],
                    ["Temp. ambiente", circuit.get("ambient_temp_C", "—"), "°C"],
                ],
            },
        },
        {
            "heading": "2. Resultados de Cálculo",
            "results": {
                "Ampacidad ajustada": f"{calc_data.get('adjusted_ampacity_a', 'N/A')} A",
                "Caída de tensión": f"{calc_data.get('voltage_drop_v', 'N/A')} V ({calc_data.get('voltage_drop_pct', 'N/A')}%)",
            },
        },
        {
            "heading": "3. Verificación NOM-001-SEDE-2012",
            "items": [
                r["message"] for r in calc_data.get("results", [])
            ],
            "status": "CUMPLE NOM-001-SEDE-2012" if calc_data.get("compliant") else "NO CUMPLE",
            "conclusion": (
                "El circuito cumple con todos los criterios de la norma."
                if calc_data.get("compliant")
                else "El circuito requiere revisión. Ver observaciones."
            ),
        },
    ]
    return generate_markdown_report(
        title=f"Memoria de Cálculo Eléctrica — {circuit.get('name', 'Circuito')}",
        project=circuit.get("project", "general"),
        discipline="Ingeniería Eléctrica",
        sections=sections,
        norm="NOM-001-SEDE-2012",
    )


def generate_word_report(content_md: str, output_path: str) -> bool:
    try:
        from docx import Document
        from docx.shared import Pt, Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        doc = Document()
        doc.core_properties.author = "EngineeringAI — IPEA"

        for line in content_md.split("\n"):
            if line.startswith("# "):
                p = doc.add_heading(line[2:], level=0)
            elif line.startswith("## "):
                doc.add_heading(line[3:], level=1)
            elif line.startswith("| "):
                pass
            elif line.startswith("- "):
                doc.add_paragraph(line[2:], style="List Bullet")
            elif line.startswith("> "):
                p = doc.add_paragraph(line[2:])
                p.style = "Intense Quote"
            elif line.strip():
                doc.add_paragraph(line)

        doc.save(output_path)
        print(f"[DOC] Word guardado: {output_path}")
        return True
    except ImportError:
        print("[DOC] python-docx no instalado. Solo se genera Markdown.")
        return False


if __name__ == "__main__":
    sample_calc = {
        "circuit": {
            "name": "Alimentador Tablero TG-01",
            "voltage": 220,
            "current_nominal": 45,
            "conductor_awg": "6",
            "conductor_material": "Cu",
            "insulation": "75C",
            "length_m": 80,
            "phases": 3,
            "ambient_temp_C": 40,
            "project": "EDIFICIO_OFICINAS_2025",
        },
        "adjusted_ampacity_a": 52.3,
        "voltage_drop_v": 3.1,
        "voltage_drop_pct": 1.41,
        "compliant": True,
        "results": [
            {"message": "Ampacidad ajustada: 45A ≤ 52.3A — CUMPLE"},
            {"message": "Caída de tensión: 3.1V (1.41%) — límite 3% — CUMPLE"},
            {"message": "Protección máxima: 70A para calibre 6 AWG Cu — CUMPLE"},
        ],
    }

    md_content = generate_electrical_memory(sample_calc)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    md_path = save_report(md_content, f"{ts}_memoria_electrica.md")
    print("\n--- Previa del documento ---")
    print(md_content[:800])
