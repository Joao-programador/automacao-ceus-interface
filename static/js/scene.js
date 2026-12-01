import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { CSS3DRenderer, CSS3DObject } from 'three/addons/renderers/CSS3DRenderer.js';

const MODEL_URL = '/static/models/ceu_modelo.glb?v=20261201b';
// Multiply CSS3DRenderer world coordinates by 100 so CSS matrix3d scale stays ~0.94 (det ~0.83)
// instead of ~0.0094 (det < 1e-6), preventing Chromium float32 compositor hit-test misses.
const CSS_WORLD_SCALE = 100;

const THEME_PRESETS = {
    light: {
        bg: 0xEEF2F6,
        fog: 0xEEF2F6,
        exposure: 1.05,
        hemiSky: 0xF7F9FC,
        hemiGround: 0xC8C0B2,
        hemiIntensity: 1.2,
        keyColor: 0xFFF5E6,
        keyIntensity: 2.35,
        keyPos: [68, 86, 62],
        fillColor: 0xDCE7F5,
        fillIntensity: 0.72,
        fillPos: [-75, 42, -55],
        rimColor: 0xFFF1DC,
        rimIntensity: 0.35,
        rimPos: [-35, 28, 70],
        lampEmissive: 0.25,
        lampInteriorWarm: 0.08,
    },
    dark: {
        bg: 0x0E1319,
        fog: 0x0E1319,
        exposure: 1.12,
        hemiSky: 0x6D8DB8,
        hemiGround: 0x1E2733,
        hemiIntensity: 1.1,
        keyColor: 0xFFD9AA,
        keyIntensity: 2.05,
        keyPos: [68, 74, 58],
        fillColor: 0x84B0E3,
        fillIntensity: 0.95,
        fillPos: [-75, 45, -55],
        rimColor: 0xF2BA85,
        rimIntensity: 0.55,
        rimPos: [-40, 30, 72],
        lampEmissive: 2.30,
        lampInteriorWarm: 1.60,
    },
};

const VALID_STATIONS = ['overview', 'station1', 'station2', 'station3', 'station4', 'station5'];

const LEGACY_PRESET_MAP = {
    overview: 'overview',
    totem: 'station1',
    courtyard: 'station2',
    sports: 'station3',
    towers: 'station4',
    cemei: 'station5',
};

// Architectural station coordinates in Three.js space (Blender X, Z_up, -Y)
const STATION_CONFIGS = {
    overview: {
        cameraPos: [76, 46, 82],
        cameraTarget: [-8, 3, 0],
        lockOrbit: false,
    },
    station1: {
        // Competencia & Equipe - Totem / Chegada Sul
        cameraPos: [-7.6, 4.4, 51.2],
        cameraTarget: [-6.4, 3.9, 38.8],
        panelPos: [-5.5, 4.1, 38.8],
        panelRotX: 0,
        panelRotY: -0.14,
        panelScale: 0.0092,
        beaconPos: [-12.0, 7.6, 39.5],
        beaconCode: '01',
        beaconTitle: 'Competência',
        beaconSub: 'Totem Sul',
        lockOrbit: true,
    },
    station2: {
        // Verificacao de Entradas - Mural Patio Central / Cultura Vao 3
        cameraPos: [-25.8, 7.6, 2.8],
        cameraTarget: [-30.5, 7.1, -8.0],
        panelPos: [-30.8, 7.2, -8.08],
        panelRotX: 0,
        panelRotY: 0.16,
        panelScale: 0.0092,
        beaconPos: [-30.8, 13.8, -11.5],
        beaconCode: '02',
        beaconTitle: 'Entradas',
        beaconSub: 'Pátio Cultura',
        lockOrbit: true,
    },
    station3: {
        // Geracao de Anexos & Console - Bloco Esportivo Quadra Coberta (auto X-Ray)
        cameraPos: [44.2, 8.2, -11.5],
        cameraTarget: [41.8, 7.2, -24.5],
        panelPos: [41.8, 7.2, -24.5],
        panelRotX: 0,
        panelRotY: 0.16,
        panelScale: 0.0094,
        beaconPos: [41.8, 15.0, -18.0],
        beaconCode: '03',
        beaconTitle: 'Gerar Anexos',
        beaconSub: 'Quadra Coberta',
        lockOrbit: true,
        autoXRay: true,
    },
    station4: {
        // Arquivos Gerados - Torres d'Agua & Quadra Externa
        cameraPos: [40.2, 5.0, 34.6],
        cameraTarget: [35.0, 4.8, 22.0],
        panelPos: [35.5, 4.5, 22.0],
        panelRotX: 0,
        panelRotY: 0.35,
        panelScale: 0.0095,
        beaconPos: [27.5, 16.0, 21.0],
        beaconCode: '04',
        beaconTitle: 'Saídas',
        beaconSub: 'Torres e Quadra',
        lockOrbit: true,
    },
    station5: {
        // Anonimizador LGPD - Bloco CEMEI Sul (2D frontal workbench over framed CEMEI)
        cameraPos: [-20.0, 7.5, 50.5],
        cameraTarget: [-20.0, 5.0, 22.0],
        beaconPos: [-20.0, 13.8, 17.0],
        beaconCode: '05',
        beaconTitle: 'LGPD',
        beaconSub: 'Bloco CEMEI',
        lockOrbit: false,
    },
};

const PANEL_STATION_IDS = ['station1', 'station2', 'station3', 'station4'];
const BEACON_STATION_IDS = ['station1', 'station2', 'station3', 'station4', 'station5'];

function getInitialTheme() {
    const attr = document.documentElement.getAttribute('data-theme');
    if (attr === 'dark' || attr === 'light') return attr;
    try {
        const stored = localStorage.getItem('ceu-theme');
        if (stored === 'dark' || stored === 'light') return stored;
    } catch {
        // Storage may be restricted in embedded contexts.
    }
    return 'light';
}

function resolveDomElement(target) {
    if (!target) return null;
    if (typeof target === 'string') return document.querySelector(target);
    if (target instanceof HTMLElement) return target;
    return null;
}

function injectBeaconStyles() {
    if (document.getElementById('ceu-spatial-beacon-styles')) return;
    const style = document.createElement('style');
    style.id = 'ceu-spatial-beacon-styles';
    style.textContent = `
        .ceu-landmark-beacon {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 6px 12px 6px 8px;
            border-radius: 8px;
            background-color: var(--bg-panel, #FFFFFF);
            color: var(--text-primary, #1E293B);
            border: 1.5px solid var(--border-control, #64748B);
            box-shadow: var(--shadow-elevated, 0 18px 40px -12px rgba(15, 23, 42, 0.16));
            font-family: 'IBM Plex Sans', system-ui, sans-serif;
            font-size: 13px;
            line-height: 1.15;
            white-space: nowrap;
            cursor: pointer;
            pointer-events: auto;
            user-select: none;
            transition: border-color 160ms ease, transform 160ms ease, background-color 160ms ease;
        }
        .ceu-landmark-beacon:hover,
        .ceu-landmark-beacon:focus-visible {
            border-color: var(--secondary-accent, #0026D4);
            outline: 2px solid var(--accent, #F08200);
            outline-offset: 2px;
        }
        .ceu-landmark-beacon__code {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            min-width: 24px;
            height: 22px;
            padding: 0 6px;
            border-radius: 6px;
            background-color: var(--accent, #F08200);
            color: var(--accent-fg, #111827);
            font-family: 'IBM Plex Mono', monospace;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 0.03em;
        }
        .ceu-landmark-beacon__meta {
            display: flex;
            flex-direction: column;
            align-items: flex-start;
            text-align: left;
        }
        .ceu-landmark-beacon__title {
            font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
            font-weight: 700;
            font-size: 12.5px;
            color: var(--text-primary, #1C2026);
        }
        .ceu-landmark-beacon__sub {
            font-size: 10.5px;
            font-weight: 500;
            color: var(--text-secondary, #4A505A);
        }
    `;
    document.head.appendChild(style);
}

function initCEUStage() {
    const canvas = document.getElementById('ceu-viewport');
    if (!canvas) return null;

    const stageRoot = document.getElementById('ceu-stage-root') || canvas.parentElement || canvas;
    const cssLayer = document.getElementById('ceu-css3d-layer');
    const gsapLib = window.gsap || null;
    const reducedMotionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    const isReducedMotion = () => reducedMotionQuery.matches;
    const isMobileViewport = () => window.innerWidth < 1024;

    let currentTheme = getInitialTheme();
    let currentStation = 'overview';
    let xrayEnabled = false;
    let xrayAutoByStation3 = false;
    let freeOrbitEnabled = false;
    let flatModeRequested = false;
    let effectiveFlat = Boolean(isMobileViewport() || isReducedMotion());
    let isLoaded = false;
    let loadError = null;
    let isUserInteracting = false;
    let lastProgressState = null;

    // Default campus orbit bounds (updated after GLB loads)
    let defaultMinDistance = 4.5;
    let defaultMaxDistance = 280;
    const defaultMinPolar = 0.08;
    const defaultMaxPolar = Math.PI * 0.485;

    // On-demand render tracking
    let needsRender = true;
    const activeTweenSet = new Set();
    const prevCamPos = new THREE.Vector3();
    const prevCamQuat = new THREE.Quaternion();
    const prevTarget = new THREE.Vector3();
    const scratchVec = new THREE.Vector3();
    const scratchSpherical = new THREE.Spherical();

    function requestRender() {
        needsRender = true;
    }

    function runTween(target, vars) {
        if (!gsapLib || isReducedMotion() || vars.duration === 0) {
            const { duration, ease, onUpdate, onComplete, onInterrupt, ...props } = vars;
            Object.entries(props).forEach(([k, v]) => {
                if (target && k in target && typeof v !== 'function') {
                    target[k] = v;
                }
            });
            if (typeof onUpdate === 'function') onUpdate();
            requestRender();
            if (typeof onComplete === 'function') onComplete();
            return null;
        }

        const origUpdate = vars.onUpdate;
        const origComplete = vars.onComplete;
        const origInterrupt = vars.onInterrupt;

        let tween = null;
        const cleanup = () => {
            if (tween) activeTweenSet.delete(tween);
            requestRender();
        };

        tween = gsapLib.to(target, {
            ...vars,
            onUpdate: () => {
                requestRender();
                if (typeof origUpdate === 'function') origUpdate();
            },
            onComplete: () => {
                cleanup();
                if (typeof origComplete === 'function') origComplete();
            },
            onInterrupt: () => {
                cleanup();
                if (typeof origInterrupt === 'function') origInterrupt();
            },
        });
        activeTweenSet.add(tween);
        return tween;
    }

    // Scene, camera & WebGL renderer
    const initialCfg = THEME_PRESETS[currentTheme];
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(initialCfg.bg);
    scene.fog = new THREE.Fog(initialCfg.fog, 220, 520);

    const width = canvas.clientWidth || window.innerWidth || 1280;
    const height = canvas.clientHeight || window.innerHeight || 720;
    const camera = new THREE.PerspectiveCamera(42, width / height, 0.5, 900);
    camera.position.set(...STATION_CONFIGS.overview.cameraPos);

    const cssCamera = new THREE.PerspectiveCamera(
        42,
        width / height,
        0.5 * CSS_WORLD_SCALE,
        900 * CSS_WORLD_SCALE
    );
    const scratchCssVec = new THREE.Vector3();

    function syncCssCamera() {
        cssCamera.fov = camera.fov;
        cssCamera.aspect = camera.aspect;
        cssCamera.near = camera.near * CSS_WORLD_SCALE;
        cssCamera.far = camera.far * CSS_WORLD_SCALE;
        cssCamera.position.copy(camera.position).multiplyScalar(CSS_WORLD_SCALE);
        cssCamera.quaternion.copy(camera.quaternion);
        cssCamera.updateMatrixWorld(true);
    }

    function renderCssOverlay() {
        if (!cssRenderer) return;
        syncCssCamera();
        cssRenderer.render(cssScene, cssCamera);
    }

    // WebGL canvas never intercepts pointer hit-testing; OrbitControls listens on stageRoot instead.
    canvas.style.pointerEvents = 'none';
    canvas.style.transform = '';

    const renderer = new THREE.WebGLRenderer({
        canvas,
        antialias: true,
        alpha: false,
        powerPreference: 'high-performance',
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height, false);
    renderer.toneMapping = THREE.NeutralToneMapping;
    renderer.toneMappingExposure = initialCfg.exposure;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    // Synchronized CSS3D scene & renderer (canvas stays pointer-events: none to prevent occlusion)
    const cssScene = new THREE.Scene();
    let cssRenderer = null;
    if (cssLayer) {
        cssLayer.style.pointerEvents = 'none';
        cssLayer.style.transform = '';
        cssLayer.style.isolation = '';
        cssRenderer = new CSS3DRenderer();
        cssRenderer.setSize(width, height);
        cssRenderer.domElement.style.position = 'absolute';
        cssRenderer.domElement.style.top = '0';
        cssRenderer.domElement.style.left = '0';
        cssRenderer.domElement.style.width = '100%';
        cssRenderer.domElement.style.height = '100%';
        cssRenderer.domElement.style.pointerEvents = 'none';
        cssLayer.replaceChildren(cssRenderer.domElement);
    }

    // OrbitControls attached to stageRoot so empty sky/building areas orbit while CSS3D panels isolate clicks
    const controls = new OrbitControls(camera, stageRoot);
    controls.enableDamping = true;
    controls.dampingFactor = 0.14;
    controls.rotateSpeed = 1.15;
    controls.panSpeed = 1.65;
    controls.zoomSpeed = 2.6;
    controls.zoomToCursor = false;
    controls.minPolarAngle = defaultMinPolar;
    controls.maxPolarAngle = defaultMaxPolar;
    controls.minDistance = defaultMinDistance;
    controls.maxDistance = defaultMaxDistance;
    controls.autoRotate = false;
    controls.autoRotateSpeed = 0.75;
    controls.target.set(...STATION_CONFIGS.overview.cameraTarget);
    controls.update();

    // Direct, high-responsiveness zoom handler replacing Three.js OrbitControls slow wheel math.
    // Handles laptop touchpad pinch (ctrlKey + micro deltaY), two-finger scroll, and mouse wheel.
    const rayNdc = new THREE.Vector2();
    const rayDir = new THREE.Vector3();
    const groundHit = new THREE.Vector3();
    const zoomOffset = new THREE.Vector3();
    stageRoot.addEventListener('wheel', (ev) => {
        if (effectiveFlat) return;
        const target = ev.target instanceof Element ? ev.target : null;
        if (target && target.closest('.spatial-station-panel, .spatial-beacon, header, [role="dialog"], .ceu-scroll')) {
            return;
        }
        if (ev.cancelable) ev.preventDefault();
        ev.stopPropagation();

        const unitScale = ev.deltaMode === 1 ? 32 : (ev.deltaMode === 2 ? 120 : 1);
        const dy = ev.deltaY * unitScale;
        const absDy = Math.abs(dy);
        if (absDy < 1e-4) return;

        killCameraTween();
        if (controls.autoRotate) setAutoOrbit(false);

        const rawStep = ev.ctrlKey
            ? Math.min(0.38, Math.max(0.09, absDy * 0.055))
            : (absDy < 45
                ? Math.min(0.30, Math.max(0.06, absDy * 0.018))
                : Math.min(0.34, Math.max(0.22, absDy * 0.0026)));

        const isStationLocked = !freeOrbitEnabled && Boolean(STATION_CONFIGS[currentStation]?.lockOrbit);
        const step = rawStep * (isStationLocked ? 0.55 : 1.0);
        const zoomIn = dy < 0;
        const factor = zoomIn ? (1 - step) : (1 / (1 - step));

        const minD = isStationLocked ? Math.max(3.5, controls.minDistance || 3.5) : 3.5;
        const maxD = controls.maxDistance || defaultMaxDistance;

        zoomOffset.copy(camera.position).sub(controls.target);
        const curDist = zoomOffset.length();
        const nextDist = Math.max(minD, Math.min(maxD, curDist * factor));
        if (Math.abs(nextDist - curDist) < 1e-4) return;

        if (zoomIn && !isStationLocked) {
            const rect = stageRoot.getBoundingClientRect();
            if (rect.width > 0 && rect.height > 0) {
                rayNdc.set(
                    ((ev.clientX - rect.left) / rect.width) * 2 - 1,
                    -((ev.clientY - rect.top) / rect.height) * 2 + 1
                );
                rayDir.set(rayNdc.x, rayNdc.y, 0.5).unproject(camera).sub(camera.position).normalize();
                if (rayDir.y < -0.04) {
                    const tPlane = (2.0 - camera.position.y) / rayDir.y;
                    if (tPlane > 1 && tPlane < 360) {
                        groundHit.copy(camera.position).addScaledVector(rayDir, tPlane);
                        groundHit.x = Math.max(-75, Math.min(75, groundHit.x));
                        groundHit.z = Math.max(-60, Math.min(60, groundHit.z));
                        groundHit.y = 2.0;
                        controls.target.lerp(groundHit, Math.min(0.34, step * 1.15));
                    }
                }
            }
        }

        zoomOffset.normalize().multiplyScalar(nextDist);
        camera.position.copy(controls.target).add(zoomOffset);
        if (camera.position.y < 1.2) {
            camera.position.y = 1.2;
        }
        controls.update();
        requestRender();
    }, { capture: true, passive: false });

    // Lighting rig
    const hemiLight = new THREE.HemisphereLight(
        initialCfg.hemiSky,
        initialCfg.hemiGround,
        initialCfg.hemiIntensity
    );
    scene.add(hemiLight);

    const keyLight = new THREE.DirectionalLight(initialCfg.keyColor, initialCfg.keyIntensity);
    keyLight.position.set(...initialCfg.keyPos);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(2048, 2048);
    keyLight.shadow.camera.near = 10;
    keyLight.shadow.camera.far = 320;
    keyLight.shadow.camera.left = -95;
    keyLight.shadow.camera.right = 95;
    keyLight.shadow.camera.top = 95;
    keyLight.shadow.camera.bottom = -95;
    keyLight.shadow.bias = -0.0004;
    keyLight.shadow.normalBias = 0.035;
    scene.add(keyLight);
    scene.add(keyLight.target);

    const fillLight = new THREE.DirectionalLight(initialCfg.fillColor, initialCfg.fillIntensity);
    fillLight.position.set(...initialCfg.fillPos);
    scene.add(fillLight);

    const rimLight = new THREE.DirectionalLight(initialCfg.rimColor, initialCfg.rimIntensity);
    rimLight.position.set(...initialCfg.rimPos);
    scene.add(rimLight);

    // Model state
    let modelRoot = null;
    const modelCenter = new THREE.Vector3(0, 9.5, 0);
    const modelSize = new THREE.Vector3(136, 22, 92);
    const namedObjects = new Map();
    const lampMaterials = [];
    const lampInteriorMaterials = [];
    const sportGlassEntries = [];
    let roofMesh = null;
    let roofBaseY = 0;

    // Spatial station & beacon registry
    let flatHostEl = null;
    let fallbackStagingEl = null;
    const registeredPanels = new Map(); // stationId -> { element, stagingParent, cssObj }
    const registeredBeacons = new Map(); // stationId -> { element, cssObj, customElement }

    // Active tween handles
    let cameraTween = null;
    let xrayTween = null;
    let xrayGlassTweens = [];
    let progressLightTween = null;
    const themeTweens = [];

    function killCameraTween() {
        if (cameraTween) {
            activeTweenSet.delete(cameraTween);
            cameraTween.kill();
            cameraTween = null;
            applyOrbitConstraints();
        }
    }

    function killXRayTweens() {
        if (xrayTween) {
            xrayTween.kill();
            xrayTween = null;
        }
        xrayGlassTweens.forEach((tw) => tw && tw.kill());
        xrayGlassTweens = [];
    }

    function killThemeTweens() {
        while (themeTweens.length) {
            const tw = themeTweens.pop();
            if (tw) tw.kill();
        }
    }

    controls.addEventListener('change', requestRender);
    controls.addEventListener('start', () => {
        isUserInteracting = true;
        killCameraTween();
        if (controls.autoRotate) {
            setAutoOrbit(false);
        }
        requestRender();
    });
    controls.addEventListener('end', () => {
        isUserInteracting = false;
        requestRender();
    });

    function getFallbackStagingHost() {
        if (fallbackStagingEl && document.body.contains(fallbackStagingEl)) {
            return fallbackStagingEl;
        }
        fallbackStagingEl = document.createElement('div');
        fallbackStagingEl.className = 'hidden';
        fallbackStagingEl.setAttribute('aria-hidden', 'true');
        fallbackStagingEl.style.display = 'none';
        const root = document.getElementById('ceu-stage-root') || document.body;
        root.appendChild(fallbackStagingEl);
        return fallbackStagingEl;
    }

    function isolateStagePointerEvents(el) {
        if (!el || el.dataset.ceuPointerIsolated === '1') return;
        el.dataset.ceuPointerIsolated = '1';

        // Stop pointerdown & wheel from bubbling to stageRoot (OrbitControls) without blocking
        // click, input focus, text selection, checkboxes, or native inner scrolling.
        el.addEventListener('pointerdown', (ev) => {
            ev.stopPropagation();
        });
        el.addEventListener('wheel', (ev) => {
            ev.stopPropagation();
        }, { passive: true });
    }

    function createDefaultBeaconElement(stationId) {
        injectBeaconStyles();
        const cfg = STATION_CONFIGS[stationId];
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'ceu-landmark-beacon spatial-beacon';
        btn.setAttribute('aria-label', `Ir para estação ${cfg.beaconCode}: ${cfg.beaconTitle} (${cfg.beaconSub})`);
        btn.dataset.station = stationId;

        const codeSpan = document.createElement('span');
        codeSpan.className = 'ceu-landmark-beacon__code';
        codeSpan.textContent = cfg.beaconCode;

        const metaSpan = document.createElement('span');
        metaSpan.className = 'ceu-landmark-beacon__meta';

        const titleSpan = document.createElement('span');
        titleSpan.className = 'ceu-landmark-beacon__title';
        titleSpan.textContent = cfg.beaconTitle;

        const subSpan = document.createElement('span');
        subSpan.className = 'ceu-landmark-beacon__sub';
        subSpan.textContent = cfg.beaconSub;

        metaSpan.appendChild(titleSpan);
        metaSpan.appendChild(subSpan);
        btn.appendChild(codeSpan);
        btn.appendChild(metaSpan);

        btn.addEventListener('click', (ev) => {
            ev.stopPropagation();
            setStation(stationId);
        });

        return btn;
    }

    function ensureBeacons(customBeacons) {
        const customMap = new Map();
        if (Array.isArray(customBeacons)) {
            customBeacons.forEach((item) => {
                if (item && item.id) {
                    const el = resolveDomElement(item.element || item.el);
                    if (el) customMap.set(item.id, el);
                }
            });
        } else if (customBeacons && typeof customBeacons === 'object') {
            Object.entries(customBeacons).forEach(([id, val]) => {
                const el = resolveDomElement(val);
                if (el) customMap.set(id, el);
            });
        }

        BEACON_STATION_IDS.forEach((stationId) => {
            const cfg = STATION_CONFIGS[stationId];
            if (!cfg || !cfg.beaconPos) return;

            const existing = registeredBeacons.get(stationId);
            const customEl = customMap.get(stationId) || null;
            if (existing && (!customEl || existing.element === customEl)) {
                return;
            }

            if (existing && existing.cssObj) {
                cssScene.remove(existing.cssObj);
            }

            const element = customEl || createDefaultBeaconElement(stationId);
            isolateStagePointerEvents(element);
            if (customEl && !customEl.dataset.ceuBeaconBound) {
                customEl.dataset.ceuBeaconBound = '1';
                customEl.addEventListener('click', (ev) => {
                    ev.stopPropagation();
                    setStation(stationId);
                });
            }

            const cssObj = new CSS3DObject(element);
            cssObj.position.set(
                cfg.beaconPos[0] * CSS_WORLD_SCALE,
                cfg.beaconPos[1] * CSS_WORLD_SCALE,
                cfg.beaconPos[2] * CSS_WORLD_SCALE
            );
            cssObj.scale.setScalar(0.052 * CSS_WORLD_SCALE);
            cssObj.visible = false;

            registeredBeacons.set(stationId, {
                element,
                cssObj,
                customElement: Boolean(customEl),
            });
        });
    }

    function updateBeaconTransformsAndVisibility() {
        if (!cssRenderer) return;
        const showBeaconsInStage =
            isLoaded &&
            !effectiveFlat &&
            currentStation !== 'station5' &&
            (currentStation === 'overview' || freeOrbitEnabled);

        registeredBeacons.forEach((entry, stationId) => {
            const { element, cssObj } = entry;
            const cfg = STATION_CONFIGS[stationId];
            const visible = showBeaconsInStage && stationId !== currentStation;

            if (!visible) {
                if (cssObj.parent === cssScene) {
                    cssScene.remove(cssObj);
                }
                cssObj.visible = false;
                element.style.pointerEvents = 'none';
                element.style.display = 'none';
                return;
            }

            if (cssObj.parent !== cssScene) {
                cssScene.add(cssObj);
            }
            cssObj.visible = true;
            element.style.display = '';
            element.style.pointerEvents = 'auto';

            // Billboard cleanly toward camera and maintain legible world-space scale
            cssObj.position.set(
                cfg.beaconPos[0] * CSS_WORLD_SCALE,
                cfg.beaconPos[1] * CSS_WORLD_SCALE,
                cfg.beaconPos[2] * CSS_WORLD_SCALE
            );
            cssObj.quaternion.copy(camera.quaternion);
            const dist = camera.position.distanceTo(scratchCssVec.set(...cfg.beaconPos));
            const adaptiveScale = Math.max(0.030, Math.min(0.088, dist * 0.00048));
            cssObj.scale.setScalar(adaptiveScale * CSS_WORLD_SCALE);
        });
    }

    function syncStageDomMounting() {
        // Ensure all 4 station panels stay attached to document without duplicating IDs.
        PANEL_STATION_IDS.forEach((stationId) => {
            const entry = registeredPanels.get(stationId);
            if (!entry) return;
            const { element, stagingParent, cssObj } = entry;
            const cfg = STATION_CONFIGS[stationId];

            if (effectiveFlat) {
                // Remove from CSS3D scene before moving into flatHost so CSS3DRenderer never re-captures the node.
                if (cssObj.parent === cssScene) {
                    cssScene.remove(cssObj);
                }
                cssObj.visible = false;

                element.style.transform = '';
                element.style.position = '';
                element.style.width = '';
                element.style.maxWidth = '';
                element.style.backfaceVisibility = '';
                element.style.userSelect = 'auto';
                element.dataset.ceuMounted = 'flat';

                const targetHost = flatHostEl || stagingParent || getFallbackStagingHost();
                if (element.parentElement !== targetHost) {
                    targetHost.appendChild(element);
                }

                const isActive = currentStation === stationId;
                element.style.display = isActive ? '' : 'none';
                element.style.pointerEvents = isActive ? 'auto' : 'none';
                if (isActive) {
                    element.removeAttribute('aria-hidden');
                } else {
                    element.setAttribute('aria-hidden', 'true');
                }
            } else {
                const isActive = currentStation === stationId;
                if (isActive && cssRenderer) {
                    const wasMounted3D = element.dataset.ceuMounted === '3d';
                    element.dataset.ceuMounted = '3d';
                    element.style.display = '';
                    element.style.width = '740px';
                    element.style.maxWidth = 'none';
                    element.style.pointerEvents = 'auto';
                    element.style.backfaceVisibility = 'hidden';
                    element.style.userSelect = 'auto';
                    element.removeAttribute('aria-hidden');

                    // Rebuild CSS3DObject when returning from flat/staged so CSS3DRenderer's private
                    // WeakMap cache always writes fresh translate3d/matrix3d transforms onto element.style.
                    let activeCssObj = cssObj;
                    const needsFreshObj = !wasMounted3D || element.parentElement !== cssRenderer.domElement.firstElementChild;
                    if (needsFreshObj) {
                        if (cssObj && cssObj.parent === cssScene) {
                            cssScene.remove(cssObj);
                        }
                        element.style.transform = '';
                        activeCssObj = new CSS3DObject(element);
                        entry.cssObj = activeCssObj;
                    }

                    // Re-apply interaction styles after CSS3DObject constructor (which sets userSelect = 'none')
                    element.style.pointerEvents = 'auto';
                    element.style.backfaceVisibility = 'hidden';
                    element.style.userSelect = 'auto';

                    activeCssObj.position.set(
                        cfg.panelPos[0] * CSS_WORLD_SCALE,
                        cfg.panelPos[1] * CSS_WORLD_SCALE,
                        cfg.panelPos[2] * CSS_WORLD_SCALE
                    );
                    activeCssObj.rotation.set(cfg.panelRotX || 0, cfg.panelRotY || 0, 0);
                    activeCssObj.scale.setScalar(cfg.panelScale * CSS_WORLD_SCALE);
                    activeCssObj.visible = true;

                    if (activeCssObj.parent !== cssScene) {
                        cssScene.add(activeCssObj);
                    }
                } else {
                    if (cssObj.parent === cssScene) {
                        cssScene.remove(cssObj);
                    }
                    cssObj.visible = false;

                    element.style.transform = '';
                    element.style.position = '';
                    element.style.pointerEvents = 'none';
                    element.style.display = 'none';
                    element.setAttribute('aria-hidden', 'true');
                    element.dataset.ceuMounted = 'staged';

                    const restHost = stagingParent || getFallbackStagingHost();
                    if (element.parentElement !== restHost) {
                        restHost.appendChild(element);
                    }
                }
            }
        });

        updateBeaconTransformsAndVisibility();
        renderCssOverlay();
        requestRender();
    }

    function applyOrbitConstraints(options = {}) {
        const { unrestricted = false } = options;
        const cfg = STATION_CONFIGS[currentStation] || STATION_CONFIGS.overview;
        const shouldLock = !unrestricted && !freeOrbitEnabled && Boolean(cfg.lockOrbit);

        if (!shouldLock) {
            controls.minAzimuthAngle = -Infinity;
            controls.maxAzimuthAngle = Infinity;
            controls.minPolarAngle = defaultMinPolar;
            controls.maxPolarAngle = defaultMaxPolar;
            controls.minDistance = defaultMinDistance;
            controls.maxDistance = defaultMaxDistance;
            controls.enablePan = true;
            controls.zoomToCursor = false;
            return;
        }

        const pos = scratchVec.set(...cfg.cameraPos);
        const tgt = new THREE.Vector3(...cfg.cameraTarget);
        const offset = pos.sub(tgt);
        scratchSpherical.setFromVector3(offset);

        const baseTheta = scratchSpherical.theta;
        const basePhi = scratchSpherical.phi;
        const baseRadius = Math.max(4, scratchSpherical.radius);

        controls.minAzimuthAngle = baseTheta - 0.32;
        controls.maxAzimuthAngle = baseTheta + 0.32;
        controls.minPolarAngle = Math.max(0.24, basePhi - 0.24);
        controls.maxPolarAngle = Math.min(Math.PI * 0.495, Math.max(basePhi + 0.06, basePhi + 0.24));
        controls.minDistance = Math.max(4.5, baseRadius * 0.62);
        controls.maxDistance = Math.max(baseRadius * 1.45, baseRadius + 6);
        controls.enablePan = false;
        controls.zoomToCursor = false;
    }

    function flyCameraToStation(stationId, options = {}) {
        const cfg = STATION_CONFIGS[stationId] || STATION_CONFIGS.overview;
        const position = new THREE.Vector3(...cfg.cameraPos);
        const target = new THREE.Vector3(...cfg.cameraTarget);
        const immediate = Boolean(options.immediate) || isReducedMotion();

        killCameraTween();

        // Keep orbit bounds open during flight so OrbitControls never snaps early mid-tween.
        applyOrbitConstraints({ unrestricted: true });

        const wasDamping = controls.enableDamping;
        controls.enableDamping = false;
        controls.update();
        controls.enableDamping = wasDamping;

        if (immediate || !gsapLib) {
            camera.position.copy(position);
            controls.target.copy(target);
            applyOrbitConstraints();
            controls.update();
            updateBeaconTransformsAndVisibility();
            renderCssOverlay();
            requestRender();
            return;
        }

        const state = {
            px: camera.position.x,
            py: camera.position.y,
            pz: camera.position.z,
            tx: controls.target.x,
            ty: controls.target.y,
            tz: controls.target.z,
        };

        cameraTween = runTween(state, {
            px: position.x,
            py: position.y,
            pz: position.z,
            tx: target.x,
            ty: target.y,
            tz: target.z,
            duration: 1.05,
            ease: 'power3.inOut',
            onUpdate: () => {
                camera.position.set(state.px, state.py, state.pz);
                controls.target.set(state.tx, state.ty, state.tz);
                controls.update();
            },
            onComplete: () => {
                cameraTween = null;
                applyOrbitConstraints();
                controls.update();
                updateBeaconTransformsAndVisibility();
            },
            onInterrupt: () => {
                cameraTween = null;
                applyOrbitConstraints();
            },
        });
    }

    function normalizeStationId(stationOrPreset) {
        if (VALID_STATIONS.includes(stationOrPreset)) return stationOrPreset;
        if (stationOrPreset && LEGACY_PRESET_MAP[stationOrPreset]) {
            return LEGACY_PRESET_MAP[stationOrPreset];
        }
        return 'overview';
    }

    function setStation(stationId, options = {}) {
        const nextStation = normalizeStationId(stationId);
        const previousStation = currentStation;
        currentStation = nextStation;

        // Automatic X-Ray management for Station 3 (Quadra Coberta)
        if (nextStation === 'station3') {
            if (!xrayEnabled) {
                xrayAutoByStation3 = true;
                setXRay(true, { internal: true });
            }
        } else if (previousStation === 'station3' && xrayAutoByStation3) {
            xrayAutoByStation3 = false;
            if (xrayEnabled) {
                setXRay(false, { internal: true });
            }
        }

        // Entering overview resets free-orbit lock toggle cleanly unless explicitly kept
        if (nextStation === 'overview' && freeOrbitEnabled && !options.keepFreeOrbit) {
            freeOrbitEnabled = false;
            window.dispatchEvent(new CustomEvent('ceu-freeorbit-changed', {
                detail: { enabled: false },
            }));
        }

        syncStageDomMounting();
        flyCameraToStation(nextStation, options);

        window.dispatchEvent(new CustomEvent('ceu-station-changed', {
            detail: {
                station: nextStation,
                previousStation,
                effectiveFlat,
            },
        }));
        window.dispatchEvent(new CustomEvent('ceu-camera-changed', {
            detail: { preset: nextStation, station: nextStation },
        }));
    }

    function setFreeOrbit(enabled) {
        const next = Boolean(enabled);
        if (freeOrbitEnabled === next) {
            applyOrbitConstraints();
            updateBeaconTransformsAndVisibility();
            requestRender();
            return;
        }
        freeOrbitEnabled = next;

        if (!next && STATION_CONFIGS[currentStation]?.lockOrbit) {
            flyCameraToStation(currentStation);
        } else {
            applyOrbitConstraints();
            controls.update();
        }

        updateBeaconTransformsAndVisibility();
        if (cssRenderer) cssRenderer.render(cssScene, camera);
        requestRender();

        window.dispatchEvent(new CustomEvent('ceu-freeorbit-changed', {
            detail: { enabled: freeOrbitEnabled },
        }));
    }

    function refreshEffectiveFlat(options = {}) {
        const nextEffectiveFlat = Boolean(flatModeRequested || isMobileViewport() || isReducedMotion());
        const changed = nextEffectiveFlat !== effectiveFlat;
        effectiveFlat = nextEffectiveFlat;

        if (changed || options.forceSync) {
            syncStageDomMounting();
            applyOrbitConstraints();
            controls.update();
        }
        if (changed || options.emitEvent) {
            window.dispatchEvent(new CustomEvent('ceu-flat-changed', {
                detail: {
                    flatMode: flatModeRequested,
                    effectiveFlat,
                },
            }));
        }
    }

    function setFlatMode(enabled) {
        flatModeRequested = Boolean(enabled);
        refreshEffectiveFlat({ forceSync: true, emitEvent: true });
    }

    function registerStations(config = {}) {
        const panelsInput = config.stationPanels || {};
        const nextFlatHost = resolveDomElement(config.flatHost);
        if (nextFlatHost) {
            flatHostEl = nextFlatHost;
        }

        PANEL_STATION_IDS.forEach((stationId) => {
            const el = resolveDomElement(panelsInput[stationId]);
            if (!el) return;

            const prev = registeredPanels.get(stationId);
            if (prev && prev.element === el) {
                isolateStagePointerEvents(el);
                return;
            }

            if (prev && prev.cssObj) {
                cssScene.remove(prev.cssObj);
            }

            isolateStagePointerEvents(el);
            const origParent = el.parentElement;
            const stagingParent = (origParent && origParent !== flatHostEl)
                ? origParent
                : getFallbackStagingHost();

            const cssObj = new CSS3DObject(el);
            const cfg = STATION_CONFIGS[stationId];
            cssObj.position.set(
                cfg.panelPos[0] * CSS_WORLD_SCALE,
                cfg.panelPos[1] * CSS_WORLD_SCALE,
                cfg.panelPos[2] * CSS_WORLD_SCALE
            );
            cssObj.rotation.set(cfg.panelRotX || 0, cfg.panelRotY || 0, 0);
            cssObj.scale.setScalar(cfg.panelScale * CSS_WORLD_SCALE);
            cssObj.visible = false;

            registeredPanels.set(stationId, {
                element: el,
                stagingParent,
                cssObj,
            });
        });

        ensureBeacons(config.beacons);
        syncStageDomMounting();
    }

    function setTheme(theme, options = {}) {
        const nextTheme = theme === 'dark' ? 'dark' : 'light';
        currentTheme = nextTheme;
        const cfg = THEME_PRESETS[nextTheme];
        const immediate = Boolean(options.immediate) || isReducedMotion() || !gsapLib;
        const duration = immediate ? 0 : 0.45;

        killThemeTweens();

        const targetBg = new THREE.Color(cfg.bg);
        const targetFog = new THREE.Color(cfg.fog);
        const targetHemiSky = new THREE.Color(cfg.hemiSky);
        const targetHemiGround = new THREE.Color(cfg.hemiGround);
        const targetKeyColor = new THREE.Color(cfg.keyColor);
        const targetFillColor = new THREE.Color(cfg.fillColor);
        const targetRimColor = new THREE.Color(cfg.rimColor);

        if (immediate) {
            scene.background.copy(targetBg);
            if (scene.fog) scene.fog.color.copy(targetFog);
            renderer.toneMappingExposure = cfg.exposure;
            hemiLight.color.copy(targetHemiSky);
            hemiLight.groundColor.copy(targetHemiGround);
            hemiLight.intensity = cfg.hemiIntensity;
            keyLight.color.copy(targetKeyColor);
            keyLight.intensity = cfg.keyIntensity;
            keyLight.position.set(...cfg.keyPos);
            fillLight.color.copy(targetFillColor);
            fillLight.intensity = cfg.fillIntensity;
            fillLight.position.set(...cfg.fillPos);
            rimLight.color.copy(targetRimColor);
            rimLight.intensity = cfg.rimIntensity;
            rimLight.position.set(...cfg.rimPos);
            lampMaterials.forEach((mat) => {
                mat.emissiveIntensity = cfg.lampEmissive;
            });
            lampInteriorMaterials.forEach((mat) => {
                mat.emissiveIntensity = cfg.lampInteriorWarm;
            });
            requestRender();
            return;
        }

        const tweenBg = (colorObj, targetColor) => {
            themeTweens.push(runTween(colorObj, {
                r: targetColor.r,
                g: targetColor.g,
                b: targetColor.b,
                duration,
                ease: 'power2.out',
            }));
        };

        tweenBg(scene.background, targetBg);
        if (scene.fog) tweenBg(scene.fog.color, targetFog);
        tweenBg(hemiLight.color, targetHemiSky);
        tweenBg(hemiLight.groundColor, targetHemiGround);
        tweenBg(keyLight.color, targetKeyColor);
        tweenBg(fillLight.color, targetFillColor);
        tweenBg(rimLight.color, targetRimColor);

        themeTweens.push(runTween(renderer, { toneMappingExposure: cfg.exposure, duration, ease: 'power2.out' }));
        themeTweens.push(runTween(hemiLight, { intensity: cfg.hemiIntensity, duration, ease: 'power2.out' }));
        themeTweens.push(runTween(keyLight, { intensity: cfg.keyIntensity, duration, ease: 'power2.out' }));
        themeTweens.push(runTween(keyLight.position, { x: cfg.keyPos[0], y: cfg.keyPos[1], z: cfg.keyPos[2], duration, ease: 'power2.out' }));
        themeTweens.push(runTween(fillLight, { intensity: cfg.fillIntensity, duration, ease: 'power2.out' }));
        themeTweens.push(runTween(fillLight.position, { x: cfg.fillPos[0], y: cfg.fillPos[1], z: cfg.fillPos[2], duration, ease: 'power2.out' }));
        themeTweens.push(runTween(rimLight, { intensity: cfg.rimIntensity, duration, ease: 'power2.out' }));
        themeTweens.push(runTween(rimLight.position, { x: cfg.rimPos[0], y: cfg.rimPos[1], z: cfg.rimPos[2], duration, ease: 'power2.out' }));

        const tweenLampGroup = (materials, targetIntensity) => {
            materials.forEach((mat) => {
                themeTweens.push(runTween(mat, {
                    emissiveIntensity: targetIntensity,
                    duration,
                    ease: 'power2.out',
                }));
            });
        };
        tweenLampGroup(lampMaterials, cfg.lampEmissive);
        tweenLampGroup(lampInteriorMaterials, cfg.lampInteriorWarm);
    }

    function setXRay(enabled, options = {}) {
        const next = Boolean(enabled);
        if (!options.internal) {
            // Manual user toggle overrides Station 3 auto-restore tracking.
            xrayAutoByStation3 = false;
        }
        xrayEnabled = next;
        killXRayTweens();

        const duration = isReducedMotion() ? 0 : 0.85;

        if (roofMesh) {
            const targetY = next ? roofBaseY + 10 : roofBaseY;
            xrayTween = runTween(roofMesh.position, {
                y: targetY,
                duration,
                ease: 'power2.inOut',
                onComplete: () => {
                    xrayTween = null;
                },
            });
        }

        sportGlassEntries.forEach((entry) => {
            const { mat, baseOpacity, baseTransparent, baseDepthWrite } = entry;
            if (next) {
                mat.transparent = true;
                mat.depthWrite = false;
                mat.needsUpdate = true;
                const tw = runTween(mat, {
                    opacity: Math.min(baseOpacity, 0.1),
                    duration,
                    ease: 'power2.inOut',
                });
                if (tw) xrayGlassTweens.push(tw);
            } else {
                const tw = runTween(mat, {
                    opacity: baseOpacity,
                    duration,
                    ease: 'power2.inOut',
                    onComplete: () => {
                        mat.transparent = baseTransparent;
                        mat.depthWrite = baseDepthWrite;
                        mat.needsUpdate = true;
                    },
                });
                if (tw) xrayGlassTweens.push(tw);
            }
        });

        requestRender();
        window.dispatchEvent(new CustomEvent('ceu-xray-changed', {
            detail: { enabled: next },
        }));
    }

    function setAutoOrbit(enabled) {
        const finalEnabled = Boolean(enabled) && !isReducedMotion();
        controls.autoRotate = finalEnabled;
        requestRender();
        window.dispatchEvent(new CustomEvent('ceu-autoorbit-changed', {
            detail: { enabled: finalEnabled },
        }));
    }

    reducedMotionQuery.addEventListener('change', (e) => {
        if (e.matches && controls.autoRotate) {
            setAutoOrbit(false);
        }
        refreshEffectiveFlat();
    });

    // HTMX progress reaction (one-shot, never loops)
    document.body.addEventListener('ceu-progress', (e) => {
        const detail = e.detail || {};
        const state = detail.state || '';
        if (!isLoaded) {
            lastProgressState = state;
            return;
        }

        const baseKey = THEME_PRESETS[currentTheme].keyIntensity;

        if (state === 'running' && lastProgressState !== 'running') {
            if (progressLightTween) progressLightTween.kill();
            if (!isReducedMotion() && gsapLib) {
                progressLightTween = runTween(keyLight, {
                    intensity: baseKey + 0.25,
                    duration: 0.35,
                    ease: 'power2.out',
                    onComplete: () => {
                        progressLightTween = runTween(keyLight, {
                            intensity: baseKey,
                            duration: 0.65,
                            ease: 'power2.inOut',
                            onComplete: () => {
                                progressLightTween = null;
                            },
                        });
                    },
                });
            }
        } else if (state === 'done' && lastProgressState !== 'done') {
            if (progressLightTween) progressLightTween.kill();
            if (!isReducedMotion() && gsapLib) {
                progressLightTween = runTween(keyLight, {
                    intensity: baseKey + 0.5,
                    duration: 0.35,
                    ease: 'power2.out',
                    onComplete: () => {
                        progressLightTween = runTween(keyLight, {
                            intensity: baseKey,
                            duration: 0.9,
                            ease: 'power2.inOut',
                            onComplete: () => {
                                progressLightTween = null;
                            },
                        });
                    },
                });

                if (!isUserInteracting && !cameraTween) {
                    const offset = camera.position.clone().sub(controls.target);
                    const angle = 0.045;
                    const cosA = Math.cos(angle);
                    const sinA = Math.sin(angle);
                    const targetX = controls.target.x + (offset.x * cosA - offset.z * sinA);
                    const targetZ = controls.target.z + (offset.x * sinA + offset.z * cosA);
                    cameraTween = runTween(camera.position, {
                        x: targetX,
                        z: targetZ,
                        duration: 1.1,
                        ease: 'power2.out',
                        onUpdate: () => controls.update(),
                        onComplete: () => {
                            cameraTween = null;
                            controls.update();
                        },
                    });
                }
            }
        }

        lastProgressState = state;
    });

    // Ensure default landmark beacons exist immediately even if registerStations is called later
    ensureBeacons();

    // Load GLB with MeshoptDecoder
    const loader = new GLTFLoader();
    loader.setMeshoptDecoder(MeshoptDecoder);

    loader.load(
        MODEL_URL,
        (gltf) => {
            modelRoot = gltf.scene;

            const seenLampMats = new Set();
            let meshCount = 0;

            modelRoot.traverse((obj) => {
                if (obj.name) {
                    namedObjects.set(obj.name, obj);
                }

                if (!obj.isMesh) return;
                meshCount += 1;

                const isVidro = obj.name.includes('Vidros') || obj.parent?.name?.includes('Vidros');
                const isAgua = obj.name.includes('Agua') || obj.parent?.name?.includes('Agua');
                obj.castShadow = !isVidro && !isAgua;
                obj.receiveShadow = true;

                const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
                mats.forEach((mat) => {
                    if (!mat || seenLampMats.has(mat)) return;
                    const matName = mat.name || '';
                    if (matName === 'M_Lamp_Emissive' || matName.startsWith('M_Lamp_Emissive.')) {
                        seenLampMats.add(mat);
                        lampMaterials.push(mat);
                        mat.emissiveIntensity = THEME_PRESETS[currentTheme].lampEmissive;
                    } else if (matName === 'M_Lamp_Interior_Warm' || matName.startsWith('M_Lamp_Interior_Warm.')) {
                        seenLampMats.add(mat);
                        lampInteriorMaterials.push(mat);
                        mat.emissiveIntensity = THEME_PRESETS[currentTheme].lampInteriorWarm;
                    }
                });
            });

            // Clone SM_Esporte_Vidros materials so X-Ray opacity stays isolated to the sport hall.
            const sportGlassObj = namedObjects.get('SM_Esporte_Vidros');
            if (sportGlassObj) {
                sportGlassObj.traverse((child) => {
                    if (!child.isMesh || !child.material) return;
                    if (Array.isArray(child.material)) {
                        child.material = child.material.map((m) => m.clone());
                    } else {
                        child.material = child.material.clone();
                    }
                    const clonedMats = Array.isArray(child.material) ? child.material : [child.material];
                    clonedMats.forEach((mat) => {
                        if (!mat) return;
                        sportGlassEntries.push({
                            mat,
                            baseOpacity: typeof mat.opacity === 'number' ? mat.opacity : 1.0,
                            baseTransparent: Boolean(mat.transparent),
                            baseDepthWrite: mat.depthWrite !== false,
                        });
                    });
                });
            }

            roofMesh = namedObjects.get('SM_Esporte_Cobertura') || null;
            if (roofMesh) {
                roofBaseY = roofMesh.position.y;
            }

            scene.add(modelRoot);

            const box = new THREE.Box3().setFromObject(modelRoot);
            box.getCenter(modelCenter);
            box.getSize(modelSize);

            const diag = Math.max(modelSize.length(), 20);
            const maxDim = Math.max(modelSize.x, modelSize.y, modelSize.z, 20);

            if (scene.fog) {
                scene.fog.near = Math.max(190, diag * 1.35);
                scene.fog.far = Math.max(440, diag * 3.1);
            }

            const halfShadow = maxDim * 0.65;
            keyLight.target.position.set(modelCenter.x, 0, modelCenter.z);
            keyLight.target.updateMatrixWorld();
            keyLight.shadow.camera.left = -halfShadow;
            keyLight.shadow.camera.right = halfShadow;
            keyLight.shadow.camera.top = halfShadow;
            keyLight.shadow.camera.bottom = -halfShadow;
            keyLight.shadow.camera.far = Math.max(260, diag * 2.2);
            keyLight.shadow.camera.updateProjectionMatrix();

            defaultMinDistance = 4.5;
            defaultMaxDistance = Math.max(260, maxDim * 2.2);

            isLoaded = true;
            loadError = null;

            flyCameraToStation(currentStation, { immediate: true });
            updateBeaconTransformsAndVisibility();
            if (xrayEnabled) {
                setXRay(true, { internal: true });
            }

            requestRender();

            window.dispatchEvent(new CustomEvent('ceu-model-loaded', {
                detail: {
                    center: modelCenter.toArray(),
                    size: modelSize.toArray(),
                    meshCount,
                },
            }));
        },
        undefined,
        (error) => {
            loadError = (error && error.message) ? error.message : 'Erro ao carregar modelo 3D.';
            console.error('[CEUStage] Failed to load GLB:', error);
            window.dispatchEvent(new CustomEvent('ceu-model-error', {
                detail: {
                    message: loadError,
                    error,
                },
            }));
        }
    );

    // Resize handling
    function syncRendererSizes() {
        const w = canvas.clientWidth || window.innerWidth;
        const h = canvas.clientHeight || window.innerHeight;
        if (!w || !h) return;
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        renderer.setSize(w, h, false);
        if (cssRenderer) {
            cssRenderer.setSize(w, h);
        }
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        cssCamera.aspect = w / h;
        cssCamera.updateProjectionMatrix();
    }

    function handleResize() {
        syncRendererSizes();
        const prevFlat = effectiveFlat;
        refreshEffectiveFlat();
        if (prevFlat !== effectiveFlat && !effectiveFlat) {
            // Re-frame active station cleanly when returning from mobile flat view to desktop 3D
            flyCameraToStation(currentStation, { immediate: true });
        }
        requestRender();
        if (window.requestAnimationFrame) {
            window.requestAnimationFrame(() => {
                syncRendererSizes();
                renderCssOverlay();
                requestRender();
            });
        }
    }

    if (typeof ResizeObserver !== 'undefined') {
        const ro = new ResizeObserver(handleResize);
        ro.observe(canvas);
    }
    window.addEventListener('resize', handleResize);

    // Smart on-demand render loop (WebGLRenderer + CSS3DRenderer synchronized)
    function renderTick() {
        for (const tw of activeTweenSet) {
            if (!tw.isActive()) {
                activeTweenSet.delete(tw);
            }
        }
        const hasActiveTweens = activeTweenSet.size > 0;
        const autoOrbitActive = Boolean(controls.autoRotate);

        if (!needsRender && !autoOrbitActive && !hasActiveTweens) {
            return;
        }

        prevCamPos.copy(camera.position);
        prevCamQuat.copy(camera.quaternion);
        prevTarget.copy(controls.target);

        controls.update();
        if (controls.target.y < 0 && (!STATION_CONFIGS[currentStation]?.lockOrbit || freeOrbitEnabled)) {
            controls.target.y = 0;
        }
        updateBeaconTransformsAndVisibility();

        renderer.render(scene, camera);
        renderCssOverlay();

        const posDelta = prevCamPos.distanceToSquared(camera.position);
        const tgtDelta = prevTarget.distanceToSquared(controls.target);
        const rotDelta = 1 - Math.abs(prevCamQuat.dot(camera.quaternion));
        const dampingMoving = posDelta > 1e-7 || tgtDelta > 1e-7 || rotDelta > 1e-8;

        needsRender = autoOrbitActive || hasActiveTweens || dampingMoving;
    }

    if (gsapLib && gsapLib.ticker) {
        gsapLib.ticker.add(renderTick);
    } else {
        const rafLoop = () => {
            renderTick();
            requestAnimationFrame(rafLoop);
        };
        requestAnimationFrame(rafLoop);
    }

    const api = {
        registerStations: (cfg) => registerStations(cfg),
        setStation: (stationId, opts) => setStation(stationId, opts),
        setCamera: (presetId, opts) => setStation(presetId, opts),
        setFreeOrbit: (enabled) => setFreeOrbit(enabled),
        setFlatMode: (enabled) => setFlatMode(enabled),
        setTheme: (theme, opts) => setTheme(theme, opts),
        setXRay: (enabled) => setXRay(enabled),
        setAutoOrbit: (enabled) => setAutoOrbit(enabled),
        requestRender,
        getState: () => ({
            loaded: isLoaded,
            error: loadError,
            theme: currentTheme,
            station: currentStation,
            preset: currentStation,
            xray: xrayEnabled,
            autoOrbit: controls.autoRotate,
            freeOrbit: freeOrbitEnabled,
            flatMode: flatModeRequested,
            effectiveFlat,
        }),
    };

    window.CEUStage = api;
    return api;
}

if (document.readyState === 'loading') {
    window.addEventListener('DOMContentLoaded', initCEUStage, { once: true });
} else {
    initCEUStage();
}
