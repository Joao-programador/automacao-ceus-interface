"""Shared architectural specification for the CEU Modelo-Padrao (Arranjo Paralelo).

Coordinate system (Blender Z-up, 1 unit = 1 meter):
- +X: East (right), -X: West (left)
- +Y: North (rear), -Y: South (main plaza entrance)
- +Z: Up (Z = 0.00 is the main civic plaza level)
"""

import os

BUILDER_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BUILDER_DIR)
TEXTURE_DIR = os.path.join(BUILDER_DIR, "textures")
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "output")
RENDER_DIR = os.path.join(OUTPUT_DIR, "renders")

# ==============================================================================
# STRUCTURAL GRID & LEVELS (meters)
# ==============================================================================
BAY_W = 7.20                # Structural bay width in X (main blocks) / Y (sport block)
NUM_BAYS_MAIN = 10          # Axes 1..11 -> 10 bays = 72.0 m
MAIN_LEN = BAY_W * NUM_BAYS_MAIN  # 72.0 m
MAIN_X0 = -56.0             # West edge of main blocks (axes 1)
MAIN_X1 = MAIN_X0 + MAIN_LEN  # +16.0 m East edge of main blocks (axis 11)
MAIN_XC = (MAIN_X0 + MAIN_X1) * 0.5  # -20.0 m

# Cross-section (Y) of Bloco A (Cultura) & Bloco B (CEMEI):
# Total depth = 17.6 m = 2.4 m South gallery + 6.4 m + 6.4 m + 2.4 m North gallery
BLOCK_DEPTH = 17.6
GALLERY_W = 2.4
CORE_HALF_Y = 6.4           # Enclosed interior spans [-6.4, +6.4] relative to block center
BLOCK_HALF_Y = BLOCK_DEPTH * 0.5  # 8.8 m

CULTURA_YC = 17.0           # Bloco A center Y -> [8.2, 25.8]
CEMEI_YC = -17.0            # Bloco B center Y -> [-25.8, -8.2]
COURTYARD_Y0 = CEMEI_YC + BLOCK_HALF_Y    # -8.2 m
COURTYARD_Y1 = CULTURA_YC - BLOCK_HALF_Y  # +8.2 m (16.4 m clear courtyard)

# Vertical levels (from sections: 0.00 / 3.50 / 7.00 / 10.50)
Z_PLAZA = 0.00
Z_PLINTH_BOTTOM = -1.60
Z_GROUND_TOP = 0.15         # Interior finished floor of ground level
Z_LVL2 = 3.50               # Intermediate level top of slab
Z_LVL3 = 7.00               # Upper level top of slab
Z_ROOF = 10.50              # Roof slab top
Z_PARAPET = 11.45           # Perimeter parapet top
SLAB_THICK = 0.28           # Structural slab thickness

COL_SIZE = 0.52             # Reinforced concrete column cross-section (0.52 x 0.52 m)
BEAM_H = 0.55               # Perimeter beam depth

# Passarelas (elevated skybridges connecting Bloco A and Bloco B)
PASSARELA_WEST_X = (-48.6, -44.2)   # 4.4 m wide adjacent to west stair core
PASSARELA_EAST_X = (4.2, 8.6)       # 4.4 m wide adjacent to east stair core

# ==============================================================================
# BLOCO ESPORTIVO (East of main blocks, long axis along Y)
# ==============================================================================
SPORT_X0 = 31.0
SPORT_X1 = 52.6             # 21.6 m wide
SPORT_XC = (SPORT_X0 + SPORT_X1) * 0.5  # 41.8 m
SPORT_BAYS_Y = 6            # 6 bays of 7.20 m = 43.2 m
SPORT_Y0 = -6.0
SPORT_Y1 = SPORT_Y0 + SPORT_BAYS_Y * BAY_W  # +37.2 m
SPORT_YC = (SPORT_Y0 + SPORT_Y1) * 0.5  # +15.6 m

# ==============================================================================
# SITE / PLINTH / INFRASTRUCTURE / OUTDOOR COURT
# ==============================================================================
SITE_X0, SITE_X1 = -68.0, 68.0      # 136.0 m wide
SITE_Y0, SITE_Y1 = -46.0, 46.0      # 92.0 m deep

# Twin water towers (Southeast forecourt)
TOWER_1_XY = (22.0, -17.5)
TOWER_2_XY = (26.2, -19.8)
TOWER_R = 1.45
TOWER_1_H = 18.5
TOWER_2_H = 21.0

# Outdoor sport court (Southeast sector)
OUT_COURT_X0, OUT_COURT_X1 = 30.5, 58.5   # 28.0 m
OUT_COURT_Y0, OUT_COURT_Y1 = -38.5, -22.5 # 16.0 m

# Entrance Totem
TOTEM_XY = (-12.0, -39.5)

# ==============================================================================
# MATERIAL NAMES & INTERACTIVE METADATA
# ==============================================================================
MAT_NAMES = [
    "M_Concrete",
    "M_Concrete_Dark",
    "M_Plaza_Paver",
    "M_Terracotta",
    "M_Ochre",
    "M_Slate_Lilac",
    "M_Sport_Blue",
    "M_Dark_Metal",
    "M_Light_Metal",
    "M_Glass_Arch",
    "M_Wood_Warm",
    "M_Grass",
    "M_Soil_Mulch",
    "M_Tree_Foliage",
    "M_Water_Pool",
    "M_Pool_Tiles",
    "M_Court_Indoor",
    "M_Court_Outdoor",
    "M_Totem_CEU",
    "M_Lamp_Emissive",
]

ZONES = {
    "Zona_Bloco_Cultura": {
        "ceu_zone": "cultura",
        "ceu_label": "Bloco Cultura & Uso Multiplo",
        "ceu_programs": "Cine-Teatro (250-300 lugares), Biblioteca, Estudio de Gravacao, Musica, Cultura Digital, Salas Multiuso",
        "ceu_description": "Bloco norte em 3 pavimentos com caixa acustica do cine-teatro, galerias perimetrais e brises em terracota.",
    },
    "Zona_Bloco_CEMEI": {
        "ceu_zone": "educacao",
        "ceu_label": "Bloco Educacao (CEMEI) & Uso Multiplo",
        "ceu_programs": "Bercarios, Mini Grupos, Infantil I e II, Refeitorio, Cozinha, Salas de Contraturno, UAB e Administracao",
        "ceu_description": "Bloco sul em 3 pavimentos com salas infantis no terreo e intermediario (ocre) e uso multiplo no superior.",
    },
    "Zona_Passarelas": {
        "ceu_zone": "passarelas",
        "ceu_label": "Passarelas de Integracao",
        "ceu_programs": "Circulacao suspensa coberta entre os Blocos Cultura e Educacao",
        "ceu_description": "Duas passarelas elevadas no pavimento intermediario que conectam os nucleos de circulacao dos dois blocos.",
    },
    "Zona_Bloco_Esportivo": {
        "ceu_zone": "esporte",
        "ceu_label": "Bloco Esportivo",
        "ceu_programs": "Piscina Semi-Olimpica Coberta (25x12,5 m), Quadra Poliesportiva Coberta, Vestiarios e Salas de Atividades Fisicas",
        "ceu_description": "Edificio esportivo leste com piscina semiolimpica no terreo envidracado e quadra poliesportiva no nivel superior.",
    },
    "Zona_Torres_Agua": {
        "ceu_zone": "infraestrutura",
        "ceu_label": "Castelo d'Agua (Torres Gemeas)",
        "ceu_programs": "Reservatorio elevado de abastecimento do complexo CEU",
        "ceu_description": "Par de torres cilindricas em concreto aparente, marco vertical caracteristico da arquitetura dos CEUs.",
    },
    "Zona_Quadra_Externa": {
        "ceu_zone": "esporte_externo",
        "ceu_label": "Quadra Poliesportiva Externa",
        "ceu_programs": "Esporte ao ar livre, futsal, basquete e lazer comunitario",
        "ceu_description": "Quadra descoberta no setor sudeste da praca com piso acrilico demarcado, traves e alambrado leve.",
    },
    "Zona_Praca_Entorno": {
        "ceu_zone": "entorno",
        "ceu_label": "Praca Civica, Paisagismo & Acesso",
        "ceu_programs": "Praca de convivencia, eixo de acesso, areas verdes, mobiliario urbano e totem institucional CEU",
        "ceu_description": "Base urbanistica elevada com paginacao de piso, canteiros arborizados, iluminacao e sinalizacao CEU.",
    },
}
