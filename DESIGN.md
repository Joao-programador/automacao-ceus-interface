# DESIGN.md — Central Operacional CEUs SPP

## 1. Design Read & Dials (`antislop`)

> Reading this as: **operational command workspace** for **CEU inspection & reporting teams (SPP)**, in a **tactile architectural visualization language** anchored in the physical CEU Parallel Arrangement 3D model.

- **ENERGY: 2 (Balanced)** — Authoritative institutional tool with a full-viewport interactive 3D architectural stage and crisp operational controls.
- **RHYTHM: 2 (Consistent with deliberate shifts)** — Compact left operational dock contrasted against the open 3D viewport, expanding into a wide gallery layout when inspecting faces in the LGPD anonymizer.
- **MOTION: 2 (Purposeful)** — GSAP drives smooth 3D camera presets, roof X-Ray lift, and subtle progress responses; UI drawers/modals use 200ms CSS transitions; zero endless decorative loops; respects `prefers-reduced-motion`.

## 2. Color System (Light & Dark Toggle — WCAG AA Verified)

Palette derived directly from the CEU 3D architectural materials (concrete plinth, terracotta Cultura, ochre CEMEI, sport blue, slate-lilac):

### Light Mode ("Pedra Arquitetônica", default)
- Canvas / App Backdrop: `#ECEAE4`
- Primary Panel Surface: `#F8F7F4`
- Secondary / Recessed Surface: `#EFEDE7`
- Divider Border: `#D5D1C7` · Interactive Control Border: `#8B8579` (`3.42:1`)
- Primary Text: `#1C2026` (`15.27:1` on `#F8F7F4`)
- Secondary Text: `#4A505A` (`7.58:1` on `#F8F7F4`)
- Primary Accent (Terracotta Cultura): `#A33E2E` (white text `#FFFFFF` = `6.39:1`; link/label text on `#F8F7F4` = `5.97:1`)
- Status Tokens (paired with text + icon, never color-only):
  - Ready / Success: `#156E4B` on `#E6F4EE` (`5.51:1`)
  - Warning / Locked File: `#8A580B` on `#FDF4E3` (`5.52:1`)
  - Sport / Info: `#1E5693` on `#E8F1FA` (`6.55:1`)
  - Missing / Error: `#B22828` on `#FDEAEA` (`5.62:1`)

### Dark Mode ("Slate Noturno")
- Canvas / App Backdrop: `#0E1319`
- Primary Panel Surface: `#161C24`
- Secondary / Recessed Surface: `#1E2631`
- Divider Border: `#2D3746` · Interactive Control Border: `#6C7A8E` (`3.93:1`)
- Primary Text: `#F1EFEA` (`14.91:1` on `#161C24`)
- Secondary Text: `#B4BDC9` (`9.03:1` on `#161C24`)
- Primary Accent: `#B84230` (white text `#FFFFFF` = `5.44:1`); Accent Label `#E8826F` on `#161C24` (`6.41:1`)
- Status Text on `#161C24`: Success `#4CD49A` (`9.13:1`), Warning `#E8B24D` (`8.90:1`), Info `#66AEF2` (`7.26:1`), Error `#F07171` (`5.96:1`)

## 3. Typography (`R-06`)

- **Display & Headings:** `'Plus Jakarta Sans', system-ui, sans-serif` — clean geometric humanism fitting municipal architectural signage.
- **Body & UI Controls:** `'IBM Plex Sans', system-ui, sans-serif` — dense operational readability for tables, checklists, and forms.
- **Technical Identifiers & Logs:** `'IBM Plex Mono', monospace` — used strictly for `MES_ANO` codes, filenames, and real script stdout logs.

## 4. Dose Caps & Anti-Slop Rules (`R-01..R-38`)

- **Glassmorphism (`R-10`):** Limited strictly to the floating 3D Camera Bar and Presentation Exit bar (2 elements max); operational panels stay solid opaque so text contrast and LGPD face inspection remain razor sharp.
- **Radius (`R-11`):** `12px` (`rounded-xl`) on primary containers, `8px` (`rounded-lg`) on inputs/buttons, `6px` on compact tags; no pill-shaped everything.
- **Shadows (`R-12`):** Elevation shadows only on the floating dock, floating camera bar, and modal dialog.
- **Copy (`R-02`, `R-16`, `R-17`, `R-38`):** Zero em dashes (`—`), zero decorative emojis in headings/buttons, zero invented statistics, and explicit empty/loading/error states (`R-27`).
- **3D Scene Scope:** OrbitControls + GSAP Camera Presets + Roof X-Ray + Progress response only; NO raycasting/click inspection on 3D blocks per user instruction.

## 5. Recorded Design Decisions (`R-31`)

- **Color choice:** Stone/Slate neutrals preserve focus on the colored CEU 3D model, while Terracotta `#A33E2E` anchors the single primary CTA per view (`Salvar`, `Gerar`, `Anonimizar`).
- **Layout choice:** Fixed full-viewport `<canvas>` behind a collapsible left dock prevents WebGL context destruction during HTMX partial swaps (`python-htmx-web3d-integration-patterns`).
- **Typography choice:** Pairing `Plus Jakarta Sans` + `IBM Plex Sans` + `IBM Plex Mono` separates architectural headings, form controls, and file/month tokens without generic Inter/Space Grotesk defaults.
- **Spacing & hierarchy:** Dock keeps primary workflow (`Mês -> Flight Check -> Anexos -> Saídas`) in vertical order matching the operator's monthly sequence.
- **Icons:** Minimal inline SVGs matching concrete operational actions (calendar, check, play, shield/eye, download, camera); zero decorative sparkle/orb icons.
