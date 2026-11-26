from datetime import datetime
import html
import importlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from fastapi import BackgroundTasks, FastAPI, Form, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import config
from lgpd_router import router as lgpd_router

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MES_ANO_REGEX = re.compile(r"^[0-9]{4}_[0-9]{2}$")
PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".png"}

app = FastAPI(title="Central Operacional CEUs SPP")
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
app.include_router(lgpd_router)

SCRIPTS_CATALOG = [
    {
        "id": "anexo_i_p4",
        "label": "Anexo I (P4)",
        "desc": "Relatório Fotográfico de Atividades e Materiais",
        "file": "scripts/gerar_anexo_I_P4.py",
        "output_prefix": "01 - P4 - Anexo I",
    },
    {
        "id": "anexo_ii_p4",
        "label": "Anexo II (P4)",
        "desc": "Planilhas formatadas de Materiais",
        "file": "scripts/gerar_anexo_II_P4.py",
        "output_prefix": "02 - P4 - Anexo II",
    },
    {
        "id": "anexo_iii_p1",
        "label": "Anexo III (P1)",
        "desc": "Relatório Fotográfico das Atividades",
        "file": "scripts/gerar_anexo_III_P1.py",
        "output_prefix": "04 - P1 - Anexo III",
    },
    {
        "id": "anexo_iii_p4",
        "label": "Anexo III (P4)",
        "desc": "Mesclagem de PDFs (Documentação VIL)",
        "file": "scripts/gerar_anexo_III_P4.py",
        "output_prefix": "03 - P4 - Anexo III",
    },
    {
        "id": "anexo_iv_p1",
        "label": "Anexo IV (P1)",
        "desc": "Planilhas formatadas de Frequência",
        "file": "scripts/gerar_anexo_IV_P1.py",
        "output_prefix": "05 - P1 - Anexo IV",
    },
]

PROGRESS_STATE = {
    "is_running": False,
    "current_task": "",
    "logs": [],
    "step": 0,
    "total_steps": len(SCRIPTS_CATALOG),
    "percent": 0,
    "error": None,
    "done": False,
    "selected_labels": [],
}


def _is_valid_mes_ano(mes_ano: str) -> bool:
    return bool(MES_ANO_REGEX.match((mes_ano or "").strip()))


def _resolve_safe_saidas_month(mes_ano: str) -> Path | None:
    """Resolve a pasta do mês estritamente dentro de DIR_SAIDAS."""
    clean_mes = (mes_ano or "").strip()
    if not _is_valid_mes_ano(clean_mes):
        return None
    saidas_root = Path(config.DIR_SAIDAS).resolve()
    month_dir = (saidas_root / clean_mes).resolve()
    if not month_dir.is_relative_to(saidas_root):
        return None
    return month_dir


def _resolve_safe_output_file(mes_ano: str, filename: str) -> Path:
    """Valida e resolve caminho de saída estritamente dentro de DIR_SAIDAS/<mes_ano>."""
    month_dir = _resolve_safe_saidas_month(mes_ano)
    if month_dir is None:
        raise HTTPException(status_code=400, detail="Identificador mes_ano inválido.")

    clean_name = (filename or "").strip()
    if not clean_name or clean_name in (".", "..") or Path(clean_name).name != clean_name:
        raise HTTPException(status_code=400, detail="Nome de arquivo inválido.")

    target = (month_dir / clean_name).resolve()
    if not target.is_relative_to(month_dir):
        raise HTTPException(status_code=400, detail="Caminho fora do diretório permitido.")
    if not target.is_file():
        raise HTTPException(status_code=404, detail="Arquivo de saída não encontrado.")
    return target


def compute_flight_check(mes_ano: str) -> dict:
    """Inspeciona planilhas, fotos, VIL digital, saídas e locks (~$) do mês informado."""
    clean_mes = (mes_ano or "").strip()
    if not _is_valid_mes_ano(clean_mes):
        return {
            "valid": False,
            "mes_ano": clean_mes,
            "error": "Formato inválido. Utilize AAAA_MM (exemplo: 2026_10).",
            "planilhas": {"exists": False, "ok": False, "master_file": None, "xlsx_count": 0, "files": [], "locks": []},
            "fotos": {"exists": False, "ok": False, "total": 0, "ceus": []},
            "vil_digital": {"exists": False, "ok": False, "count": 0, "locks": []},
            "saidas": {"exists": False, "count": 0, "locks": []},
            "locks": [],
            "has_locks": False,
        }

    entradas_root = Path(config.DIR_ENTRADAS).resolve()
    planilhas_dir = (entradas_root / "planilhas" / clean_mes).resolve()
    fotos_dir = (entradas_root / "fotos" / clean_mes).resolve()
    vil_dir = (entradas_root / "vil_digital" / clean_mes).resolve()
    saidas_dir = _resolve_safe_saidas_month(clean_mes)

    # 1. Planilhas
    xlsx_files: list[str] = []
    planilha_locks: list[str] = []
    planilhas_exists = planilhas_dir.is_dir()
    if planilhas_exists:
        for entry in sorted(planilhas_dir.iterdir(), key=lambda p: p.name.lower()):
            if not entry.is_file():
                continue
            if entry.name.startswith("~$"):
                planilha_locks.append(entry.name)
            elif entry.suffix.lower() == ".xlsx":
                xlsx_files.append(entry.name)

    # 2. Fotos por subpasta de CEU
    ceu_folders: list[dict] = []
    total_photos = 0
    fotos_exists = fotos_dir.is_dir()
    if fotos_exists:
        for subdir in sorted((p for p in fotos_dir.iterdir() if p.is_dir()), key=lambda p: p.name.lower()):
            count = 0
            for _, _, files in os.walk(subdir):
                for fname in files:
                    if fname.startswith("~$") or fname.startswith("."):
                        continue
                    if Path(fname).suffix.lower() in PHOTO_EXTENSIONS:
                        count += 1
            ceu_folders.append({"name": subdir.name, "count": count})
            total_photos += count

    # 3. VIL Digital
    vil_count = 0
    vil_locks: list[str] = []
    vil_exists = vil_dir.is_dir()
    if vil_exists:
        for entry in sorted(vil_dir.iterdir(), key=lambda p: p.name.lower()):
            if not entry.is_file():
                continue
            if entry.name.startswith("~$"):
                vil_locks.append(entry.name)
            elif not entry.name.startswith("."):
                vil_count += 1

    # 4. Saídas existentes
    saidas_count = 0
    saidas_locks: list[str] = []
    saidas_exists = saidas_dir is not None and saidas_dir.is_dir()
    if saidas_exists and saidas_dir is not None:
        for entry in sorted(saidas_dir.iterdir(), key=lambda p: p.name.lower()):
            if not entry.is_file():
                continue
            if entry.name.startswith("~$"):
                saidas_locks.append(entry.name)
            elif not entry.name.startswith("."):
                saidas_count += 1

    locks = (
        [{"area": "Planilhas", "name": name} for name in planilha_locks]
        + [{"area": "VIL Digital", "name": name} for name in vil_locks]
        + [{"area": "Saídas", "name": name} for name in saidas_locks]
    )

    return {
        "valid": True,
        "mes_ano": clean_mes,
        "error": None,
        "planilhas": {
            "exists": planilhas_exists,
            "ok": len(xlsx_files) > 0,
            "master_file": xlsx_files[0] if xlsx_files else None,
            "xlsx_count": len(xlsx_files),
            "files": xlsx_files,
            "locks": planilha_locks,
        },
        "fotos": {
            "exists": fotos_exists,
            "ok": total_photos > 0,
            "total": total_photos,
            "ceus": ceu_folders,
        },
        "vil_digital": {
            "exists": vil_exists,
            "ok": vil_count > 0,
            "count": vil_count,
            "locks": vil_locks,
        },
        "saidas": {
            "exists": saidas_exists,
            "count": saidas_count,
            "locks": saidas_locks,
        },
        "locks": locks,
        "has_locks": len(locks) > 0,
    }


def list_outputs(mes_ano: str) -> list[dict]:
    """Lista os arquivos reais gerados em saidas/<mes_ano> ordenados com segurança."""
    month_dir = _resolve_safe_saidas_month(mes_ano)
    if month_dir is None or not month_dir.is_dir():
        return []

    items: list[dict] = []
    for entry in sorted(month_dir.iterdir(), key=lambda p: p.name.lower()):
        if not entry.is_file():
            continue
        if entry.name.startswith("~$") or entry.name.startswith("."):
            continue
        stat = entry.stat()
        ext = entry.suffix.lower()
        items.append(
            {
                "name": entry.name,
                "size_kb": round(stat.st_size / 1024, 1),
                "mtime_str": datetime.fromtimestamp(stat.st_mtime).strftime("%d/%m/%Y %H:%M"),
                "ext": ext,
                "is_docx": ext == ".docx",
                "is_anonymized": "_anonimizado" in entry.stem.lower(),
                "mes_ano": mes_ano.strip(),
            }
        )
    return items


def _progress_hx_trigger(state: str, percent: int, step: int, total: int, refresh_outputs: bool = False) -> str:
    payload: dict = {
        "ceu-progress": {
            "state": state,
            "percent": percent,
            "step": step,
            "total": total,
        }
    }
    if refresh_outputs:
        payload["ceu-refresh-outputs"] = True
    return json.dumps(payload)


def _append_log(line: str) -> None:
    logs = PROGRESS_STATE.setdefault("logs", [])
    logs.append(line)
    if len(logs) > 120:
        del logs[: len(logs) - 120]


def rodar_scripts_background(tasks: list[dict], clean_selected: bool) -> None:
    """Executa em segundo plano apenas os scripts selecionados pelo operador."""
    global PROGRESS_STATE
    importlib.reload(config)

    try:
        os.makedirs(config.DIR_SAIDAS_MES, exist_ok=True)
        if clean_selected:
            prefixes = tuple(t["output_prefix"] for t in tasks)
            for fname in os.listdir(config.DIR_SAIDAS_MES):
                fpath = os.path.join(config.DIR_SAIDAS_MES, fname)
                if not os.path.isfile(fpath):
                    continue
                if fname.startswith(prefixes) and "_anonimizado" not in fname.lower():
                    try:
                        os.unlink(fpath)
                        _append_log(f"> Removida saída anterior: {fname}")
                    except OSError:
                        _append_log(f"> Aviso: arquivo em uso, mantido: {fname}")
    except OSError as exc:
        _append_log(f"> Aviso ao preparar pasta de saídas: {exc}")

    total = len(tasks)
    try:
        for idx, task in enumerate(tasks):
            PROGRESS_STATE["step"] = idx + 1
            PROGRESS_STATE["percent"] = int((idx / total) * 100)
            PROGRESS_STATE["current_task"] = f"Gerando {task['label']}: {task['desc']}"
            _append_log(f"> [{idx + 1}/{total}] Iniciando {task['label']} ({task['file']})")

            process = subprocess.Popen(
                [sys.executable, "-u", task["file"]],
                cwd=BASE_DIR,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )

            output_lines: list[str] = []
            if process.stdout is not None:
                for raw_line in iter(process.stdout.readline, ""):
                    clean_line = raw_line.rstrip()
                    if clean_line:
                        output_lines.append(clean_line)
                        _append_log(clean_line)
            process.wait()

            if process.returncode != 0:
                tail = "\n".join(output_lines[-8:]) if output_lines else "Sem detalhes no stdout."
                PROGRESS_STATE["error"] = f"Erro em {task['label']} (código {process.returncode}): {tail}"
                PROGRESS_STATE["is_running"] = False
                PROGRESS_STATE["done"] = True
                return

            PROGRESS_STATE["percent"] = int(((idx + 1) / total) * 100)

        PROGRESS_STATE["step"] = total
        PROGRESS_STATE["percent"] = 100
        PROGRESS_STATE["current_task"] = "Relatórios selecionados gerados com sucesso."
        PROGRESS_STATE["is_running"] = False
        PROGRESS_STATE["done"] = True
    except Exception as exc:
        PROGRESS_STATE["error"] = f"Erro inesperado na execução: {exc}"
        PROGRESS_STATE["is_running"] = False
        PROGRESS_STATE["done"] = True


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    importlib.reload(config)
    mes = config.MES_ANO
    config_data = {
        "mes_ano": mes,
        "vistoriadores": dict(config.CEU_VISTORIADORES),
    }
    flight = compute_flight_check(mes)
    outputs = list_outputs(mes)
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "request": request,
            "config": config_data,
            "scripts": SCRIPTS_CATALOG,
            "flight": flight,
            "outputs": outputs,
            "progress": PROGRESS_STATE,
        },
    )


@app.get("/api/flight-check", response_class=HTMLResponse)
async def get_flight_check(request: Request, mes_ano: str | None = None):
    target_mes = (mes_ano or "").strip() or config.MES_ANO
    flight = compute_flight_check(target_mes)
    return templates.TemplateResponse(
        request,
        "partials/flight_check.html",
        {"request": request, "flight": flight},
    )


@app.post("/api/save-config", response_class=HTMLResponse)
async def save_config(
    mes_ano: str = Form(...),
    ceu_nomes: list[str] = Form([]),
    ceu_vistoriadores: list[str] = Form([]),
):
    novos_vist: dict[str, str] = {}
    for nome, vist in zip(ceu_nomes, ceu_vistoriadores):
        if nome.strip():
            novos_vist[nome.strip().upper()] = vist.strip()

    try:
        saved = config.save_state(mes_ano.strip(), novos_vist)
        safe_mes = html.escape(saved["mes_ano"])
        body = (
            '<div role="status" class="rounded-lg border px-3 py-2 text-xs font-medium flex items-center gap-2" '
            'style="background: var(--status-ok-bg); color: var(--status-ok-fg); border-color: var(--status-ok-fg);">'
            '<svg class="w-4 h-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">'
            '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/></svg>'
            f'<span>Configurações salvas para <strong class="font-mono">{safe_mes}</strong>.</span>'
            "</div>"
        )
        trigger = json.dumps(
            {
                "ceu-config-saved": {"mes_ano": saved["mes_ano"]},
                "ceu-refresh-flight": True,
                "ceu-refresh-outputs": True,
            }
        )
        return HTMLResponse(content=body, headers={"HX-Trigger": trigger})
    except Exception as exc:
        safe_err = html.escape(str(exc))
        body = (
            '<div role="alert" class="rounded-lg border px-3 py-2 text-xs font-medium flex items-center gap-2" '
            'style="background: var(--status-err-bg); color: var(--status-err-fg); border-color: var(--status-err-fg);">'
            '<svg class="w-4 h-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">'
            '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/></svg>'
            f"<span>Erro ao salvar configurações: {safe_err}</span>"
            "</div>"
        )
        return HTMLResponse(content=body)


@app.post("/api/run-scripts", response_class=HTMLResponse)
async def run_scripts(
    request: Request,
    background_tasks: BackgroundTasks,
    selected_scripts: list[str] = Form([]),
    clean_selected: str = Form(""),
):
    global PROGRESS_STATE

    selected_set = set(selected_scripts)
    tasks = [item for item in SCRIPTS_CATALOG if item["id"] in selected_set]

    if not tasks:
        body = (
            '<div id="console-dock" role="alert" class="rounded-xl border px-3.5 py-2.5 text-xs font-medium flex items-center gap-2" '
            'style="background: var(--status-warn-bg); color: var(--status-warn-fg); border-color: var(--status-warn-fg);">'
            '<svg class="w-4 h-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">'
            '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" '
            'd="M12 9v2m0 4h.01M5.07 19h13.86c1.54 0 2.5-1.67 1.73-3L13.73 4c-.77-1.33-2.69-1.33-3.46 0L3.34 16c-.77 1.33.19 3 1.73 3z"/></svg>'
            "<span>Selecione ao menos um anexo antes de iniciar a geração.</span>"
            "</div>"
        )
        return HTMLResponse(content=body)

    if PROGRESS_STATE.get("is_running"):
        return Response(status_code=204)

    total = len(tasks)
    PROGRESS_STATE = {
        "is_running": True,
        "current_task": f"Preparando execução de {total} anexo(s)...",
        "logs": [f"> Fila iniciada para o mês {config.MES_ANO} ({total} anexo(s))."],
        "step": 0,
        "total_steps": total,
        "percent": 0,
        "error": None,
        "done": False,
        "selected_labels": [t["label"] for t in tasks],
    }

    background_tasks.add_task(rodar_scripts_background, tasks, clean_selected.strip() == "1")

    trigger = _progress_hx_trigger("running", 0, 0, total)
    return templates.TemplateResponse(
        request,
        "partials/progress_console.html",
        {"request": request, "progress": PROGRESS_STATE},
        headers={"HX-Trigger": trigger},
    )


@app.get("/api/progress", response_class=HTMLResponse)
async def get_progress(request: Request):
    percent = PROGRESS_STATE.get("percent", 0)
    step = PROGRESS_STATE.get("step", 0)
    total = PROGRESS_STATE.get("total_steps", 0)

    if PROGRESS_STATE.get("error"):
        trigger = _progress_hx_trigger("error", percent, step, total)
    elif PROGRESS_STATE.get("done"):
        trigger = _progress_hx_trigger("done", 100, total, total, refresh_outputs=True)
    elif PROGRESS_STATE.get("is_running"):
        trigger = _progress_hx_trigger("running", percent, step, total)
    else:
        trigger = _progress_hx_trigger("idle", 0, 0, 0)

    return templates.TemplateResponse(
        request,
        "partials/progress_console.html",
        {"request": request, "progress": PROGRESS_STATE},
        headers={"HX-Trigger": trigger},
    )


@app.get("/api/outputs", response_class=HTMLResponse)
async def get_outputs(request: Request, mes_ano: str | None = None):
    target_mes = (mes_ano or "").strip() or config.MES_ANO
    outputs = list_outputs(target_mes)
    return templates.TemplateResponse(
        request,
        "partials/outputs_list.html",
        {"request": request, "outputs": outputs, "mes_ano": target_mes},
    )


@app.get("/api/download")
async def download_output(mes_ano: str, filename: str):
    target = _resolve_safe_output_file(mes_ano, filename)
    return FileResponse(
        path=str(target),
        filename=target.name,
        media_type="application/octet-stream",
    )


@app.post("/api/open-folder", response_class=HTMLResponse)
async def open_folder(request: Request, mes_ano: str | None = Form(default=None)):
    target_mes = (mes_ano or request.query_params.get("mes_ano") or config.MES_ANO).strip()
    saidas_root = Path(config.DIR_SAIDAS).resolve()
    month_dir = _resolve_safe_saidas_month(target_mes)

    if month_dir is not None and month_dir.is_dir():
        folder_to_open = month_dir
        label = f"saidas/{target_mes}"
    else:
        os.makedirs(saidas_root, exist_ok=True)
        folder_to_open = saidas_root
        label = "saidas"

    if hasattr(os, "startfile"):
        try:
            os.startfile(str(folder_to_open))
        except OSError as exc:
            safe_err = html.escape(str(exc))
            return HTMLResponse(
                f'<span class="text-xs" style="color: var(--status-err-fg);">Falha ao abrir pasta: {safe_err}</span>'
            )

    safe_label = html.escape(label)
    return HTMLResponse(
        f'<span class="text-xs font-mono" style="color: var(--status-ok-fg);">Pasta aberta: {safe_label}</span>'
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8001, reload=True)
