"""
IPEA CLI — EngineeringAI
Punto de entrada principal para la infraestructura IPEA.
Uso: python ipea_cli.py [comando] [opciones]
"""

import sys
import argparse
from pathlib import Path

IPEA_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(IPEA_ROOT))


def cmd_context(args):
    from hooks.engineering_context_loader import print_context_banner
    print_context_banner()


def cmd_project(args):
    from hooks.engineering_context_loader import set_active_project
    set_active_project(
        name=args.name,
        discipline=args.discipline,
        client=args.client or "",
        description=args.description or "",
    )


def cmd_electrical(args):
    from skills.electrical.voltage_drop import voltage_drop_workflow
    result = voltage_drop_workflow(
        name=args.name,
        voltage=args.voltage,
        current=args.current,
        awg=args.awg,
        length_m=args.length,
        phases=args.phases,
        material=args.material,
        insulation=args.insulation,
        ambient_temp=args.temp,
        conductors_grouped=args.grouped,
        circuit_type=args.circuit_type,
        project=args.project or "general",
    )
    return result


def cmd_hvac(args):
    from skills.hvac.hvac_calculator import Room
    room = Room(
        name=args.name,
        area_m2=args.area,
        height_m=args.height,
        occupants=args.occupants,
        lighting_w_m2=args.lighting,
        equipment_w=args.equipment,
        climate_zone=args.zone,
        window_area_m2=args.windows,
        window_orientation=args.orientation,
        has_roof=args.roof,
    )
    room.print_report()


def cmd_history(args):
    from hooks.history_system import get_recent_calculations
    calcs = get_recent_calculations(
        discipline=args.discipline if args.discipline != "all" else None,
        limit=args.limit,
    )
    if not calcs:
        print("[HISTORY] Sin cálculos registrados.")
        return
    print(f"\n[HISTORY] Últimos {len(calcs)} cálculos:\n")
    for c in calcs:
        status = "✓" if c.get("outputs", {}).get("compliant", True) else "✗"
        print(f"  {status} [{c['timestamp'][:16]}] {c['discipline']:>12} — {c['calc_type']} — {c['project']}")


def cmd_validate(args):
    from skills.electrical.nom_validator import ElectricalCircuit, validate_circuit, print_report
    circuit = ElectricalCircuit(
        name=args.name,
        voltage=args.voltage,
        current_nominal=args.current,
        conductor_awg=args.awg,
        conductor_material=args.material,
        insulation=args.insulation,
        circuit_type=args.circuit_type,
        length_m=args.length,
        phases=args.phases,
        ambient_temp_C=args.temp,
        conductors_grouped=args.grouped,
        project=args.project or "general",
    )
    report = validate_circuit(circuit)
    print_report(report)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ipea",
        description="EngineeringAI — IPEA CLI v1.0",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("context", help="Mostrar contexto IPEA activo")

    proj = sub.add_parser("project", help="Establecer proyecto activo")
    proj.add_argument("name", help="Nombre del proyecto")
    proj.add_argument("discipline", choices=["electrical", "hvac", "hydrosanitary", "gas", "bim", "cad"])
    proj.add_argument("--client", default="")
    proj.add_argument("--description", default="")

    elec = sub.add_parser("electrical", help="Cálculo eléctrico + NOM-001-SEDE-2012")
    elec.add_argument("--name", default="Circuito")
    elec.add_argument("--voltage", type=float, default=220)
    elec.add_argument("--current", type=float, required=True)
    elec.add_argument("--awg", default="12")
    elec.add_argument("--length", type=float, default=30)
    elec.add_argument("--phases", type=int, choices=[1, 3], default=1)
    elec.add_argument("--material", choices=["Cu", "Al"], default="Cu")
    elec.add_argument("--insulation", choices=["60C", "75C", "90C"], default="75C")
    elec.add_argument("--temp", type=float, default=30)
    elec.add_argument("--grouped", type=int, default=3)
    elec.add_argument("--circuit-type", choices=["branch", "feeder", "service"], default="branch")
    elec.add_argument("--project", default="general")

    hvac = sub.add_parser("hvac", help="Cálculo de carga térmica")
    hvac.add_argument("--name", default="Espacio")
    hvac.add_argument("--area", type=float, required=True)
    hvac.add_argument("--height", type=float, default=2.7)
    hvac.add_argument("--occupants", type=int, default=0)
    hvac.add_argument("--lighting", type=float, default=10)
    hvac.add_argument("--equipment", type=float, default=0)
    hvac.add_argument("--zone", choices=["hot_dry", "hot_humid", "temperate", "cold"], default="hot_dry")
    hvac.add_argument("--windows", type=float, default=0)
    hvac.add_argument("--orientation", choices=["N", "NE", "E", "SE", "S", "SW", "W", "NW"], default="S")
    hvac.add_argument("--roof", action="store_true")

    hist = sub.add_parser("history", help="Ver historial de cálculos")
    hist.add_argument("--discipline", default="all")
    hist.add_argument("--limit", type=int, default=10)

    val = sub.add_parser("validate", help="Validar circuito NOM-001-SEDE-2012")
    val.add_argument("--name", default="Circuito")
    val.add_argument("--voltage", type=float, default=220)
    val.add_argument("--current", type=float, required=True)
    val.add_argument("--awg", default="12")
    val.add_argument("--length", type=float, default=30)
    val.add_argument("--phases", type=int, choices=[1, 3], default=1)
    val.add_argument("--material", choices=["Cu", "Al"], default="Cu")
    val.add_argument("--insulation", choices=["60C", "75C", "90C"], default="75C")
    val.add_argument("--temp", type=float, default=30)
    val.add_argument("--grouped", type=int, default=3)
    val.add_argument("--circuit-type", choices=["branch", "feeder", "service"], default="branch")
    val.add_argument("--project", default="general")

    return parser


COMMAND_MAP = {
    "context": cmd_context,
    "project": cmd_project,
    "electrical": cmd_electrical,
    "hvac": cmd_hvac,
    "history": cmd_history,
    "validate": cmd_validate,
}


if __name__ == "__main__":
    parser = build_parser()
    args = parser.parse_args()
    handler = COMMAND_MAP.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()
