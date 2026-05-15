"""
CAD QA/QC Validator — IPEA CAD Skill
Valida convenciones de layers, bloques y nomenclatura en archivos DWG/DXF.
Requiere: ezdxf (pip install ezdxf)
"""

import json
import re
from pathlib import Path
from datetime import datetime
from typing import NamedTuple


LAYER_STANDARDS = {
    "electrical": {
        "required_layers": [
            "E-LIGHTING", "E-POWER", "E-CONDUIT", "E-PANEL",
            "E-FIRE-ALARM", "E-GROUNDING", "E-DIMENSIONS", "E-TEXT",
        ],
        "naming_pattern": r"^E-[A-Z0-9\-]+$",
        "forbidden_names": ["0", "DEFPOINTS", "unnamed"],
    },
    "hvac": {
        "required_layers": [
            "M-DUCT-SUPPLY", "M-DUCT-RETURN", "M-DUCT-EXHAUST",
            "M-EQUIP", "M-PIPE", "M-DIMENSIONS", "M-TEXT",
        ],
        "naming_pattern": r"^M-[A-Z0-9\-]+$",
        "forbidden_names": ["0", "DEFPOINTS"],
    },
    "hydrosanitary": {
        "required_layers": [
            "P-AGUA-FRIA", "P-AGUA-CALIENTE", "P-DRENAJE-SANITARIO",
            "P-DRENAJE-PLUVIAL", "P-EQUIP", "P-DIMENSIONS", "P-TEXT",
        ],
        "naming_pattern": r"^P-[A-Z0-9\-]+$",
        "forbidden_names": ["0", "DEFPOINTS"],
    },
    "general": {
        "required_layers": ["A-WALLS", "A-DOORS", "A-WINDOWS", "TITLE-BLOCK"],
        "naming_pattern": r"^[A-Z][A-Z0-9\-]+$",
        "forbidden_names": ["Layer1", "Layer2", "layer0"],
    },
}


class QAIssue(NamedTuple):
    severity: str
    category: str
    description: str
    element: str = ""


class DXFQAReport:
    def __init__(self, file_path: str, discipline: str = "general"):
        self.file_path = file_path
        self.discipline = discipline
        self.issues: list[QAIssue] = []
        self.layers_found: list[str] = []
        self.blocks_found: list[str] = []
        self.entity_count: int = 0
        self.checked_at = datetime.now().isoformat()

    def add_issue(self, severity: str, category: str, description: str, element: str = ""):
        self.issues.append(QAIssue(severity, category, description, element))

    @property
    def errors(self) -> list[QAIssue]:
        return [i for i in self.issues if i.severity == "ERROR"]

    @property
    def warnings(self) -> list[QAIssue]:
        return [i for i in self.issues if i.severity == "WARNING"]

    @property
    def passed(self) -> bool:
        return len(self.errors) == 0

    def to_dict(self) -> dict:
        return {
            "file": self.file_path,
            "discipline": self.discipline,
            "checked_at": self.checked_at,
            "passed": self.passed,
            "errors": len(self.errors),
            "warnings": len(self.warnings),
            "layers_found": self.layers_found,
            "issues": [i._asdict() for i in self.issues],
        }

    def print_report(self):
        print(f"\n{'='*60}")
        print(f"  CAD QA/QC — {Path(self.file_path).name}")
        print(f"{'='*60}")
        print(f"  Disciplina:  {self.discipline}")
        print(f"  Revisado:    {self.checked_at[:19]}")
        print(f"  Layers:      {len(self.layers_found)}")
        print(f"  Bloques:     {len(self.blocks_found)}")
        print(f"  {'-'*55}")
        if self.issues:
            for issue in self.issues:
                icon = "✗" if issue.severity == "ERROR" else "⚠"
                elem = f" [{issue.element}]" if issue.element else ""
                print(f"  [{icon}] {issue.severity:<8} {issue.category:<15} {issue.description}{elem}")
        else:
            print("  Sin problemas detectados.")
        print(f"  {'-'*55}")
        status = "APROBADO" if self.passed else f"RECHAZADO — {len(self.errors)} errores"
        print(f"  RESULTADO: {status}")
        print(f"{'='*60}\n")


def validate_layer_names(layers: list[str], discipline: str) -> list[QAIssue]:
    issues = []
    std = LAYER_STANDARDS.get(discipline, LAYER_STANDARDS["general"])
    pattern = re.compile(std["naming_pattern"])

    for layer in layers:
        if layer in std["forbidden_names"]:
            issues.append(QAIssue("ERROR", "Layer naming", f"Layer prohibido: '{layer}'", layer))
        elif not pattern.match(layer):
            issues.append(QAIssue("WARNING", "Layer naming",
                                   f"Layer no sigue convención {std['naming_pattern']}", layer))

    required = std.get("required_layers", [])
    for req_layer in required:
        if req_layer not in layers:
            issues.append(QAIssue("WARNING", "Missing layer", f"Layer requerido no encontrado: {req_layer}"))

    return issues


def validate_dxf_file(file_path: str, discipline: str = "general") -> DXFQAReport:
    report = DXFQAReport(file_path, discipline)
    path = Path(file_path)

    if not path.exists():
        report.add_issue("ERROR", "File", f"Archivo no encontrado: {file_path}")
        return report

    if path.suffix.lower() not in [".dxf", ".dwg"]:
        report.add_issue("ERROR", "File", f"Extensión no soportada: {path.suffix}")
        return report

    try:
        import ezdxf
        doc = ezdxf.readfile(file_path)
        msp = doc.modelspace()

        report.layers_found = [layer.dxf.name for layer in doc.layers]
        report.blocks_found = [block.name for block in doc.blocks if not block.name.startswith("*")]
        report.entity_count = len(list(msp))

        layer_issues = validate_layer_names(report.layers_found, discipline)
        report.issues.extend(layer_issues)

        if report.entity_count == 0:
            report.add_issue("WARNING", "Content", "El modelspace está vacío")

        for entity in msp:
            if hasattr(entity, "dxf") and hasattr(entity.dxf, "layer"):
                if entity.dxf.layer == "0":
                    report.add_issue("WARNING", "Entity layer",
                                      f"Entidad en layer '0': {entity.dxftype()}", entity.dxftype())
                    break

    except ImportError:
        report.add_issue("WARNING", "Dependency",
                          "ezdxf no instalado. Ejecutar: pip install ezdxf")
        report.layers_found = ["[requiere ezdxf]"]

    return report


def run_mock_qa_demo(discipline: str = "electrical"):
    print(f"\n[DEMO] Simulando QA/QC para disciplina: {discipline}")
    report = DXFQAReport("proyecto_ejemplo.dxf", discipline)

    mock_layers = [
        "E-LIGHTING", "E-POWER", "0", "Layer1",
        "E-CONDUIT", "e-text-lowercase", "E-PANEL",
    ]
    report.layers_found = mock_layers
    report.blocks_found = ["LUMINARIA-2X40W", "TABLERO-TIPO-A", "CONTACTO-DUPLEX"]
    report.entity_count = 847

    layer_issues = validate_layer_names(mock_layers, discipline)
    report.issues.extend(layer_issues)

    report.print_report()

    output_path = Path(__file__).parent / "qa_report_demo.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report.to_dict(), f, ensure_ascii=False, indent=2)
    print(f"[QA] Reporte guardado: {output_path}")


if __name__ == "__main__":
    run_mock_qa_demo("electrical")
