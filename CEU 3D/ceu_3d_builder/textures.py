"""Procedural PBR PNG texture generator (NumPy + Pillow) for glTF-compatible materials.

Generates BaseColor (sRGB), Normal (OpenGL Y+), and ORM (R=AO, G=Roughness, B=Metallic)
plus crisp architectural markings (indoor/outdoor sport courts, pool tiles, CEU totem).
"""

import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import spec


def _value_noise(h, w, cell=32, seed=42):
    rng = np.random.default_rng(seed)
    gh = max(2, h // cell + 2)
    gw = max(2, w // cell + 2)
    grid = rng.random((gh, gw), dtype=np.float32)
    # Tileable wrap
    grid[-1, :] = grid[0, :]
    grid[:, -1] = grid[:, 0]
    y = np.linspace(0, gh - 1 - 1e-4, h, dtype=np.float32)
    x = np.linspace(0, gw - 1 - 1e-4, w, dtype=np.float32)
    yi = np.floor(y).astype(np.int32)
    xi = np.floor(x).astype(np.int32)
    yf = (y - yi)[:, None]
    xf = (x - xi)[None, :]
    # Smoothstep
    yf = yf * yf * (3.0 - 2.0 * yf)
    xf = xf * xf * (3.0 - 2.0 * xf)
    c00 = grid[yi[:, None], xi[None, :]]
    c10 = grid[yi[:, None] + 1, xi[None, :]]
    c01 = grid[yi[:, None], xi[None, :] + 1]
    c11 = grid[yi[:, None] + 1, xi[None, :] + 1]
    top = c00 * (1.0 - xf) + c01 * xf
    bot = c10 * (1.0 - xf) + c11 * xf
    return top * (1.0 - yf) + bot * yf


def _fbm(h, w, seed=42):
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.55
    for i, cell in enumerate((64, 32, 16, 8)):
        acc += amp * _value_noise(h, w, cell=cell, seed=seed + i * 17)
        amp *= 0.5
    acc = (acc - acc.min()) / max(1e-6, acc.max() - acc.min())
    return acc


def _height_to_normal(height, strength=2.0):
    # OpenGL tangent space normal map (Y+)
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # Y+ OpenGL
    nz = np.ones_like(height)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= norm
    ny /= norm
    nz /= norm
    rgb = np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def _save_rgb(arr, name):
    path = os.path.join(spec.TEXTURE_DIR, name)
    Image.fromarray(arr.astype(np.uint8), mode="RGB").save(path, optimize=True)
    return path


def _save_orm(ao, rough, metal, name):
    rgb = np.stack([
        np.clip(ao * 255.0, 0, 255),
        np.clip(rough * 255.0, 0, 255),
        np.clip(metal * 255.0, 0, 255),
    ], axis=-1).astype(np.uint8)
    return _save_rgb(rgb, name)


def _generate_concrete(size=512):
    n1 = _fbm(size, size, seed=101)
    n2 = _fbm(size, size, seed=202)
    # Architectural formwork seams (4x2 panels)
    seam = np.ones((size, size), dtype=np.float32)
    for y in range(0, size, size // 4):
        seam[max(0, y - 1):min(size, y + 2), :] = 0.86
    for x in range(0, size, size // 2):
        seam[:, max(0, x - 1):min(size, x + 2)] = 0.88
    # Tie-rod subtle dots
    for y in range(size // 8, size, size // 4):
        for x in range(size // 4, size, size // 2):
            yy, xx = np.ogrid[:size, :size]
            mask = (yy - y) ** 2 + (xx - x) ** 2 <= 9
            seam[mask] = 0.78

    base = np.zeros((size, size, 3), dtype=np.float32)
    tone = (0.81 + (n1 - 0.5) * 0.08 + (n2 - 0.5) * 0.04) * seam
    base[..., 0] = tone * 244
    base[..., 1] = tone * 240
    base[..., 2] = tone * 233
    _save_rgb(np.clip(base, 30, 240), "T_Concrete_BC.png")

    height = n1 * 0.6 + n2 * 0.4 - (1.0 - seam) * 0.7
    _save_rgb(_height_to_normal(height, strength=2.2), "T_Concrete_N.png")

    ao = 0.88 + 0.12 * seam
    rough = np.clip(0.76 + (n2 - 0.5) * 0.18, 0.55, 0.94)
    metal = np.zeros((size, size), dtype=np.float32)
    _save_orm(ao, rough, metal, "T_Concrete_ORM.png")


def _generate_plaza(size=512):
    n = _fbm(size, size, seed=303)
    grid = np.ones((size, size), dtype=np.float32)
    step = size // 4
    for i in range(0, size, step):
        grid[i:i + 2, :] = 0.82
        grid[:, i:i + 2] = 0.82
    # Alternating subtle paver brightness per tile
    yy, xx = np.indices((size, size))
    tile_var = ((yy // step + xx // step) % 2) * 0.025
    tone = (0.76 + tile_var + (n - 0.5) * 0.07) * grid
    bc = np.stack([tone * 238, tone * 234, tone * 226], axis=-1)
    _save_rgb(np.clip(bc, 30, 238), "T_Plaza_BC.png")

    height = n * 0.5 - (1.0 - grid) * 0.8
    _save_rgb(_height_to_normal(height, strength=2.0), "T_Plaza_N.png")
    _save_orm(0.85 + 0.15 * grid, np.clip(0.80 + (n - 0.5) * 0.15, 0.60, 0.95), np.zeros((size, size)), "T_Plaza_ORM.png")


def _generate_grass(size=512):
    n1 = _fbm(size, size, seed=404)
    n2 = _fbm(size, size, seed=505)
    bc = np.zeros((size, size, 3), dtype=np.float32)
    bc[..., 0] = 68 + n1 * 34 + n2 * 14
    bc[..., 1] = 112 + n1 * 42 + n2 * 18
    bc[..., 2] = 52 + n1 * 22
    _save_rgb(np.clip(bc, 30, 220), "T_Grass_BC.png")
    _save_rgb(_height_to_normal(n2, strength=3.0), "T_Grass_N.png")


def _generate_wood(size=512):
    n = _fbm(size, size, seed=606)
    yy, xx = np.indices((size, size))
    grain = 0.5 + 0.5 * np.sin((xx * 0.25 + n * 14.0))
    plank = np.ones((size, size), dtype=np.float32)
    for y in range(0, size, size // 6):
        plank[y:y + 2, :] = 0.72
    t = (0.72 + grain * 0.22 + (n - 0.5) * 0.12) * plank
    bc = np.stack([t * 172, t * 116, t * 68], axis=-1)
    _save_rgb(np.clip(bc, 35, 225), "T_Wood_BC.png")
    _save_orm(0.85 + 0.15 * plank, np.clip(0.62 + (1 - grain) * 0.18, 0.45, 0.85), np.zeros((size, size)), "T_Wood_ORM.png")


def _generate_pool_tiles(size=512):
    n = _fbm(size, size, seed=707)
    step = size // 16
    grout = np.ones((size, size), dtype=np.float32)
    for i in range(0, size, step):
        grout[i:i + 2, :] = 0.88
        grout[:, i:i + 2] = 0.88
    yy, xx = np.indices((size, size))
    tile_jit = (((yy // step) * 7 + (xx // step) * 13) % 5) * 0.02
    bc = np.zeros((size, size, 3), dtype=np.float32)
    bc[..., 0] = (52 + tile_jit * 180 + n * 14) * grout
    bc[..., 1] = (145 + tile_jit * 220 + n * 18) * grout
    bc[..., 2] = (196 + tile_jit * 180 + n * 15) * grout
    # Grout lines slightly lighter
    grout_mask = grout < 0.95
    bc[grout_mask] = [205, 226, 236]
    _save_rgb(np.clip(bc, 30, 240), "T_Pool_Tiles_BC.png")


def _generate_water_normal(size=512):
    n1 = _fbm(size, size, seed=808)
    n2 = _fbm(size, size, seed=809)
    yy, xx = np.indices((size, size))
    ripples = np.sin(xx * 0.12 + n1 * 4.0) * 0.35 + np.cos(yy * 0.15 + n2 * 4.0) * 0.35 + (n1 - 0.5) * 0.6
    _save_rgb(_height_to_normal(ripples, strength=2.6), "T_Water_N.png")


def _draw_court(filename, outer_rgb, inner_rgb, line_rgb=(242, 242, 238)):
    w, h = 1024, 512
    img = Image.new("RGB", (w, h), outer_rgb)
    draw = ImageDraw.Draw(img)
    # Subtle grain noise blended later
    pad_x, pad_y = 92, 64
    x0, y0, x1, y1 = pad_x, pad_y, w - pad_x, h - pad_y
    draw.rectangle([x0, y0, x1, y1], fill=inner_rgb, outline=line_rgb, width=5)

    cx, cy = w // 2, h // 2
    # Center line & center circle
    draw.line([(cx, y0), (cx, y1)], fill=line_rgb, width=5)
    cr = 58
    draw.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], outline=line_rgb, width=5)
    draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=line_rgb)

    # Penalty / basketball key + 3-point arcs on both ends
    arc_r = 128
    # Left end
    draw.arc([x0 - arc_r // 2, cy - arc_r, x0 + int(arc_r * 1.45), cy + arc_r], start=-82, end=82, fill=line_rgb, width=4)
    draw.rectangle([x0, cy - 52, x0 + 110, cy + 52], outline=line_rgb, width=4)
    draw.ellipse([x0 + 76, cy - 34, x0 + 144, cy + 34], outline=line_rgb, width=4)

    # Right end
    draw.arc([x1 - int(arc_r * 1.45), cy - arc_r, x1 + arc_r // 2, cy + arc_r], start=98, end=262, fill=line_rgb, width=4)
    draw.rectangle([x1 - 110, cy - 52, x1, cy + 52], outline=line_rgb, width=4)
    draw.ellipse([x1 - 144, cy - 34, x1 - 76, cy + 34], outline=line_rgb, width=4)

    # Volleyball inner court dashed/solid rectangle
    draw.rectangle([cx - 210, cy - 104, cx + 210, cy + 104], outline=(240, 210, 120), width=3)
    draw.rectangle([cx - 72, cy - 104, cx + 72, cy + 104], outline=(240, 210, 120), width=3)

    # Add subtle acrylic surface micro-variation
    arr = np.asarray(img, dtype=np.float32)
    n = _fbm(h, w, seed=909)
    arr = np.clip(arr + (n[..., None] - 0.5) * 14.0, 25, 245).astype(np.uint8)
    _save_rgb(arr, filename)


def _generate_totem(size=512):
    w, h = 512, 1024
    img = Image.new("RGB", (w, h), (42, 46, 54))
    draw = ImageDraw.Draw(img)
    # Accent vertical band on left
    draw.rectangle([0, 0, 56, h], fill=(184, 74, 57))
    draw.rectangle([56, 0, 74, h], fill=(217, 161, 59))
    draw.rectangle([74, 0, 90, h], fill=(43, 108, 176))

    # Load clean large sans-serif font (fallback safely)
    font_big = None
    font_sub = None
    for fpath in (
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
    ):
        if os.path.exists(fpath):
            font_big = ImageFont.truetype(fpath, 136)
            font_sub = ImageFont.truetype(fpath, 24)
            break
    if font_big is None:
        font_big = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    draw.text((120, 185), "CEU", fill=(238, 236, 230), font=font_big)
    draw.line([(120, 355), (470, 355)], fill=(217, 161, 59), width=6)
    draw.text((122, 388), "CENTRO EDUCACIONAL", fill=(210, 214, 222), font=font_sub)
    draw.text((122, 424), "UNIFICADO", fill=(210, 214, 222), font=font_sub)
    draw.text((122, 500), "EDUCACAO • CULTURA", fill=(168, 176, 186), font=font_sub)
    draw.text((122, 536), "ESPORTE • LAZER", fill=(168, 176, 186), font=font_sub)

    _save_rgb(np.asarray(img), "T_Totem_CEU_BC.png")


def generate_all():
    os.makedirs(spec.TEXTURE_DIR, exist_ok=True)
    _generate_concrete()
    _generate_plaza()
    _generate_grass()
    _generate_wood()
    _generate_pool_tiles()
    _generate_water_normal()
    _draw_court("T_Court_Indoor_BC.png", outer_rgb=(54, 104, 152), inner_rgb=(176, 98, 62))
    _draw_court("T_Court_Outdoor_BC.png", outer_rgb=(58, 118, 86), inner_rgb=(48, 96, 154))
    _generate_totem()
    return sorted(os.listdir(spec.TEXTURE_DIR))


if __name__ == "__main__":
    files = generate_all()
    print(f"Generated {len(files)} textures in {spec.TEXTURE_DIR}:")
    for f in files:
        print(" -", f)
