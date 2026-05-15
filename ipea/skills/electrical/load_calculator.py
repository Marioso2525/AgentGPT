"""
Load Calculator — IPEA Electrical Skill
Cálculo de cargas eléctricas por circuito y tablero según NOM-001-SEDE-2012.
"""

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

IPEA_ROOT = Path(__file__).resolve().parents[2]

LoadType = Literal["lighting", "receptacles", "motor", "hvac", "special"]


@dataclass
class Load:
    name: str
    load_type: LoadType
    watts: float
    quantity: int = 1
    demand_factor: float = 1.0
    power_factor: float = 1.0

    @property
    def connected_va(self) -> float:
        return self.watts * self.quantity / self.power_factor

    @property
    def demand_va(self) -> float:
        return self.connected_va * self.demand_factor


@dataclass
class PanelSchedule:
    name: str
    voltage: float
    phases: int
    loads: list[Load] = field(default_factory=list)

    def add_load(self, load: Load):
        self.loads.append(load)

    @property
    def total_connected_va(self) -> float:
        return sum(l.connected_va for l in self.loads)

    @property
    def total_demand_va(self) -> float:
        return sum(l.demand_va for l in self.loads)

    @property
    def total_demand_kva(self) -> float:
        return round(self.total_demand_va / 1000, 2)

    @property
    def main_current_a(self) -> float:
        if self.phases == 1:
            return self.total_demand_va / self.voltage
        else:
            return self.total_demand_va / (math.sqrt(3) * self.voltage)

    def get_breaker_size(self) -> int:
        standard_sizes = [15, 20, 30, 40, 50, 60, 70, 80, 90, 100,
                          110, 125, 150, 175, 200, 225, 250, 300, 350, 400]
        current_125 = self.main_current_a * 1.25
        for size in standard_sizes:
            if size >= current_125:
                return size
        return int(math.ceil(current_125 / 50) * 50)

    def print_schedule(self):
        print(f"\n{'='*65}")
        print(f"  TABLERO: {self.name} — {self.voltage}V {'1F' if self.phases==1 else '3F'}")
        print(f"{'='*65}")
        print(f"  {'No.':<4} {'Descripción':<30} {'VA Conex.':<12} {'FD':<6} {'VA Demanda':<12}")
        print(f"  {'-'*60}")
        for i, load in enumerate(self.loads, 1):
            print(
                f"  {i:<4} {load.name:<30} {load.connected_va:<12.0f} "
                f"{load.demand_factor:<6.2f} {load.demand_va:<12.0f}"
            )
        print(f"  {'-'*60}")
        print(f"  {'TOTAL CONECTADA':<36} {self.total_connected_va:<12.0f}")
        print(f"  {'TOTAL DEMANDA':<36} {self.total_demand_va:<12.0f}")
        print(f"  {'TOTAL DEMANDA (kVA)':<36} {self.total_demand_kva:<12.2f}")
        print(f"  {'Corriente principal':<36} {self.main_current_a:<12.2f} A")
        print(f"  {'Interruptor principal':<36} {self.get_breaker_size():<12} A")
        print(f"{'='*65}\n")

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "voltage": self.voltage,
            "phases": self.phases,
            "total_connected_va": self.total_connected_va,
            "total_demand_va": self.total_demand_va,
            "total_demand_kva": self.total_demand_kva,
            "main_current_a": round(self.main_current_a, 2),
            "breaker_size_a": self.get_breaker_size(),
            "loads": [
                {
                    "name": l.name,
                    "type": l.load_type,
                    "connected_va": l.connected_va,
                    "demand_va": l.demand_va,
                }
                for l in self.loads
            ],
        }


if __name__ == "__main__":
    panel = PanelSchedule(name="Tablero General TG-01", voltage=220, phases=3)

    panel.add_load(Load("Iluminación Oficinas", "lighting", watts=3500, quantity=1, demand_factor=1.0))
    panel.add_load(Load("Contactos Oficinas", "receptacles", watts=180, quantity=20, demand_factor=0.5))
    panel.add_load(Load("HVAC Zona Norte", "hvac", watts=7500, quantity=1, demand_factor=1.0, power_factor=0.85))
    panel.add_load(Load("HVAC Zona Sur", "hvac", watts=7500, quantity=1, demand_factor=1.0, power_factor=0.85))
    panel.add_load(Load("Equipo Cómputo", "special", watts=2000, quantity=1, demand_factor=0.8))
    panel.add_load(Load("Motores varios", "motor", watts=1500, quantity=3, demand_factor=0.75, power_factor=0.80))

    panel.print_schedule()

    import json
    print("JSON Export:")
    print(json.dumps(panel.to_dict(), indent=2, ensure_ascii=False))
