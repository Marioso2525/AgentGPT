"""
HVAC Calculator — IPEA HVAC Skill
Cálculo de cargas térmicas simplificado y dimensionamiento de equipos.
Referencia: ASHRAE Handbook of Fundamentals.
"""

import math
from dataclasses import dataclass, field
from typing import Literal

ClimateZone = Literal["hot_dry", "hot_humid", "temperate", "cold"]
Orientation = Literal["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


CLIMATE_DESIGN_TEMPS = {
    "hot_dry": {"outdoor_db": 40, "outdoor_wb": 22, "indoor_db": 24, "indoor_rh": 50},
    "hot_humid": {"outdoor_db": 35, "outdoor_wb": 28, "indoor_db": 24, "indoor_rh": 55},
    "temperate": {"outdoor_db": 32, "outdoor_wb": 24, "indoor_db": 22, "indoor_rh": 50},
    "cold": {"outdoor_db": 28, "outdoor_wb": 20, "indoor_db": 22, "indoor_rh": 45},
}

SOLAR_GAIN_W_M2 = {
    "N": 80, "NE": 120, "E": 250, "SE": 300,
    "S": 200, "SW": 300, "W": 250, "NW": 120,
}

U_VALUES_W_M2K = {
    "exterior_wall_insulated": 0.45,
    "exterior_wall_uninsulated": 1.20,
    "roof_insulated": 0.30,
    "roof_uninsulated": 1.50,
    "window_single": 5.80,
    "window_double": 2.80,
    "window_double_lowE": 1.60,
    "floor_slab": 0.80,
}


@dataclass
class Room:
    name: str
    area_m2: float
    height_m: float = 2.7
    occupants: int = 0
    lighting_w_m2: float = 10.0
    equipment_w: float = 0.0
    climate_zone: ClimateZone = "hot_dry"
    window_area_m2: float = 0.0
    window_orientation: Orientation = "S"
    window_type: str = "window_double"
    wall_type: str = "exterior_wall_insulated"
    roof_type: str = "roof_insulated"
    has_roof: bool = False

    @property
    def volume_m3(self) -> float:
        return self.area_m2 * self.height_m

    def calculate_loads(self) -> dict:
        temps = CLIMATE_DESIGN_TEMPS[self.climate_zone]
        delta_t = temps["outdoor_db"] - temps["indoor_db"]

        wall_perimeter = 2 * math.sqrt(self.area_m2) * 4
        wall_area = wall_perimeter * self.height_m - self.window_area_m2
        q_wall = wall_area * U_VALUES_W_M2K[self.wall_type] * delta_t

        q_roof = 0.0
        if self.has_roof:
            q_roof = self.area_m2 * U_VALUES_W_M2K[self.roof_type] * delta_t

        q_window_cond = self.window_area_m2 * U_VALUES_W_M2K.get(self.window_type, 2.8) * delta_t
        q_window_solar = self.window_area_m2 * SOLAR_GAIN_W_M2.get(self.window_orientation, 200) * 0.7

        q_lighting = self.area_m2 * self.lighting_w_m2
        q_equipment = self.equipment_w
        q_occupants_sensible = self.occupants * 75
        q_occupants_latent = self.occupants * 55

        q_infiltration = self.volume_m3 * 0.5 * 1.2 * 1005 * delta_t / 3600

        q_sensible = (q_wall + q_roof + q_window_cond + q_window_solar +
                      q_lighting + q_equipment + q_occupants_sensible + q_infiltration)
        q_latent = q_occupants_latent + (q_infiltration * 0.3)
        q_total = q_sensible + q_latent

        tons_refrigeration = q_total / 3517
        cfm_required = q_total / (1.1 * delta_t) if delta_t > 0 else 0

        return {
            "room": self.name,
            "area_m2": self.area_m2,
            "q_wall_w": round(q_wall, 1),
            "q_roof_w": round(q_roof, 1),
            "q_window_cond_w": round(q_window_cond, 1),
            "q_window_solar_w": round(q_window_solar, 1),
            "q_lighting_w": round(q_lighting, 1),
            "q_equipment_w": round(q_equipment, 1),
            "q_occupants_sensible_w": round(q_occupants_sensible, 1),
            "q_infiltration_w": round(q_infiltration, 1),
            "q_sensible_total_w": round(q_sensible, 1),
            "q_latent_w": round(q_latent, 1),
            "q_total_w": round(q_total, 1),
            "tons_refrigeration_tr": round(tons_refrigeration, 2),
            "cfm_required": round(cfm_required, 0),
            "climate_zone": self.climate_zone,
        }

    def print_report(self):
        loads = self.calculate_loads()
        print(f"\n{'='*60}")
        print(f"  CARGA TÉRMICA — {self.name}")
        print(f"{'='*60}")
        print(f"  Área:              {self.area_m2} m²")
        print(f"  Zona climática:    {self.climate_zone}")
        print(f"  Ocupantes:         {self.occupants}")
        print(f"  {'-'*55}")
        print(f"  Carga muros:       {loads['q_wall_w']:>10.1f} W")
        print(f"  Carga techo:       {loads['q_roof_w']:>10.1f} W")
        print(f"  Ventanas cond.:    {loads['q_window_cond_w']:>10.1f} W")
        print(f"  Ventanas solar:    {loads['q_window_solar_w']:>10.1f} W")
        print(f"  Iluminación:       {loads['q_lighting_w']:>10.1f} W")
        print(f"  Equipos:           {loads['q_equipment_w']:>10.1f} W")
        print(f"  Personas:          {loads['q_occupants_sensible_w']:>10.1f} W")
        print(f"  Infiltraciones:    {loads['q_infiltration_w']:>10.1f} W")
        print(f"  {'-'*55}")
        print(f"  SENSIBLE TOTAL:    {loads['q_sensible_total_w']:>10.1f} W")
        print(f"  LATENTE TOTAL:     {loads['q_latent_w']:>10.1f} W")
        print(f"  TOTAL:             {loads['q_total_w']:>10.1f} W")
        print(f"  {'-'*55}")
        print(f"  TONELADAS REF:     {loads['tons_refrigeration_tr']:>10.2f} TR")
        print(f"  CFM REQUERIDO:     {loads['cfm_required']:>10.0f} CFM")
        print(f"{'='*60}\n")


if __name__ == "__main__":
    sala_conferencias = Room(
        name="Sala de Conferencias",
        area_m2=60,
        height_m=2.8,
        occupants=20,
        lighting_w_m2=12,
        equipment_w=1500,
        climate_zone="hot_dry",
        window_area_m2=15,
        window_orientation="W",
        window_type="window_double_lowE",
        wall_type="exterior_wall_insulated",
        has_roof=True,
    )
    sala_conferencias.print_report()
