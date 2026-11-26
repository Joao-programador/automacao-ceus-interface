"""
Router FastAPI para anonimização facial LGPD em documentos Word (.docx).
Integrado ao servidor principal da Central Operacional CEUs SPP.
"""

import json
import os
import re
import shutil
import tempfile
import urllib.request
import uuid
import zipfile
from pathlib import Path

import cv2
import numpy as np
from fastapi import APIRouter, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse

import config

# ─── Configuração de Diretórios e Cache ──────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
LGPD_DIR = BASE_DIR / "Anonimizador_LGPD"
SESSIONS_DIR = LGPD_DIR / "sessions"
SESSIONS_DIR.mkdir(parents=True, exist_ok=True)

# Cache seguro para o modelo ONNX (sem caracteres especiais/acentos no path)
CACHE_DIR = Path.home() / ".cache" / "anonimizador"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
YUNET_FILE = CACHE_DIR / "face_detection_yunet_2023mar.onnx"
LOCAL_YUNET_FILE = LGPD_DIR / "face_detection_yunet_2023mar.onnx"
YUNET_URL = (
    "https://github.com/opencv/opencv_zoo/raw/main/models/"
    "face_detection_yunet/face_detection_yunet_2023mar.onnx"
)

MES_ANO_RE = re.compile(r"^[0-9]{4}_[0-9]{2}$")
SID_RE = re.compile(r"^[a-f0-9]{12}$")
IMAGE_EXTS = (".png", ".jpg", ".jpeg")

router = APIRouter(prefix="/lgpd", tags=["lgpd"])


# ─── Helpers de Validação e Segurança ────────────────────────────────
def _validate_sid(sid: str) -> Path:
    """Valida formato do ID de sessão e garante que a pasta exista em SESSIONS_DIR."""
    if not SID_RE.fullmatch(sid):
        raise HTTPException(status_code=400, detail="ID de sessão inválido.")
    sessions_root = SESSIONS_DIR.resolve()
    sdir = (sessions_root / sid).resolve()
    if not sdir.is_relative_to(sessions_root) or not sdir.is_dir():
        raise HTTPException(status_code=404, detail="Sessão não encontrada.")
    return sdir


def _validate_mes_ano(mes_ano: str) -> str:
    """Valida estritamente o formato AAAA_MM."""
    val = (mes_ano or "").strip()
    if not MES_ANO_RE.fullmatch(val):
        raise HTTPException(status_code=400, detail="Formato de mês/ano inválido. Use AAAA_MM.")
    return val


def _validate_safe_filename(fname: str, require_docx: bool = False) -> str:
    """Garante nome de arquivo simples sem travessia de diretório."""
    if (
        not fname
        or "/" in fname
        or "\\" in fname
        or ".." in fname
        or Path(fname).name != fname
    ):
        raise HTTPException(status_code=400, detail="Nome de arquivo inválido.")
    if require_docx and not fname.lower().endswith(".docx"):
        raise HTTPException(status_code=400, detail="O arquivo deve possuir extensão .docx.")
    return fname


def _clean_output_filename(original_name: str) -> str:
    """Gera <base_limpa>_anonimizado.docx evitando sufixo duplicado."""
    safe_name = Path(original_name or "documento.docx").name
    base = os.path.splitext(safe_name)[0].strip()
    base = re.sub(r"(?:_anonimizado)+$", "", base, flags=re.IGNORECASE).strip()
    if not base:
        base = "documento"
    return f"{base}_anonimizado.docx"


async def _parse_json_body(request: Request) -> dict:
    """Lê corpo JSON com erro 400 em caso de payload malformado."""
    try:
        body = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Corpo JSON inválido.") from exc
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Objeto JSON esperado.")
    return body


def _safe_extract_zip(docx_path: Path, target_dir: Path) -> None:
    """Extrai conteúdo ZIP do .docx validando todos os caminhos internos."""
    target_root = target_dir.resolve()
    target_root.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(docx_path, "r") as zf:
            for member in zf.infolist():
                member_path = (target_root / member.filename).resolve()
                if not member_path.is_relative_to(target_root):
                    raise HTTPException(
                        status_code=400,
                        detail="O arquivo .docx contém caminhos internos inválidos.",
                    )
            zf.extractall(target_root)
    except zipfile.BadZipFile as exc:
        raise HTTPException(status_code=400, detail="Arquivo .docx inválido ou corrompido.") from exc


# ─── Helpers de Modelo YuNet e Processamento ─────────────────────────
def ensure_model() -> None:
    """Garante que o modelo YuNet ONNX existe no diretório de cache seguro."""
    if not YUNET_FILE.exists():
        if LOCAL_YUNET_FILE.exists():
            shutil.copy2(LOCAL_YUNET_FILE, YUNET_FILE)
        else:
            urllib.request.urlretrieve(YUNET_URL, str(YUNET_FILE))


def detect_faces(detector, img_bgr) -> list[dict]:
    """Detecta rostos com YuNet e retorna círculos iniciais em coordenadas da imagem."""
    h, w = img_bgr.shape[:2]
    if h == 0 or w == 0:
        return []
    detector.setInputSize((w, h))
    _, detections = detector.detect(img_bgr)
    faces = []
    if detections is not None:
        for det in detections:
            x, y, fw, fh = det[0:4].astype(int)
            x, y = max(0, x), max(0, y)
            fw = min(fw, w - x)
            fh = min(fh, h - y)
            if 10 < fw < w * 0.9 and 10 < fh < h * 0.9:
                faces.append({
                    "id": uuid.uuid4().hex[:8],
                    "cx": int(x + fw / 2),
                    "cy": int(y + fh / 2),
                    "r": int(max(fw, fh) * 0.85),
                })
    return faces


def _extract_and_detect(docx_path: Path, sdir: Path) -> list[dict]:
    """Extrai word/media do .docx da sessão e executa detecção facial YuNet."""
    ensure_model()

    extract_dir = sdir / "extracted"
    _safe_extract_zip(docx_path, extract_dir)

    media_dir = extract_dir / "word" / "media"
    detector = cv2.FaceDetectorYN.create(
        str(YUNET_FILE),
        "",
        (320, 320),
        score_threshold=0.5,
        nms_threshold=0.3,
        top_k=50,
    )

    images = []
    if media_dir.exists():
        for fpath in sorted(media_dir.iterdir()):
            if not fpath.is_file() or fpath.suffix.lower() not in IMAGE_EXTS:
                continue
            raw = fpath.read_bytes()
            arr = np.frombuffer(raw, np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_UNCHANGED)
            if img is None or img.size == 0:
                continue

            bgr = img
            if len(img.shape) == 2:
                bgr = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
            elif img.shape[2] == 4:
                bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

            h, w = img.shape[:2]
            faces = detect_faces(detector, bgr)
            images.append({
                "filename": fpath.name,
                "width": w,
                "height": h,
                "circles": faces,
            })

    return images


def _build_anonymized_docx(sdir: Path, images_data: list[dict]) -> Path:
    """Aplica círculos pretos nas imagens em diretório temporário e gera anonimizado.docx."""
    docx_path = sdir / "original.docx"
    if not docx_path.is_file():
        raise HTTPException(status_code=404, detail="Documento original da sessão não encontrado.")

    gen_dir = Path(tempfile.mkdtemp())
    try:
        _safe_extract_zip(docx_path, gen_dir)
        media_dir = (gen_dir / "word" / "media").resolve()

        if isinstance(images_data, list) and media_dir.is_dir():
            for img_info in images_data:
                if not isinstance(img_info, dict):
                    continue
                circles = img_info.get("circles") or []
                fname = img_info.get("filename") or ""
                if not circles or not fname:
                    continue
                if "/" in fname or "\\" in fname or ".." in fname or Path(fname).name != fname:
                    continue

                fpath = (media_dir / fname).resolve()
                if not fpath.is_relative_to(media_dir) or not fpath.is_file():
                    continue

                raw = fpath.read_bytes()
                arr = np.frombuffer(raw, np.uint8)
                img = cv2.imdecode(arr, cv2.IMREAD_UNCHANGED)
                if img is None or img.size == 0:
                    continue

                for c in circles:
                    if not isinstance(c, dict):
                        continue
                    try:
                        cx = int(round(float(c["cx"])))
                        cy = int(round(float(c["cy"])))
                        r = max(1, int(round(float(c["r"]))))
                    except (KeyError, TypeError, ValueError):
                        continue

                    if len(img.shape) == 3 and img.shape[2] == 4:
                        cv2.circle(img, (cx, cy), r, (0, 0, 0, 255), -1)
                    elif len(img.shape) == 2:
                        cv2.circle(img, (cx, cy), r, 0, -1)
                    else:
                        cv2.circle(img, (cx, cy), r, (0, 0, 0), -1)

                ext = fpath.suffix.lower()
                if ext in (".jpg", ".jpeg"):
                    success, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
                else:
                    success, buf = cv2.imencode(".png", img)

                if success:
                    fpath.write_bytes(buf.tobytes())

        output_path = sdir / "anonimizado.docx"
        with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for fp in gen_dir.rglob("*"):
                if fp.is_file():
                    zf.write(fp, fp.relative_to(gen_dir))

        return output_path
    finally:
        shutil.rmtree(gen_dir, ignore_errors=True)


# ─── Rotas LGPD ──────────────────────────────────────────────────────
@router.post("/api/upload")
async def upload(file: UploadFile):
    """Recebe upload de .docx, cria sessão e detecta rostos com YuNet."""
    raw_name = file.filename or ""
    safe_name = Path(raw_name).name
    if not safe_name.lower().endswith(".docx"):
        raise HTTPException(status_code=400, detail="Envie um arquivo com extensão .docx.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="O arquivo enviado está vazio.")

    sid = uuid.uuid4().hex[:12]
    sdir = SESSIONS_DIR / sid
    sdir.mkdir(parents=True, exist_ok=True)

    try:
        docx_path = sdir / "original.docx"
        docx_path.write_bytes(content)
        images = _extract_and_detect(docx_path, sdir)
    except Exception:
        shutil.rmtree(sdir, ignore_errors=True)
        raise

    return {
        "session_id": sid,
        "images": images,
        "original_name": safe_name,
        "source_mes": None,
    }


@router.post("/api/load-output")
async def load_output(request: Request):
    """Carrega um .docx já gerado em saidas/<MES_ANO>/<filename> para uma nova sessão LGPD."""
    body = await _parse_json_body(request)
    mes_ano = _validate_mes_ano(str(body.get("mes_ano") or ""))
    filename = _validate_safe_filename(str(body.get("filename") or ""), require_docx=True)

    saidas_root = Path(config.DIR_SAIDAS).resolve()
    target_path = Path(config.DIR_SAIDAS, mes_ano, filename).resolve()
    if not target_path.is_relative_to(saidas_root):
        raise HTTPException(status_code=400, detail="Caminho de saída inválido.")
    if not target_path.is_file():
        raise HTTPException(status_code=404, detail="Documento não encontrado na pasta de saídas.")

    sid = uuid.uuid4().hex[:12]
    sdir = SESSIONS_DIR / sid
    sdir.mkdir(parents=True, exist_ok=True)

    try:
        docx_path = sdir / "original.docx"
        shutil.copy2(target_path, docx_path)
        images = _extract_and_detect(docx_path, sdir)
    except Exception:
        shutil.rmtree(sdir, ignore_errors=True)
        raise

    return {
        "session_id": sid,
        "images": images,
        "original_name": filename,
        "source_mes": mes_ano,
    }


@router.get("/api/session/{sid}/image/{fname}")
async def serve_image(sid: str, fname: str):
    """Serve imagem extraída da sessão validando ID e nome de arquivo."""
    sdir = _validate_sid(sid)
    safe_fname = _validate_safe_filename(fname)

    media_root = (sdir / "extracted" / "word" / "media").resolve()
    img_path = (media_root / safe_fname).resolve()
    if not img_path.is_relative_to(media_root) or not img_path.is_file():
        raise HTTPException(status_code=404, detail="Imagem não encontrada.")

    return FileResponse(img_path)


@router.post("/api/generate/{sid}")
async def generate(sid: str, request: Request):
    """Aplica tarjas circulares e devolve o .docx anonimizado para download."""
    sdir = _validate_sid(sid)
    body = await _parse_json_body(request)
    images_data = body.get("images", [])
    original_name = str(body.get("original_name") or "documento.docx")

    output_path = _build_anonymized_docx(sdir, images_data)
    out_name = _clean_output_filename(original_name)

    return FileResponse(
        output_path,
        filename=out_name,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@router.post("/api/save-to-month/{sid}")
async def save_to_month(sid: str, request: Request):
    """Reconstrói o .docx anonimizado e salva diretamente em saidas/<MES_ANO>/."""
    sdir = _validate_sid(sid)
    body = await _parse_json_body(request)
    images_data = body.get("images", [])
    original_name = str(body.get("original_name") or "documento.docx")

    raw_mes = str(body.get("mes_ano") or "").strip()
    target_mes = _validate_mes_ano(raw_mes if raw_mes else str(config.MES_ANO))

    output_path = _build_anonymized_docx(sdir, images_data)
    out_name = _clean_output_filename(original_name)

    saidas_root = Path(config.DIR_SAIDAS).resolve()
    dest_dir = Path(config.DIR_SAIDAS, target_mes).resolve()
    if not dest_dir.is_relative_to(saidas_root):
        raise HTTPException(status_code=400, detail="Diretório de destino inválido.")

    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = (dest_dir / out_name).resolve()
    if not dest_path.is_relative_to(dest_dir):
        raise HTTPException(status_code=400, detail="Nome de arquivo de destino inválido.")

    shutil.copy2(output_path, dest_path)

    return JSONResponse(
        content={"ok": True, "saved_name": out_name, "mes_ano": target_mes},
        headers={"HX-Trigger": json.dumps({"ceu-refresh-outputs": True})},
    )
