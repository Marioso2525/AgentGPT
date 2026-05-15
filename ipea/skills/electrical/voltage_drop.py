"""
Voltage Drop Calculator — IPEA Electrical Skill
Calcula caída de tensión para circuitos monofásicos y trifásicos.
Registra resultados en el History System.
"""

import sys
from pathlib import Path

IPEA_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(IPEA_ROOT))

from skills.electrical.nom_validator import ElectricalCircuit, validate_circuit, print_report
from hooks.history_system import record_calculation


def voltage_drop_workflow(
    name: str,
    voltage: float,
    current: float,
    awg: str,
    length_m: float,
    phases: int = 1,
    material: str = "Cu",
    insulation: str = "75C",
    ambient_temp: float = 30.0,
    conductors_grouped: int = 3,
    circuit_type: str = "branch",
    project: str = "general",
) -> dict:
    circuit = ElectricalCircuit(
        name=name,
        voltage=voltage,
        current_nominal=current,
        conductor_awg=awg,
        conductor_material=material,
        insulation=insulation,
        circuit_type=circuit_type,
        length_m=length_m,
        phases=phases,
        ambient_temp_C=ambient_temp,
        conductors_grouped=conductors_grouped,
        project=project,
    )

    report = validate_circuit(circuit)
    print_report(report)

    result = {
        "name": name,
        "voltage_drop_v": report.voltage_drop_v,
        "voltage_drop_pct": report.voltage_drop_pct,
        "adjusted_ampacity_a": report.adjusted_ampacity,
        "compliant": report.compliant,
        "results": [
            {"parameter": r.parameter, "status": r.status, "message": r.message}
            for r in report.results
        ],
    }

    record_calculation(
        discipline="electrical",
        calc_type="voltage_drop",
        inputs={
            "voltage": voltage, "current": current, "awg": awg,
            "length_m": length_m, "phases": phases, "material": material,
            "insulation": insulation, "ambient_temp_C": ambient_temp,
        },
        outputs={
            "vd_v": report.voltage_drop_v,
            "vd_pct": report.voltage_drop_pct,
            "ampacity_adj": report.adjusted_ampacity,
            "compliant": report.compliant,
        },
        norm="NOM-001-SEDE-2012",
        project=project,
    )

    return result


if __name__ == "__main__":
    voltage_drop_workflow(
        name="Circuito Iluminación Piso 2",
        voltage=127,
        current=12,
        awg="12",
        length_m=35,
        phases=1,
        material="Cu",
        insulation="75C",
        ambient_temp=35,
        conductors_grouped=4,
        circuit_type="branch",
        project="EDIFICIO_EJEMPLO",
    )

    voltage_drop_workflow(
        name="Alimentador Principal 3F",
        voltage=220,
        current=60,
        awg="4",
        length_m=120,
        phases=3,
        material="Cu",
        insulation="90C",
        ambient_temp=40,
        conductors_grouped=9,
        circuit_type="feeder",
        project="EDIFICIO_EJEMPLO",
    )
