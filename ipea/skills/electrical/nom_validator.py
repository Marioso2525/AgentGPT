"""
NOM-001-SEDE-2012 Validator — IPEA Electrical Skill
Valida ampacidad, caída de tensión y protecciones según normativa mexicana.
"""

import json
import math
import sys
from pathlib import Path
from dataclasses import dataclass, field
from typing import Literal

IPEA_ROOT = Path(__file__).resolve().parents[2]
TABLES_PATH = IPEA_ROOT / "standards" / "NOM-001-SEDE" / "tables.json"

with open(TABLES_PATH, encoding="utf-8") as f:
    NOM_TABLES = json.load(f)["tables"]


ConductorMaterial = Literal["Cu", "Al"]
InsulationRating = Literal["60C", "75C", "90C"]
CircuitType = Literal["branch", "feeder", "service"]


@dataclass
class ValidationResult:
    parameter: str
    value: float
    limit: float
    unit: str
    status: str = ""
    message: str = ""

    def __post_init__(self):
        self.status = "CUMPLE" if self.value <= self.limit else "NO CUMPLE"


@dataclass
class ElectricalCircuit:
    name: str
    voltage: float
    current_nominal: float
    conductor_awg: str
    conductor_material: ConductorMaterial = "Cu"
    insulation: InsulationRating = "75C"
    circuit_type: CircuitType = "branch"
    length_m: float = 0.0
    power_factor: float = 0.85
    phases: int = 1
    ambient_temp_C: float = 30.0
    conductors_grouped: int = 3
    project: str = "general"


@dataclass
class NOMReport:
    circuit: ElectricalCircuit
    results: list[ValidationResult] = field(default_factory=list)
    adjusted_ampacity: float = 0.0
    voltage_drop_v: float = 0.0
    voltage_drop_pct: float = 0.0
    compliant: bool = True


def get_ampacity(awg: str, material: ConductorMaterial, insulation: InsulationRating) -> float:
    key_map = {
        ("Cu", "60C"): "ampacity_cu_60C",
        ("Cu", "75C"): "ampacity_cu_75C",
        ("Cu", "90C"): "ampacity_cu_90C",
        ("Al", "75C"): "ampacity_al_75C",
        ("Al", "90C"): "ampacity_al_75C",
    }
    table_key = key_map.get((material, insulation), "ampacity_cu_75C")
    table = NOM_TABLES[table_key]["data"]
    if awg not in table:
        raise ValueError(f"Calibre {awg} AWG no encontrado en tablas NOM.")
    return float(table[awg])


def get_temp_factor(ambient_C: float, insulation: InsulationRating) -> float:
    factors = NOM_TABLES["temp_correction_factors"]["ambient_temp_C"]
    temps = sorted(int(t) for t in factors.keys())
    ambient_int = min(temps, key=lambda t: abs(t - ambient_C))
    return factors[str(ambient_int)][insulation]


def get_grouping_factor(n_conductors: int) -> float:
    factors = NOM_TABLES["grouping_factors"]["data"]
    for range_str, factor in factors.items():
        if "+" in range_str:
            lower = int(range_str.replace("+", ""))
            if n_conductors >= lower:
                return factor
        else:
            parts = range_str.split("-")
            lo, hi = int(parts[0]), int(parts[1])
            if lo <= n_conductors <= hi:
                return factor
    return 0.35


def get_resistance(awg: str, material: ConductorMaterial) -> float:
    mat_key = "copper" if material == "Cu" else "aluminum"
    table = NOM_TABLES["conductor_resistance"][mat_key]
    if awg not in table:
        raise ValueError(f"Resistencia de calibre {awg} {material} no encontrada.")
    return float(table[awg])


def calculate_voltage_drop(circuit: ElectricalCircuit) -> tuple[float, float]:
    resistance_ohm_km = get_resistance(circuit.conductor_awg, circuit.conductor_material)
    r_total = resistance_ohm_km * (circuit.length_m / 1000.0)

    if circuit.phases == 1:
        vd = 2 * circuit.current_nominal * r_total
    else:
        vd = math.sqrt(3) * circuit.current_nominal * r_total

    vd_pct = (vd / circuit.voltage) * 100
    return round(vd, 3), round(vd_pct, 2)


def validate_circuit(circuit: ElectricalCircuit) -> NOMReport:
    report = NOMReport(circuit=circuit)

    base_ampacity = get_ampacity(circuit.conductor_awg, circuit.conductor_material, circuit.insulation)
    temp_factor = get_temp_factor(circuit.ambient_temp_C, circuit.insulation)
    group_factor = get_grouping_factor(circuit.conductors_grouped)
    adjusted = base_ampacity * temp_factor * group_factor
    report.adjusted_ampacity = round(adjusted, 2)

    ampacity_result = ValidationResult(
        parameter="Ampacidad ajustada",
        value=circuit.current_nominal,
        limit=adjusted,
        unit="A",
        message=(
            f"I_nominal={circuit.current_nominal}A ≤ I_ajustada={adjusted:.2f}A "
            f"(base={base_ampacity}A × Ft={temp_factor} × Fg={group_factor:.2f})"
        ),
    )
    report.results.append(ampacity_result)

    if circuit.length_m > 0:
        vd_v, vd_pct = calculate_voltage_drop(circuit)
        report.voltage_drop_v = vd_v
        report.voltage_drop_pct = vd_pct

        vd_limits = NOM_TABLES["voltage_drop_limits"]
        limit_pct = (
            vd_limits["branch_circuit_max_pct"]
            if circuit.circuit_type == "branch"
            else vd_limits["feeder_max_pct"]
        )

        vd_result = ValidationResult(
            parameter="Caída de tensión",
            value=vd_pct,
            limit=limit_pct,
            unit="%",
            message=f"ΔV={vd_v}V ({vd_pct}%) — límite NOM: {limit_pct}%",
        )
        report.results.append(vd_result)

    breaker_table = NOM_TABLES["protection_breaker_cu"]["data"]
    if circuit.conductor_awg in breaker_table and circuit.conductor_material == "Cu":
        max_breaker = float(breaker_table[circuit.conductor_awg])
        prot_result = ValidationResult(
            parameter="Protección máxima",
            value=circuit.current_nominal,
            limit=max_breaker,
            unit="A",
            message=f"Interruptor recomendado ≤ {max_breaker}A para calibre {circuit.conductor_awg} AWG Cu",
        )
        report.results.append(prot_result)

    report.compliant = all(r.status == "CUMPLE" for r in report.results)
    return report


def print_report(report: NOMReport):
    c = report.circuit
    print("\n" + "=" * 65)
    print(f"  REPORTE NOM-001-SEDE-2012 — {c.name}")
    print("=" * 65)
    print(f"  Tensión:      {c.voltage} V ({c.phases}F)")
    print(f"  Corriente:    {c.current_nominal} A")
    print(f"  Conductor:    {c.conductor_awg} AWG {c.conductor_material} — {c.insulation}")
    print(f"  Longitud:     {c.length_m} m")
    print(f"  Temp amb:     {c.ambient_temp_C} °C")
    print(f"  Agrupados:    {c.conductors_grouped} conductores")
    print(f"  Ampacidad aj: {report.adjusted_ampacity} A")
    if report.voltage_drop_pct:
        print(f"  Caída tensión: {report.voltage_drop_v} V — {report.voltage_drop_pct}%")
    print("-" * 65)
    for r in report.results:
        icon = "✓" if r.status == "CUMPLE" else "✗"
        print(f"  [{icon}] {r.parameter}: {r.message}")
    print("-" * 65)
    status = "CUMPLE NOM-001-SEDE-2012" if report.compliant else "NO CUMPLE — REVISAR"
    print(f"  RESULTADO FINAL: {status}")
    print("=" * 65 + "\n")


if __name__ == "__main__":
    circuit = ElectricalCircuit(
        name="Alimentador Tablero TA-01",
        voltage=220,
        current_nominal=45,
        conductor_awg="6",
        conductor_material="Cu",
        insulation="75C",
        circuit_type="feeder",
        length_m=80,
        phases=3,
        ambient_temp_C=40,
        conductors_grouped=6,
        project="EJEMPLO_IPEA",
    )
    report = validate_circuit(circuit)
    print_report(report)
