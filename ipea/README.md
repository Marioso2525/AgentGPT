# IPEA — Personal AI Infrastructure for Engineering

**EngineeringAI** — Infraestructura AI profesional para ingeniería MEP

## Estructura

```
ipea/
├── skills/
│   ├── electrical/       → NOM-001-SEDE-2012, caída tensión, cargas
│   ├── hvac/             → Cargas térmicas ASHRAE
│   ├── hydrosanitary/    → Cálculo hidráulico Hunter
│   ├── gas/              → Dimensionamiento LP/Natural (Spitzglass)
│   ├── revit/            → (Fase 4 — BIM)
│   ├── cad/              → QA/QC layers, bloques, nomenclatura
│   └── documentation/    → Generación de memorias
├── hooks/
│   ├── security_validator.py       → Bloquea operaciones destructivas
│   ├── history_system.py           → Memoria técnica persistente
│   └── engineering_context_loader.py → Carga contexto al iniciar
├── history/
│   ├── calculations/     → JSON de cada cálculo ejecutado
│   ├── decisions/        → Decisiones técnicas registradas
│   └── ...
├── templates/
│   └── reports/          → Memorias generadas (Markdown/Word)
├── standards/
│   └── NOM-001-SEDE/
│       └── tables.json   → Tablas ampacidad, factores de corrección
└── scripts/
    ├── python/
    │   ├── ipea_cli.py         → CLI principal
    │   ├── doc_generator.py    → Generador de memorias
    │   └── requirements.txt    → Dependencias
    └── bash/
        └── setup_ipea.sh       → Script de instalación
```

## Inicio rápido

```bash
# Setup completo
bash ipea/scripts/bash/setup_ipea.sh

# Instalar dependencias Python
pip install -r ipea/scripts/python/requirements.txt

# Ver contexto IPEA
python ipea/scripts/python/ipea_cli.py context

# Establecer proyecto activo
python ipea/scripts/python/ipea_cli.py project "EDIFICIO_A" electrical --client "Cliente SA"

# Calcular caída de tensión + validar NOM-001-SEDE-2012
python ipea/scripts/python/ipea_cli.py electrical \
  --name "Alimentador TG-01" \
  --voltage 220 \
  --current 45 \
  --awg 6 \
  --length 80 \
  --phases 3 \
  --material Cu \
  --insulation 75C \
  --temp 40 \
  --grouped 6 \
  --circuit-type feeder \
  --project "EDIFICIO_A"

# Carga térmica HVAC
python ipea/scripts/python/ipea_cli.py hvac \
  --name "Sala Conferencias" \
  --area 60 \
  --occupants 20 \
  --lighting 12 \
  --equipment 1500 \
  --zone hot_dry \
  --windows 15 \
  --orientation W \
  --roof

# Ver historial de cálculos
python ipea/scripts/python/ipea_cli.py history --discipline electrical --limit 5

# Ejecutar directamente cada skill
python ipea/skills/electrical/nom_validator.py
python ipea/skills/electrical/load_calculator.py
python ipea/skills/hvac/hvac_calculator.py
python ipea/skills/hydrosanitary/hydraulic_calculator.py
python ipea/skills/gas/gas_calculator.py
python ipea/skills/cad/qa_validator.py

# Generar memoria de cálculo
python ipea/scripts/python/doc_generator.py
```

## Módulos por Disciplina

| Skill | Archivo | Capacidades |
|-------|---------|-------------|
| Eléctrico | `skills/electrical/nom_validator.py` | Ampacidad, caída tensión, protección — NOM-001-SEDE-2012 |
| Eléctrico | `skills/electrical/voltage_drop.py` | Workflow completo + historial |
| Eléctrico | `skills/electrical/load_calculator.py` | Cargas, tableros, interruptores |
| HVAC | `skills/hvac/hvac_calculator.py` | Cargas térmicas, TR, CFM — ASHRAE |
| Hidrosanitario | `skills/hydrosanitary/hydraulic_calculator.py` | UG Hunter, diámetros, velocidades |
| Gas | `skills/gas/gas_calculator.py` | Gasto, Spitzglass, LP/Natural |
| CAD QA | `skills/cad/qa_validator.py` | Layers, bloques, nomenclatura DXF |
| Documentos | `scripts/python/doc_generator.py` | Memorias Markdown/Word |

## Roadmap

- [x] Fase 1 — Infraestructura base (hooks, historial, contexto)
- [x] Fase 2 — Ingeniería eléctrica + NOM-001-SEDE-2012
- [x] Fase 3 — HVAC, Hidrosanitario, Gas
- [x] Fase 3b — CAD QA/QC
- [ ] Fase 4 — Revit/BIM Dynamo scripts
- [ ] Fase 5 — Vector database + semantic memory
- [ ] Fase 5b — Multi-agent orchestration
