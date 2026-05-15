#!/usr/bin/env bash
# IPEA Setup Script — EngineeringAI
# Configura el entorno IPEA completo en Linux/Mac

set -e

IPEA_DIR="${HOME}/.pai-engineering"
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

echo "======================================================"
echo "  EngineeringAI — IPEA Setup"
echo "======================================================"
echo "  Proyecto IPEA: ${PROJECT_ROOT}"
echo "  IPEA_DIR:      ${IPEA_DIR}"
echo "======================================================"

# Variables de entorno
export IPEA_DIR="${IPEA_DIR}"
export DA="EngineeringAI"
export TIME_ZONE="America/Cancun"

# Agregar a .bashrc / .zshrc si no existen
add_env_var() {
    local file=$1
    if [ -f "$file" ]; then
        grep -q "IPEA_DIR" "$file" || echo "export IPEA_DIR=\"${IPEA_DIR}\"" >> "$file"
        grep -q "DA=EngineeringAI" "$file" || echo "export DA=\"EngineeringAI\"" >> "$file"
        grep -q "TIME_ZONE=America" "$file" || echo "export TIME_ZONE=\"America/Cancun\"" >> "$file"
        echo "[IPEA] Variables de entorno agregadas a $file"
    fi
}
add_env_var "${HOME}/.bashrc"
add_env_var "${HOME}/.zshrc"

# Crear IPEA_DIR si no existe
mkdir -p "${IPEA_DIR}"/{skills,hooks,history,templates,standards,projects,scripts,datasets}
echo "[IPEA] Directorio ${IPEA_DIR} creado."

# Verificar dependencias
echo ""
echo "--- Verificando dependencias ---"
check_cmd() {
    if command -v "$1" &>/dev/null; then
        echo "  ✓ $1 — $(command -v $1)"
    else
        echo "  ✗ $1 — NO ENCONTRADO"
    fi
}
check_cmd python3
check_cmd pip3
check_cmd git
check_cmd node
check_cmd bun 2>/dev/null || true

# Instalar dependencias Python
echo ""
echo "--- Instalando dependencias Python ---"
REQUIREMENTS="${PROJECT_ROOT}/scripts/python/requirements.txt"
if [ -f "$REQUIREMENTS" ]; then
    pip3 install -r "$REQUIREMENTS" --quiet
    echo "  ✓ Dependencias Python instaladas"
else
    echo "  ⚠ No se encontró requirements.txt en ${REQUIREMENTS}"
fi

# Crear .env si no existe
ENV_FILE="${PROJECT_ROOT}/../../.env"
ENV_TEMPLATE="${PROJECT_ROOT}/../../.env.example"
if [ -f "$ENV_TEMPLATE" ] && [ ! -f "$ENV_FILE" ]; then
    cp "$ENV_TEMPLATE" "$ENV_FILE"
    echo "[IPEA] .env creado desde .env.example — configura tus API keys."
fi

echo ""
echo "======================================================"
echo "  Setup completado."
echo ""
echo "  Uso:"
echo "    python ipea/scripts/python/ipea_cli.py context"
echo "    python ipea/scripts/python/ipea_cli.py electrical --current 30 --awg 10"
echo "    python ipea/skills/electrical/nom_validator.py"
echo "    python ipea/skills/hvac/hvac_calculator.py"
echo "======================================================"
