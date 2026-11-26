import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const MODEL_URL = '/static/models/ceu_modelo.glb';

const THEME_PRESETS = {
    light: {
        bg: 0xECEAE4,
        fog: 0xECEAE4,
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
        lampEmissive: 0.35,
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
        lampEmissive: 2.2,
    },
};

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

function initCEUStage() {
    const canvas = document.getElementById('ceu-viewport');
    if (!canvas) return null;

    const gsapLib = window.gsap || null;
    const reducedMotionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    const isReducedMotion = () => reducedMotionQuery.matches;

    let currentTheme = getInitialTheme();
    let currentPreset = 'overview';
    let xrayEnabled = false;
    let isLoaded = false;
    let loadError = null;
    let isUserInteracting = false;
    let lastProgressState = null;

    // On-demand render tracking
    let needsRender = true;
    const activeTweenSet = new Set();
    const prevCamPos = new THREE.Vector3();
    const prevCamQuat = new THREE.Quaternion();
    const prevTarget = new THREE.Vector3();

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

    // Scene, camera & renderer
    const initialCfg = THEME_PRESETS[currentTheme];
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(initialCfg.bg);
    scene.fog = new THREE.Fog(initialCfg.fog, 220, 520);

    const width = canvas.clientWidth || window.innerWidth || 1280;
    const height = canvas.clientHeight || window.innerHeight || 720;
    const camera = new THREE.PerspectiveCamera(42, width / height, 0.5, 900);
    camera.position.set(82, 48, 82);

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

    // Controls
    const controls = new OrbitControls(camera, canvas);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.maxPolarAngle = Math.PI * 0.485;
    controls.minDistance = 12;
    controls.maxDistance = 320;
    controls.autoRotate = false;
    controls.autoRotateSpeed = 0.75;
    controls.target.set(-8, 3, 0);
    controls.update();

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
    const sportGlassEntries = [];
    let roofMesh = null;
    let roofBaseY = 0;

    // Active tween handles
    let cameraTween = null;
    let xrayTween = null;
    let xrayGlassTweens = [];
    let progressLightTween = null;
    const themeTweens = [];

    function killCameraTween() {
        if (cameraTween) {
            cameraTween.kill();
            cameraTween = null;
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

    function getCombinedBox(names) {
        const box = new THREE.Box3();
        let found = false;
        for (const name of names) {
            const obj = namedObjects.get(name);
            if (obj) {
                box.expandByObject(obj);
                found = true;
            }
        }
        if (!found) return null;
        return {
            box,
            center: box.getCenter(new THREE.Vector3()),
            size: box.getSize(new THREE.Vector3()),
        };
    }

    function computePresetPose(presetId) {
        const cx = modelCenter.x;
        const cy = modelCenter.y;
        const cz = modelCenter.z;
        const sx = modelSize.x;
        const sy = modelSize.y;
        const sz = modelSize.z;

        if (presetId === 'courtyard') {
            const main = getCombinedBox(['SM_Cultura_Estrutura', 'SM_CEMEI_Estrutura', 'SM_Passarela_Estrutura']);
            const c = main ? main.center : new THREE.Vector3(cx - sx * 0.15, 4.5, cz);
            const s = main ? main.size : new THREE.Vector3(sx * 0.55, 12, sz * 0.56);
            return {
                target: new THREE.Vector3(c.x - s.x * 0.08, 4.2, c.z),
                position: new THREE.Vector3(c.x + s.x * 0.58, 13.8, c.z + s.z * 0.22),
            };
        }

        if (presetId === 'sports') {
            const sport = getCombinedBox(['SM_Esporte_Estrutura', 'SM_Esporte_Cobertura']);
            const c = sport ? sport.center : new THREE.Vector3(cx + sx * 0.30, 5.5, cz - sz * 0.17);
            const s = sport ? sport.size : new THREE.Vector3(22, 11.5, 44);
            return {
                target: new THREE.Vector3(c.x, Math.max(4.5, c.y * 0.85), c.z),
                position: new THREE.Vector3(
                    c.x + Math.max(34, s.x * 1.55),
                    Math.max(24, s.y * 2.15),
                    c.z + Math.max(36, s.z * 0.82)
                ),
            };
        }

        if (presetId === 'totem') {
            const totem = getCombinedBox(['SM_Praca_Totem']);
            const c = totem ? totem.center : new THREE.Vector3(cx - sx * 0.09, 2.5, cz + sz * 0.43);
            return {
                target: new THREE.Vector3(c.x + 1.5, Math.max(2.4, c.y), c.z - 2.0),
                position: new THREE.Vector3(c.x - 13.5, Math.max(5.0, c.y + 2.6), c.z + 18.5),
            };
        }

        if (presetId === 'towers') {
            const towers = getCombinedBox(['SM_Torres_Agua']);
            const c = towers ? towers.center : new THREE.Vector3(cx + sx * 0.18, 10.5, cz + sz * 0.20);
            return {
                target: new THREE.Vector3(c.x, Math.max(9.5, c.y * 0.92), c.z),
                position: new THREE.Vector3(c.x - 20.0, Math.max(15.0, c.y + 4.8), c.z + 27.0),
            };
        }

        // Default: 'overview'
        return {
            target: new THREE.Vector3(cx - sx * 0.08, Math.max(2.2, cy * 0.24), cz + sz * 0.02),
            position: new THREE.Vector3(cx + sx * 0.62, Math.max(40, sy * 2.15), cz + sz * 0.88),
        };
    }

    function setCamera(presetId, options = {}) {
        const targetPreset = ['overview', 'courtyard', 'sports', 'totem', 'towers'].includes(presetId)
            ? presetId
            : 'overview';
        currentPreset = targetPreset;

        if (!isLoaded) {
            return;
        }

        const { position, target } = computePresetPose(targetPreset);
        const immediate = Boolean(options.immediate) || isReducedMotion();

        killCameraTween();

        // Flush any residual OrbitControls inertia before starting a preset transition.
        const wasDamping = controls.enableDamping;
        controls.enableDamping = false;
        controls.update();
        controls.enableDamping = wasDamping;

        if (immediate || !gsapLib) {
            camera.position.copy(position);
            controls.target.copy(target);
            controls.update();
            requestRender();
        } else {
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
                    controls.update();
                },
            });
        }

        window.dispatchEvent(new CustomEvent('ceu-camera-changed', {
            detail: { preset: targetPreset },
        }));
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

        lampMaterials.forEach((mat) => {
            themeTweens.push(runTween(mat, {
                emissiveIntensity: cfg.lampEmissive,
                duration,
                ease: 'power2.out',
            }));
        });
    }

    function setXRay(enabled) {
        const next = Boolean(enabled);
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
                    if (!mat) return;
                    if (mat.name === 'M_Lamp_Emissive' && !seenLampMats.has(mat)) {
                        seenLampMats.add(mat);
                        lampMaterials.push(mat);
                        mat.emissiveIntensity = THEME_PRESETS[currentTheme].lampEmissive;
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

            controls.minDistance = Math.max(10, maxDim * 0.08);
            controls.maxDistance = Math.max(240, maxDim * 2.1);

            isLoaded = true;
            loadError = null;

            setCamera(currentPreset, { immediate: true });
            if (xrayEnabled) {
                setXRay(true);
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
    function handleResize() {
        const w = canvas.clientWidth || window.innerWidth;
        const h = canvas.clientHeight || window.innerHeight;
        if (!w || !h) return;
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        renderer.setSize(w, h, false);
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        requestRender();
    }

    if (typeof ResizeObserver !== 'undefined') {
        const ro = new ResizeObserver(handleResize);
        ro.observe(canvas);
    }
    window.addEventListener('resize', handleResize);

    // Smart on-demand render loop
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
        renderer.render(scene, camera);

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
        setTheme: (theme) => setTheme(theme),
        setCamera: (presetId, opts) => setCamera(presetId, opts),
        setXRay: (enabled) => setXRay(enabled),
        setAutoOrbit: (enabled) => setAutoOrbit(enabled),
        requestRender,
        getState: () => ({
            loaded: isLoaded,
            error: loadError,
            theme: currentTheme,
            preset: currentPreset,
            xray: xrayEnabled,
            autoOrbit: controls.autoRotate,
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
