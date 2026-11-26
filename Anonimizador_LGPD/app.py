"""
Anonimizador LGPD — App Web para anonimização facial em documentos Word.
FastAPI + Alpine.js + Tailwind CSS (100% Python, zero Node.js)
"""

import os
import zipfile
import tempfile
import shutil
import uuid
import urllib.request
import webbrowser
import threading
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, UploadFile, Request
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.templating import Jinja2Templates
import uvicorn

# ─── Configuração de Diretórios e Cache ──────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
SESSIONS_DIR = BASE_DIR / "sessions"
TEMPLATES_DIR = BASE_DIR / "templates"
SESSIONS_DIR.mkdir(exist_ok=True)

# Cache seguro para o modelo ONNX (sem caracteres especiais/acentos no path)
CACHE_DIR = Path.home() / ".cache" / "anonimizador"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
YUNET_FILE = CACHE_DIR / "face_detection_yunet_2023mar.onnx"
YUNET_URL = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"

# ─── FastAPI ─────────────────────────────────────────────────────────
app = FastAPI(title="Anonimizador LGPD")


# ─── Helpers ─────────────────────────────────────────────────────────
def ensure_model():
    """Garante que o modelo existe no diretório de cache seguro."""
    if not YUNET_FILE.exists():
        # Se existir na pasta do app, copia para o cache
        local_model = BASE_DIR / "face_detection_yunet_2023mar.onnx"
        if local_model.exists():
            shutil.copy2(local_model, YUNET_FILE)
        else:
            print("Baixando modelo YuNet...")
            urllib.request.urlretrieve(YUNET_URL, str(YUNET_FILE))
            print("Modelo pronto no cache.")


def detect_faces(detector, img_bgr):
    h, w = img_bgr.shape[:2]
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


# ─── Rotas ───────────────────────────────────────────────────────────
@app.get("/")
async def index():
    return FileResponse(TEMPLATES_DIR / "index.html")


@app.post("/api/upload")
async def upload(file: UploadFile):
    ensure_model()

    sid = uuid.uuid4().hex[:12]
    sdir = SESSIONS_DIR / sid
    sdir.mkdir(parents=True, exist_ok=True)

    docx_path = sdir / "original.docx"
    content = await file.read()
    docx_path.write_bytes(content)

    extract_dir = sdir / "extracted"
    with zipfile.ZipFile(docx_path, "r") as zf:
        zf.extractall(extract_dir)

    media_dir = extract_dir / "word" / "media"

    detector = cv2.FaceDetectorYN.create(
        str(YUNET_FILE), "", (320, 320),
        score_threshold=0.5, nms_threshold=0.3, top_k=50,
    )

    images = []
    if media_dir.exists():
        for fpath in sorted(media_dir.iterdir()):
            if fpath.suffix.lower() not in (".png", ".jpg", ".jpeg"):
                continue
            raw = fpath.read_bytes()
            arr = np.frombuffer(raw, np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_UNCHANGED)
            if img is None:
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

    return {"session_id": sid, "images": images, "original_name": file.filename}


@app.get("/api/session/{sid}/image/{fname}")
async def serve_image(sid: str, fname: str):
    path = SESSIONS_DIR / sid / "extracted" / "word" / "media" / fname
    if not path.exists():
        return JSONResponse({"error": "not found"}, 404)
    return FileResponse(path)


@app.post("/api/generate/{sid}")
async def generate(sid: str, request: Request):
    body = await request.json()
    images_data = body.get("images", [])
    original_name = body.get("original_name", "documento.docx")

    sdir = SESSIONS_DIR / sid
    docx_path = sdir / "original.docx"

    gen_dir = Path(tempfile.mkdtemp())
    try:
        with zipfile.ZipFile(docx_path, "r") as zf:
            zf.extractall(gen_dir)

        media_dir = gen_dir / "word" / "media"

        for img_info in images_data:
            circles = img_info.get("circles", [])
            if not circles:
                continue
            fpath = media_dir / img_info["filename"]
            if not fpath.exists():
                continue

            raw = fpath.read_bytes()
            arr = np.frombuffer(raw, np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_UNCHANGED)
            if img is None:
                continue

            for c in circles:
                cx, cy, r = int(c["cx"]), int(c["cy"]), int(c["r"])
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

        base = os.path.splitext(original_name)[0]
        return FileResponse(
            output_path,
            filename=f"{base}_anonimizado.docx",
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    finally:
        shutil.rmtree(gen_dir, ignore_errors=True)


# ─── Inicialização ───────────────────────────────────────────────────
def _open_browser():
    import time
    time.sleep(1.5)
    webbrowser.open("http://127.0.0.1:8000")


if __name__ == "__main__":
    threading.Thread(target=_open_browser, daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)
