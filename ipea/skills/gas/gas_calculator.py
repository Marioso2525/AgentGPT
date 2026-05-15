"""
Gas System Calculator — IPEA Gas Skill
Dimensionamiento de redes de gas LP y Natural según criterios de presión y gasto.
"""

import math
from dataclasses import dataclass, field
from typing import Literal

GasType = Literal["LP", "Natural"]
ApplianceType = Literal["estufa", "calentador", "horno", "secadora", "caldera", "generador"]

GAS_PROPERTIES = {
    "LP": {
        "heating_value_kcal_m3": 26350,
        "density_kg_m3": 2.0,
        "specific_gravity": 1.55,
        "operating_pressure_kpa": 2.8,
    },
    "Natural": {
        "heating_value_kcal_m3": 8500,
        "density_kg_m3": 0.73,
        "specific_gravity": 0.60,
        "operating_pressure_kpa": 1.74,
    },
}

APPLIANCE_CONSUMPTION = {
    "estufa": {"kcal_h": 4800, "description": "Estufa doméstica 4 quemadores"},
    "calentador": {"kcal_h": 8000, "description": "Calentador de agua doméstico"},
    "horno": {"kcal_h": 10000, "description": "Horno industrial"},
    "secadora": {"kcal_h": 5000, "description": "Secadora de ropa"},
    "caldera": {"kcal_h": 50000, "description": "Caldera industrial pequeña"},
    "generador": {"kcal_h": 30000, "description": "Generador eléctrico"},
}

PIPE_SCHEDULE_40_MM = [13, 19, 25, 32, 38, 50, 63, 75, 100]


def flow_m3h(total_kcal_h: float, gas_type: GasType) -> float:
    hv = GAS_PROPERTIES[gas_type]["heating_value_kcal_m3"]
    return total_kcal_h / hv


def spitzglass_diameter_mm(
    flow_m3h: float,
    length_m: float,
    pressure_drop_kpa: float,
    specific_gravity: float,
    inlet_pressure_kpa: float,
) -> float:
    p1 = inlet_pressure_kpa
    p2 = p1 - pressure_drop_kpa
    if p2 <= 0:
        return 0.0

    d5 = (
        (flow_m3h ** 2 * specific_gravity * length_m)
        / (0.00354 * ((p1 ** 2 - p2 ** 2) / (p1 + p2)))
    )
    d_m = d5 ** (1 / 5)
    return d_m * 1000 if d_m < 1 else 0.0


def velocity_m_s(flow_m3h: float, diameter_mm: float, pressure_kpa: float) -> float:
    d_m = diameter_mm / 1000
    area = math.pi * (d_m / 2) ** 2
    flow_m3s = flow_m3h / 3600
    return flow_m3s / area if area > 0 else 0.0


def select_pipe_diameter(calc_mm: float) -> int:
    for d in PIPE_SCHEDULE_40_MM:
        if d >= calc_mm:
            return d
    return PIPE_SCHEDULE_40_MM[-1]


@dataclass
class GasAppliance:
    type: ApplianceType
    quantity: int = 1
    diversity_factor: float = 1.0

    @property
    def consumption_kcal_h(self) -> float:
        return APPLIANCE_CONSUMPTION[self.type]["kcal_h"] * self.quantity * self.diversity_factor


@dataclass
class GasSegment:
    name: str
    gas_type: GasType
    appliances: list[GasAppliance] = field(default_factory=list)
    length_m: float = 10.0
    max_pressure_drop_pct: float = 10.0

    @property
    def total_kcal_h(self) -> float:
        return sum(a.consumption_kcal_h for a in self.appliances)

    @property
    def total_flow_m3h(self) -> float:
        return flow_m3h(self.total_kcal_h, self.gas_type)

    def calculate(self) -> dict:
        props = GAS_PROPERTIES[self.gas_type]
        p_op = props["operating_pressure_kpa"]
        sg = props["specific_gravity"]
        dp_max = p_op * self.max_pressure_drop_pct / 100

        q = self.total_flow_m3h
        d_calc = spitzglass_diameter_mm(q, self.length_m, dp_max, sg, p_op)
        d_std = select_pipe_diameter(d_calc)
        v = velocity_m_s(q, d_std, p_op)
        v_ok = v <= 20.0

        return {
            "segment": self.name,
            "gas_type": self.gas_type,
            "total_kcal_h": round(self.total_kcal_h, 0),
            "total_flow_m3h": round(q, 4),
            "diameter_calc_mm": round(d_calc, 1),
            "diameter_std_mm": d_std,
            "velocity_mps": round(v, 2),
            "velocity_ok": v_ok,
            "operating_pressure_kpa": p_op,
            "max_pressure_drop_kpa": round(dp_max, 3),
        }

    def print_report(self):
        r = self.calculate()
        print(f"\n{'='*58}")
        print(f"  CÁLCULO GAS {self.gas_type} — {self.name}")
        print(f"{'='*58}")
        print(f"  Gas:               {r['gas_type']}")
        print(f"  Consumo total:     {r['total_kcal_h']:.0f} kcal/h")
        print(f"  Gasto:             {r['total_flow_m3h']} m³/h")
        print(f"  Diámetro calc:     {r['diameter_calc_mm']} mm")
        print(f"  Diámetro comercial:{r['diameter_std_mm']} mm (Ced. 40)")
        print(f"  Velocidad:         {r['velocity_mps']} m/s  {'✓' if r['velocity_ok'] else '✗ EXCEDE 20 m/s'}")
        print(f"  Presión operación: {r['operating_pressure_kpa']} kPa")
        print(f"  Caída máx. perm.:  {r['max_pressure_drop_kpa']} kPa")
        print(f"{'='*58}\n")


if __name__ == "__main__":
    segment = GasSegment(
        name="Red principal cocina restaurante",
        gas_type="LP",
        appliances=[
            GasAppliance("estufa", quantity=3, diversity_factor=0.9),
            GasAppliance("horno", quantity=2, diversity_factor=0.8),
            GasAppliance("calentador", quantity=1, diversity_factor=1.0),
        ],
        length_m=30,
        max_pressure_drop_pct=10,
    )
    segment.print_report()
