import json
import os
import re
import shutil
import tempfile
import uuid
import pandas as pd

# ==============================================================================
# CONFIGURAÇÕES GLOBAIS E ESTADO PERSISTENTE (config_state.json)
# ==============================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, "config_state.json")
MES_ANO_REGEX = re.compile(r"^[0-9]{4}_[0-9]{2}$")

DEFAULT_MES_ANO = "2026_10"
DEFAULT_VISTORIADORES = {
    "TAIPAS": "Ariadiny Lima",
    "PARQUE DO CARMO": "Ana Beatriz Lima",
    "PINHEIRINHO": "Alexsander Valdez",
    "ARTUR ALVIM": "Heloisa Novais",
}

DIR_ENTRADAS = os.path.join(BASE_DIR, "entradas")
DIR_SAIDAS = os.path.join(BASE_DIR, "saidas")

NOME_PLANILHA_FOTOS = "2026 04 24 - Planilha - Anexo I (P4).xlsx"

# Contadores de tabela e formatação
ANEXO_II_START_TABLE_COUNTER = 1
ANEXO_II_MAX_COLS_PER_TABLE = 5
ANEXO_IV_START_TABLE_COUNTER = 38
ANEXO_IV_MAX_COLS_PER_TABLE = 5


def validate_mes_ano(mes_ano: str) -> str:
    """Valida o formato AAAA_MM para o identificador mensal."""
    value = str(mes_ano or "").strip()
    if not MES_ANO_REGEX.match(value):
        raise ValueError(f"Formato de Mês/Ano inválido: '{value}'. Use AAAA_MM (ex: 2026_10).")
    return value


def _normalize_vistoriadores(vistoriadores: dict | None) -> dict[str, str]:
    """Normaliza o mapeamento CEU -> vistoriador preservando chaves em maiúsculas."""
    if not isinstance(vistoriadores, dict):
        return dict(DEFAULT_VISTORIADORES)
    normalized: dict[str, str] = {}
    for ceu, vist in vistoriadores.items():
        ceu_clean = str(ceu).strip().upper()
        if ceu_clean:
            normalized[ceu_clean] = str(vist).strip()
    return normalized


def _discover_master_spreadsheet(dir_planilhas: str) -> str:
    """Localiza automaticamente a planilha mestre .xlsx ativa na pasta do mês."""
    if os.path.exists(dir_planilhas):
        for fname in sorted(os.listdir(dir_planilhas)):
            if fname.lower().endswith(".xlsx") and not fname.startswith("~"):
                return fname
    return "planilha_nao_encontrada.xlsx"


def load_state() -> dict:
    """Carrega mes_ano e vistoriadores de config_state.json com fallback seguro."""
    mes_ano = DEFAULT_MES_ANO
    vistoriadores = dict(DEFAULT_VISTORIADORES)

    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                candidate_mes = str(raw.get("mes_ano", DEFAULT_MES_ANO)).strip()
                if MES_ANO_REGEX.match(candidate_mes):
                    mes_ano = candidate_mes
                if "vistoriadores" in raw:
                    vistoriadores = _normalize_vistoriadores(raw.get("vistoriadores"))
        except (OSError, json.JSONDecodeError):
            pass

    return {"mes_ano": mes_ano, "vistoriadores": vistoriadores}


def _apply_state(state: dict) -> dict:
    """Atualiza as variáveis globais do módulo para compatibilidade com scripts/*.py."""
    global MES_ANO
    global CEU_VISTORIADORES
    global DIR_PLANILHAS
    global DIR_FOTOS
    global DIR_VIL_DIGITAL
    global DIR_SAIDAS_MES
    global NOME_PLANILHA_MASTER

    MES_ANO = state["mes_ano"]
    CEU_VISTORIADORES = dict(state["vistoriadores"])

    DIR_PLANILHAS = os.path.join(DIR_ENTRADAS, "planilhas", MES_ANO)
    DIR_FOTOS = os.path.join(DIR_ENTRADAS, "fotos", MES_ANO)
    DIR_VIL_DIGITAL = os.path.join(DIR_ENTRADAS, "vil_digital", MES_ANO)
    DIR_SAIDAS_MES = os.path.join(DIR_SAIDAS, MES_ANO)
    NOME_PLANILHA_MASTER = _discover_master_spreadsheet(DIR_PLANILHAS)
    return {"mes_ano": MES_ANO, "vistoriadores": dict(CEU_VISTORIADORES)}


def save_state(mes_ano: str, vistoriadores: dict) -> dict:
    """Valida, persiste em config_state.json e atualiza as variáveis do módulo."""
    clean_mes = validate_mes_ano(mes_ano)
    clean_vist = _normalize_vistoriadores(vistoriadores)
    payload = {
        "mes_ano": clean_mes,
        "vistoriadores": clean_vist,
    }

    tmp_path = os.path.join(BASE_DIR, f".config_state_{uuid.uuid4().hex[:8]}.tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp_path, STATE_FILE)

    return _apply_state(payload)


# Inicializa variáveis globais no import (e em importlib.reload(config))
_apply_state(load_state())


def get_dataframe(filepath, **kwargs):
    """Lê a planilha mesmo se estiver aberta no Excel."""
    try:
        return pd.read_excel(filepath, **kwargs)
    except PermissionError:
        temp_dir = tempfile.gettempdir()
        temp_path = os.path.join(temp_dir, f"temp_planilha_mestre_{uuid.uuid4().hex[:8]}.xlsx")
        shutil.copy2(filepath, temp_path)
        try:
            return pd.read_excel(temp_path, **kwargs)
        finally:
            try:
                os.remove(temp_path)
            except OSError:
                pass
