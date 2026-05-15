"""
Hydraulic Calculator — IPEA Hydrosanitary Skill
Cálculo hidráulico: unidades de gasto, diámetros de tuberías, presiones.
Referencia: NOM-002-CNA y criterios Hunter.
"""

import math
from dataclasses import dataclass, field
from typing import Literal

FixtureType = Literal["wc_flush", "wc_tank", "lavabo", "regadera", "tina",
                      "fregadero", "lavatrastos", "urinal", "bebedero"]

FIXTURE_UNITS = {
    "wc_flush":    {"private": 6, "public": 8, "flow_lpm": 6.0},
    "wc_tank":     {"private": 3, "public": 5, "flow_lpm": 4.0},
    "lavabo":      {"private": 1, "public": 2, "flow_lpm": 4.5},
    "regadera":    {"private": 2, "public": 2, "flow_lpm": 8.0},
    "tina":        {"private": 2, "public": 4, "flow_lpm": 12.0},
    "fregadero":   {"private": 2, "public": 4, "flow_lpm": 8.0},
    "lavatrastos": {"private": 2, "public": 4, "flow_lpm": 8.0},
    "urinal":      {"private": 5, "public": 5, "flow_lpm": 5.0},
    "bebedero":    {"private": 1, "public": 1, "flow_lpm": 2.0},
}

HAZEN_WILLIAMS_C = {
    "PVC": 140, "CPVC": 140, "cobre": 130,
    "galvanizado": 100, "hdpe": 150, "acero": 100,
}


def hunter_demand_lps(total_fu: int) -> float:
    if total_fu <= 0:
        return 0.0
    if total_fu <= 3:
        return total_fu * 0.05
    elif total_fu <= 6:
        return 0.15 + (total_fu - 3) * 0.03
    elif total_fu <= 12:
        return 0.24 + (total_fu - 6) * 0.025
    elif total_fu <= 27:
        return 0.39 + (total_fu - 12) * 0.02
    elif total_fu <= 240:
        return 0.69 + (total_fu - 27) * 0.0095
    elif total_fu <= 600:
        return 2.7 + (total_fu - 240) * 0.006
    else:
        return 4.86 + (total_fu - 600) * 0.003


def hazen_williams_diameter_mm(
    flow_lps: float,
    length_m: float,
    head_loss_m: float,
    c_factor: int = 140,
) -> float:
    if flow_lps <= 0 or head_loss_m <= 0:
        return 0.0
    s = head_loss_m / length_m
    q_m3s = flow_lps / 1000
    d_m = (q_m3s / (0.2785 * c_factor * math.sqrt(s))) ** (1 / 2.63)
    return d_m * 1000


def velocity_mps(flow_lps: float, diameter_mm: float) -> float:
    if diameter_mm <= 0:
        return 0.0
    a = math.pi * (diameter_mm / 1000 / 2) ** 2
    return (flow_lps / 1000) / a


def standard_diameter_mm(calculated_mm: float) -> int:
    standards = [13, 19, 25, 32, 38, 50, 63, 75, 100, 125, 150, 200]
    for d in standards:
        if d >= calculated_mm:
            return d
    return standards[-1]


@dataclass
class Fixture:
    type: FixtureType
    quantity: int = 1
    use: str = "public"

    @property
    def units(self) -> int:
        return FIXTURE_UNITS[self.type][self.use] * self.quantity

    @property
    def flow_lpm(self) -> float:
        return FIXTURE_UNITS[self.type]["flow_lpm"] * self.quantity


@dataclass
class HydraulicBranch:
    name: str
    fixtures: list[Fixture] = field(default_factory=list)
    length_m: float = 10.0
    available_pressure_mca: float = 10.0
    pipe_material: str = "PVC"

    @property
    def total_fu(self) -> int:
        return sum(f.units for f in self.fixtures)

    @property
    def demand_lps(self) -> float:
        return hunter_demand_lps(self.total_fu)

    def calculate(self) -> dict:
        q = self.demand_lps
        c = HAZEN_WILLIAMS_C.get(self.pipe_material, 140)
        d_calc = hazen_williams_diameter_mm(q, self.length_m, self.available_pressure_mca * 0.5, c)
        d_std = standard_diameter_mm(d_calc)
        v = velocity_mps(q, d_std)
        v_ok = 0.6 <= v <= 3.0

        return {
            "branch": self.name,
            "total_fu": self.total_fu,
            "demand_lps": round(q, 4),
            "demand_lpm": round(q * 60, 2),
            "diameter_calc_mm": round(d_calc, 1),
            "diameter_std_mm": d_std,
            "velocity_mps": round(v, 2),
            "velocity_ok": v_ok,
            "material": self.pipe_material,
        }

    def print_report(self):
        r = self.calculate()
        print(f"\n{'='*55}")
        print(f"  CÁLCULO HIDRÁULICO — {self.name}")
        print(f"{'='*55}")
        print(f"  Unidades de gasto: {r['total_fu']} UG")
        print(f"  Demanda (Hunter):  {r['demand_lps']} lps  |  {r['demand_lpm']} lpm")
        print(f"  Diámetro calc:     {r['diameter_calc_mm']} mm")
        print(f"  Diámetro comercial:{r['diameter_std_mm']} mm")
        print(f"  Velocidad:         {r['velocity_mps']} m/s  {'✓' if r['velocity_ok'] else '✗ FUERA DE RANGO'}")
        print(f"  Material:          {r['material']}")
        print(f"{'='*55}\n")


if __name__ == "__main__":
    branch = HydraulicBranch(
        name="Ramal Sanitarios Piso 3",
        fixtures=[
            Fixture("wc_flush", quantity=4, use="public"),
            Fixture("lavabo", quantity=4, use="public"),
            Fixture("urinal", quantity=2, use="public"),
        ],
        length_m=25,
        available_pressure_mca=15,
        pipe_material="PVC",
    )
    branch.print_report()
