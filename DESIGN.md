# DESIGN.md: Central Operacional CEUs SPP (Spatial Diegetic Architecture)

## 1. Design Read & Dials (`antislop`)

> Reading this as: **spatial architectural command workspace** for **CEU inspection & reporting teams (SPP)**, where operational UI surfaces are diegetically anchored onto physical buildings of the CEU Parallel Arrangement 3D model, paired with a flat 2D inspection workbench for LGPD face anonymization and a responsive Flat 2D accessibility fallback.

- **ENERGY: 2 (Balanced)**: Authoritative institutional tool pairing a synchronized `WebGLRenderer` + `CSS3DRenderer` 3D architectural stage with crisp matte operational wall panels (`720px-760px` in 3D, full-width in flat mode).
- **RHYTHM: 2 (Consistent with deliberate shifts)**: Compact top stepper HUD and bottom campus HUD anchor the viewport, transitioning smoothly across 5 architectural stations (`Totem`, `Patio/Cultura`, `Quadra Esportiva + Raio-X`, `Torres d'Agua / Quadra Externa`, and `CEMEI` flat 2D LGPD workbench).
- **MOTION: 2 (Purposeful)**: GSAP drives smooth 3D camera flights between stations, `SM_Esporte_Cobertura` / `SM_Esporte_Vidros` X-Ray roof lift, and subtle progress responses; UI drawers and modals use `200ms` CSS transitions; zero endless decorative loops; automatic flat-mode / reduced-motion support under `prefers-reduced-motion`.

## 2. Spatial Diegetic Architecture & Dual Renderer Sync

### 2.1 Stage Layering & DOM Contract
The 3D stage uses two synchronized Three.js renderers inside `#ceu-stage-root` (`fixed inset-0 z-0 overflow-hidden`), outside all HTMX swap targets so partial updates never destroy the WebGL context:
- **`#ceu-viewport` (`<canvas>`, `z-[1]`, `pointer-events: auto`)**: `THREE.WebGLRenderer` rendering `/static/models/ceu_modelo.glb` (via `MeshoptDecoder`) with Light/Dark lighting presets and `OrbitControls`.
- **`#ceu-css3d-layer` (`z-[5] isolate`, `pointer-events: none`)**: `CSS3DRenderer` (`cssRenderer.domElement.style.pointerEvents = 'none'`) synchronized to the same camera and viewport dimensions on every on-demand `renderTick()`, using isolated CSS stacking so tilted 3D panels are never occluded by the sibling WebGL `<canvas>`. Only active `CSS3DObject` station panels and overview landmark beacons opt into `pointer-events: auto`.
- **`#flat-stage-host`**: Single-node reparenting container visible when `effectiveFlat` is active (mobile `< 1024px`, desktop `Modo Plano 2D`, or `prefers-reduced-motion`).
- **API Bridge (`window.CEUStage`)**: Exposes `registerStations({ stationPanels, flatHost, beacons })`, `setStation(stationId, opts)`, `setFreeOrbit(enabled)`, `setFlatMode(enabled)`, `setTheme(theme)`, `setXRay(enabled)`, `setAutoOrbit(enabled)`, `requestRender()`, and `getState()`.

### 2.2 Architectural Stations & Blender-to-Three.js Placement
Coordinate transform: Blender `(X, Y, Z)` maps to Three.js `(X, Z_up, -Y)`.

1. **`overview` (Visao Geral do Campus)**
   - Camera: `position: (76, 46, 82)`, `target: (-8, 3, 0)`.
   - Behavior: Full campus `OrbitControls` unlocked; clickable HTML DOM `CSS3DObject` landmark beacons float above the 5 stations and call `setStation(id)`. All 4 station wall panels remain hidden/non-interactive.
2. **`station1` (Competencia & Equipe | Totem / Chegada Sul)**
   - Anchored next to `SM_Praca_Totem`: `pos: (-5.5, 4.1, 38.8)`, `rotY: -0.14`, `scale: 0.0092`.
   - Camera: `position: (-7.6, 4.4, 51.2)`, `target: (-6.4, 3.9, 38.8)`.
   - Contents: `#mes_ano` selector, `Salvar Config`, expandable `Vistoriadores por CEU` (`CEU_VISTORIADORES`), `#form-feedback`.
3. **`station2` (Verificacao de Entradas | Patio Central / Cultura Vao 3)**
   - Anchored on `SM_Cultura_Fachada` Bay 3: `pos: (-30.8, 7.2, -8.08)`, `rotY: 0.16`, `scale: 0.0092`.
   - Camera: `position: (-25.8, 7.6, 2.8)`, `target: (-30.5, 7.1, -8.0)` (clears courtyard trees above `6.2m`).
   - Contents: `#flight-check-box` (`partials/flight_check.html`: Planilha Mestre, Fotos por CEU, VIL Digital, `~$` lock alerts) + `Atualizar`.
4. **`station3` (Geracao de Anexos & Console | Quadra Esportiva Coberta + Raio-X)**
   - Automatically enables Roof X-Ray (`setXRay(true)`) lifting `SM_Esporte_Cobertura` / `SM_Esporte_Vidros` (restoring prior state on exit unless manually pinned).
   - Scoreboard panel framed inside indoor court (players/bleachers kept below `Z = 5.3m`): `pos: (41.8, 7.2, -24.5)`, `rotX: 0`, `rotY: 0.16`, `scale: 0.0094`.
   - Camera: `position: (44.2, 8.2, -11.5)`, `target: (41.8, 7.2, -24.5)`.
   - Contents: `/api/run-scripts` granular 5-script checkboxes, `clean_selected`, `Gerar Selecionados`, `#console-dock` (`partials/progress_console.html`).
5. **`station4` (Arquivos Gerados / Saidas | Torres d'Agua & Quadra Externa)**
   - Monolith display near NE outdoor court facing the twin water towers: `pos: (35.5, 4.5, 22.0)`, `rotY: 0.35`, `scale: 0.0095`.
   - Camera: `position: (40.2, 5.0, 34.6)`, `target: (35.0, 4.8, 22.0)`.
   - Contents: `#outputs-box` (`partials/outputs_list.html`) + `Atualizar` + `Abrir pasta` + `#open-folder-feedback` + `Anonimizar LGPD` shortcut (`open-lgpd-output`).
6. **`station5` (Anonimizador LGPD | Bloco CEMEI Sul)**
   - Camera frames CEMEI entrance: `position: (-20.0, 7.5, 50.5)`, `target: (-20.0, 5.0, 22.0)`.
   - Presentation: Centered crisp flat 2D architectural workbench overlay (`max-w-5xl w-full`) for pixel-accurate circular YuNet face masking, enlarged modal (`ArrowLeft` / `ArrowRight` / `Esc`), `Baixar _anonimizado.docx`, and `Salvar na Pasta do Mes`. Bottom campus HUD auto-hides in `station5` so export buttons are never occluded.

### 2.3 Responsive Reparenting, Orbit Constraints & Accessibility
- **Zero Duplicate DOM IDs**: Each station panel (`station1..station4`) exists once in the DOM and is reparented seamlessly by `window.CEUStage` between its `CSS3DObject` and `#flat-stage-host`, preserving HTMX bindings (`#mes_ano`, `#flight-check-box`, `#console-dock`, `#outputs-box`).
- **Tactile Parallax vs. Free Orbit**: In `station1..station4` (`freeOrbit === false`), `OrbitControls` listens on `#ceu-stage-root` (while `canvas#ceu-viewport` stays `pointer-events: none` so the WebGL canvas can never occlude CSS3D hit-testing; panels and beacons isolate `pointerdown`/`wheel` propagation) and constrains azimuth (`+/- 0.32 rad`), polar (`+/- 0.24 rad`), and zoom around the station camera for subtle depth parallax without losing panel legibility. `Orbite Livre` (`setFreeOrbit(true)`) unlocks full 360 campus inspection.
- **Architectural Life & Night Glow**: `ceu_modelo.glb` includes populated plaza spaces (flagpoles, bike rack, CEMEI playground, courtyard pergolas/pedestrians, skybridge walkers), indoor Sports Block (swimmers, lifeguard, court players, bleachers), and glazed interiors (`Cultura` & `CEMEI`). In Dark Mode, `M_Lamp_Emissive` (`2.30`) and `M_Lamp_Interior_Warm` (`1.60`) illuminate plaza streetlamps, outdoor court floodlights, and glazed interior rooms.
- **Scroll Isolation**: `@wheel.stop` on `.spatial-station-panel` and internal scrollable containers prevents list/log scrolling from zooming the 3D camera.
- **Mobile & Keyboard Accessibility**: Automatic flat mode below `1024px` or under `prefers-reduced-motion`; `>= 44px` tap targets on mobile; zero horizontal overflow (`scrollWidth <= innerWidth` at `390px`); visible `:focus-visible` rings; keyboard shortcuts `0` (`overview`), `1..5` (`station1..station5`), and `Escape` (close modal / exit `freeOrbit`).

## 3. Color System (SP Parcerias Official Brand, Light & Dark Toggle, WCAG AA Verified)

Palette aligned with the official **SP Parcerias (`spp-executive-dashboards`)** identity and uploaded `spparcerias` logo (`/static/img/logo_spp.png`), using **Orange (`#F08200`) as primary accent** and **SPP Blue (`#0026D4` / `#60A5FA`) as secondary accent** on clean neutral executive surfaces:

### Light Mode ("Executivo SPP Claro", default)
- Canvas / App Backdrop: `#EEF2F6`
- Primary Panel Surface: `#FFFFFF`
- Secondary / Recessed Surface: `#F1F5F9`
- Divider Border: `#CBD5E1` | Interactive Control Border: `#64748B` (`4.76:1`)
- Primary Text: `#1E293B` (`14.6:1` on `#FFFFFF`)
- Secondary Text: `#475569` (`7.58:1` on `#FFFFFF`)
- Primary Accent (Laranja Principal SPP): `#F08200` (hover `#D97300`; high-contrast dark ink `#111827` on `#F08200` = `6.57:1`; accessible label text `#B45309` on `#FFFFFF` = `5.02:1`)
- Secondary Accent (Azul Institucional SPP): `#0026D4` (`9.0:1` on `#FFFFFF` / `#EFF6FF`; applied to secondary hover states, info highlights, and technical borders alongside `#084D6B` logo petrol blue)
- Status Tokens (paired with text + icon, never color-only):
  - Ready / Success: `#156E4B` on `#E6F4EE` (`5.51:1`)
  - Warning / Locked File: `#92400E` on `#FEF3C7` (`7.06:1`)
  - Info / SPP Blue: `#0026D4` on `#EFF6FF` (`8.30:1`)
  - Missing / Error: `#B91C1C` on `#FEE2E2` (`5.35:1`)

### Dark Mode ("Executivo SPP Noturno")
- Canvas / App Backdrop: `#0E1319`
- Primary Panel Surface: `#161C24`
- Secondary / Recessed Surface: `#1E2631`
- Divider Border: `#2D3746` | Interactive Control Border: `#6C7A8E` (`3.93:1`)
- Primary Text: `#F1F5F9` (`14.9:1` on `#161C24`)
- Secondary Text: `#B4BDC9` (`9.03:1` on `#161C24`)
- Primary Accent (Laranja Principal SPP): `#F08200` (hover `#F59E0B`; dark ink `#111827` on `#F08200` = `6.57:1`; Accent Label `#FF9F2E` on `#161C24` = `8.16:1`)
- Secondary Accent (Azul SPP Claro): `#60A5FA` (`6.9:1` on `#161C24`)
- Status Text on `#161C24`: Success `#4CD49A` (`9.13:1`), Warning `#FBBF24` (`10.2:1`), Info `#60A5FA` (`6.9:1`), Error `#F87171` (`6.3:1`)

## 4. Typography (`R-06`)

- **Display & Headings:** `'Plus Jakarta Sans', system-ui, sans-serif`: clean geometric humanism fitting municipal architectural signage and station strip headers (`ESTACAO 01`..`ESTACAO 04`).
- **Body & UI Controls:** `'IBM Plex Sans', system-ui, sans-serif`: dense operational readability for tables, checklists, and forms.
- **Technical Identifiers & Logs:** `'IBM Plex Mono', monospace`: used strictly for `MES_ANO` codes, filenames, station coordinates/codes, and real script stdout logs.

## 5. Dose Caps & Anti-Slop Rules (`R-01..R-38`)

- **Glassmorphism (`R-10`):** Limited strictly to the 2 floating HUD bars (Top Stepper/Utility HUD bar and Bottom Floating Campus HUD bar). The 4 CSS3D architectural station panels (`station1..station4`), the Station 5 LGPD 2D workbench, and modal dialogs remain solid opaque (`--bg-panel`) so CSS3D readability and LGPD face inspection stay razor sharp.
- **Radius (`R-11`):** `12px` (`rounded-xl`) on primary panels/surfaces, `8px` (`rounded-lg`) on inputs/buttons, `6px` on compact tags; pill shape reserved strictly for landmark beacons and floating HUD controls.
- **Shadows (`R-12`):** Elevation shadows (`--shadow-elevated`) only on the floating HUD bars, architectural station panels, LGPD workbench, and modal dialogs.
- **Copy (`R-02`, `R-16`, `R-17`, `R-38`):** Zero em dashes (`\u2014`), zero decorative emojis in headings/buttons/beacons, natural accented Brazilian Portuguese (`Relatorios`, `Competencia`, `Verificacao`, `Geracao`, `Saidas`, `Patio`, `Orbita`, `Estacao`, `Proxima`) in UI templates, zero invented statistics, and explicit empty/loading/error states (`R-27`).
- **3D Scene Scope (Zero Raycasting):** `OrbitControls` + GSAP Camera Presets + Roof X-Ray + CSS3D Landmark Beacons & Diegetic Station Panels + Progress response only. ZERO `THREE.Raycaster` / mesh-picking on 3D building meshes.

## 6. Recorded Design Decisions (`R-31`)

- **Color choice:** Official SP Parcerias palette (`spp-executive-dashboards`): Slate neutral surfaces keep visual clarity over the 3D CEU model, while SPP Orange (`#F08200` with `#111827` dark ink for `6.57:1` WCAG AA legibility) anchors primary CTAs (`Iniciar Fluxo`, `Salvar Config`, `Gerar Selecionados`, `Próxima Etapa`) and SPP Blue (`#0026D4` / `#60A5FA`) anchors secondary actions and informational states. Header displays `/static/img/logo_spp.png` inside an adaptive white pill in Dark mode.
- **Layout choice:** Anchoring `station1..station4` onto real CEU buildings via `CSS3DRenderer` turns the monthly reporting pipeline into a physical tour of the campus, while keeping `station5` (LGPD face inspection) as a flat 2D frontal workbench over the CEMEI block for pixel-accurate circular brush placement.
- **Reparenting choice:** Moving single DOM panel nodes between `CSS3DObject` and `#flat-stage-host` instead of duplicating templates prevents duplicate HTML IDs and keeps HTMX swaps (`#flight-check-box`, `#console-dock`, `#outputs-box`) intact across desktop 3D, mobile, and `Modo Plano 2D`.
- **Typography choice:** Pairing `Plus Jakarta Sans` + `IBM Plex Sans` + `IBM Plex Mono` separates architectural signage, form controls, and file/month tokens without generic Inter/Space Grotesk defaults.
- **Icons:** Minimal inline SVGs matching concrete operational actions (calendar, check, play, shield/eye, download, camera, theme); zero decorative sparkle/orb icons.
