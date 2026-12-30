import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { getTheme, onThemeChange } from "@/lib/theme";

/*
 * Shared pieces for the page scenes: a sky over a sea of clouds (night in the dark theme, day in the light one),
 * the buildings, islands, airship and automaton modelled in Blender (blender/, loaded by models.ts), text
 * labels, and a render loop that pauses when the scene is off screen or the tab is hidden. Everything is
 * flat-shaded. Plain three.js, no post-processing.
 */

export const COLORS = {
  notte: 0x0a1e35,
  deep: 0x071629,
  high: 0x11294a,
  brass: 0xc9952a,
  brassLight: 0xe6c06a,
  copper: 0xb4642e,
  cream: 0xf6ecd3,
  verdigris: 0x2f8a78,
  green: 0x5fc2aa,
  red: 0xff5a4a,
  amber: 0xf2a93b,
  rock: 0x4b5262,
  rockDark: 0x2c3140,
  grass: 0x4d6b3c,
  leaf: 0x3c5a3a,
  cobble: 0x6b6259,
  wall: 0x6a5443,
  wallDark: 0x4a3a2e,
  stone: 0x8a7b68,
  timber: 0x3a2c22,
  iron: 0x2b2f38,
  window: 0xf1d27a,
  lamp: 0xffd98a,
  eye: 0x8fbbe2,
  off: 0x3a3026,
  // A window with nobody home
  dim: 0x221b15,
};

/** A boiler's tank: brass with a copper glow. A scene that dims one makes its own copy. */
export const ENGINE: THREE.MeshStandardMaterialParameters = {
  color: COLORS.brass,
  emissive: COLORS.copper,
  emissiveIntensity: 0.4,
  metalness: 0.7,
  roughness: 0.35,
  vertexColors: true,
};

/** A named part of a model: its own name, or the name after the last double underscore ("clocktower__hand_hour"). */
export function part(root: THREE.Object3D, name: string): THREE.Object3D {
  let found: THREE.Object3D | undefined;
  root.traverse((child) => {
    if (!found && (child.name === name || child.name.endsWith(`__${name}`))) found = child;
  });
  if (!found) throw new Error(`The model has no part named "${name}"`);
  return found;
}

/** Gives the meshes under root a material of their own in place of a shared one, so they can change alone. */
export function swap(root: THREE.Object3D, from: THREE.Material, to: THREE.Material) {
  root.traverse((child) => {
    const mesh = child as THREE.Mesh;
    if (mesh.isMesh && mesh.material === from) mesh.material = to;
  });
}

export type Cleanup = () => void;

/** The sky and the light for each theme: "Ottone e Notte" at night, a hazy brass afternoon by day. */
const SKIES = {
  night: {
    top: COLORS.deep,
    mid: COLORS.high,
    horizon: 0x3d3340,
    fog: COLORS.notte,
    stars: 0.8,
    hemiSky: 0x9fb7d6,
    hemiGround: 0x3a2c20,
    hemi: 0.95,
    sun: 0xd6e2f5,
    sunIntensity: 1.6,
    exposure: 1.3,
    clouds: 0x6f7f96,
    cloudOpacity: 0.55,
    glow: 1,
    bounce: 0x7f93b4,
    bounceIntensity: 0.9,
    reflections: 0.55,
  },
  day: {
    top: 0x5f9dd6,
    mid: 0xa9cde6,
    horizon: 0xf3dfb6,
    fog: 0xd6e2e6,
    stars: 0,
    hemiSky: 0xe6f1ff,
    hemiGround: 0x9a7d55,
    hemi: 1.5,
    sun: 0xfff0d4,
    sunIntensity: 2.6,
    exposure: 1.05,
    clouds: 0xf7f4ee,
    cloudOpacity: 0.9,
    // Window and lamp glows are for the night: by day they only warm the walls a little
    glow: 0.3,
    bounce: 0xf7f4ee,
    bounceIntensity: 0.7,
    reflections: 0.5,
  },
};

export function supportsWebGL(): boolean {
  try {
    const canvas = document.createElement("canvas");
    return Boolean(canvas.getContext("webgl2") || canvas.getContext("webgl"));
  } catch {
    return false;
  }
}

export const ease = (x: number) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
export const clamp01 = (x: number) => Math.min(1, Math.max(0, x));

/** library: the scene of the Blender-built models, from loadModels(). */
export function createStage(container: HTMLDivElement, library: THREE.Object3D) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  // Full-bleed canvases: 1.5x is sharp enough with antialiasing and far cheaper than 2x or 3x
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.3;
  renderer.domElement.setAttribute("aria-hidden", "true");
  renderer.domElement.style.display = "block";
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const fog = new THREE.FogExp2(COLORS.notte, 0.012);
  scene.fog = fog;
  const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 400);

  const disposables: { dispose: () => void }[] = [];
  const track = <T extends { dispose: () => void }>(item: T): T => {
    disposables.push(item);
    return item;
  };
  const mat = (params: THREE.MeshStandardMaterialParameters) =>
    track(new THREE.MeshStandardMaterial({ flatShading: true, roughness: 0.8, metalness: 0.1, ...params }));
  const basic = (color: number, params: THREE.MeshBasicMaterialParameters = {}) =>
    track(new THREE.MeshBasicMaterial({ color, ...params }));

  const m = {
    brass: mat({ color: COLORS.brass, metalness: 0.75, roughness: 0.35 }),
    copper: mat({ color: COLORS.copper, metalness: 0.6, roughness: 0.45 }),
    wall: mat({ color: COLORS.wall }),
    // Lit from inside: unlit materials, so night lighting never greys them out
    window: basic(COLORS.window),
    clock: basic(COLORS.cream),
  };

  // The models' materials, by the name each one carries in the file. The lit ones are multiplied by the
  // shading baked into the vertices in Blender; a mesh built here in code has none, so it uses `m` instead.
  const lit = (color: number, params: THREE.MeshStandardMaterialParameters = {}) => mat({ color, vertexColors: true, ...params });
  const skin: Record<string, THREE.Material> = {
    brass: lit(COLORS.brass, { metalness: 0.75, roughness: 0.35 }),
    copper: lit(COLORS.copper, { metalness: 0.6, roughness: 0.45 }),
    verdigris: lit(COLORS.verdigris, { metalness: 0.3, roughness: 0.6 }),
    iron: lit(COLORS.iron, { metalness: 0.5, roughness: 0.6 }),
    engine: mat(ENGINE),
    wall: lit(COLORS.wall),
    wallDark: lit(COLORS.wallDark),
    stone: lit(COLORS.stone),
    timber: lit(COLORS.timber),
    rock: lit(COLORS.rock),
    rockDark: lit(COLORS.rockDark),
    grass: lit(COLORS.grass),
    leaf: lit(COLORS.leaf),
    cobble: lit(COLORS.cobble),
    cream: lit(COLORS.cream, { roughness: 0.6 }),
    dark: lit(COLORS.notte),
    window: m.window,
    lamp: basic(COLORS.lamp),
    clock: m.clock,
    eye: basic(COLORS.eye),
  };

  /** A copy of a model from the library, in this stage's materials. The geometry stays the library's own. */
  const piece = (name: string) => {
    const source = library.children.find((child) => child.name === name);
    if (!source) throw new Error(`The library has no model named "${name}"`);
    const copy = source.clone(true);
    copy.traverse((child) => {
      const mesh = child as THREE.Mesh;
      if (!mesh.isMesh) return;
      const { name: material } = mesh.material as THREE.Material;
      if (!skin[material]) throw new Error(`The model "${name}" uses a material this site has no colour for: "${material}"`);
      mesh.material = skin[material];
    });
    return copy;
  };

  /**
   * Bakes a model's still meshes into one mesh per material, so a city of a hundred pieces costs a couple
   * of dozen draw calls. moving: the parts that keep their own transform, with everything below them.
   */
  const fuse = (root: THREE.Object3D, moving: THREE.Object3D[]) => {
    root.updateMatrixWorld(true);
    const toRoot = root.matrixWorld.clone().invert();
    const kept = new Set<THREE.Object3D>();
    moving.forEach((object) => object.traverse((child) => kept.add(child)));
    const byMaterial = new Map<THREE.Material, THREE.BufferGeometry[]>();
    const fused: THREE.Mesh[] = [];
    root.traverse((child) => {
      const mesh = child as THREE.Mesh;
      if (!mesh.isMesh || kept.has(mesh) || Array.isArray(mesh.material)) return;
      const geometry = mesh.geometry.clone().applyMatrix4(new THREE.Matrix4().multiplyMatrices(toRoot, mesh.matrixWorld));
      byMaterial.set(mesh.material, [...(byMaterial.get(mesh.material) ?? []), geometry]);
      fused.push(mesh);
    });
    fused.forEach((mesh) => mesh.removeFromParent());
    byMaterial.forEach((geometries, material) => {
      const merged = mergeGeometries(geometries, false);
      geometries.forEach((geometry) => geometry.dispose());
      if (!merged) throw new Error(`The meshes in "${material.name}" don't share the same attributes and can't be fused`);
      root.add(new THREE.Mesh(track(merged), material));
    });
  };

  // Sky: a vertical gradient on a large inverted sphere, with a warm haze near the horizon
  const skyUniforms = {
    top: { value: new THREE.Color(COLORS.deep) },
    mid: { value: new THREE.Color(COLORS.high) },
    horizon: { value: new THREE.Color(0x3d3340) },
  };
  const sky = new THREE.Mesh(
    track(new THREE.SphereGeometry(200, 32, 16)),
    track(
      new THREE.ShaderMaterial({
        side: THREE.BackSide,
        depthWrite: false,
        uniforms: skyUniforms,
        vertexShader:
          "varying vec3 vPos; void main(){ vPos = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }",
        fragmentShader:
          "uniform vec3 top; uniform vec3 mid; uniform vec3 horizon; varying vec3 vPos; void main(){ float h = normalize(vPos).y; vec3 c = mix(horizon, mid, smoothstep(-0.05, 0.25, h)); c = mix(c, top, smoothstep(0.25, 0.8, h)); gl_FragColor = vec4(c, 1.0); }",
      }),
    ),
  );
  scene.add(sky);

  const starCount = 1200;
  const starPos = new Float32Array(starCount * 3);
  for (let i = 0; i < starCount; i++) {
    const theta = Math.random() * Math.PI * 2;
    const phi = Math.acos(Math.random() * 0.9 + 0.1);
    starPos[i * 3] = 180 * Math.sin(phi) * Math.cos(theta);
    starPos[i * 3 + 1] = 180 * Math.cos(phi);
    starPos[i * 3 + 2] = 180 * Math.sin(phi) * Math.sin(theta);
  }
  const starGeo = track(new THREE.BufferGeometry());
  starGeo.setAttribute("position", new THREE.BufferAttribute(starPos, 3));
  const starMat = track(new THREE.PointsMaterial({ color: COLORS.cream, size: 0.45, transparent: true, opacity: 0.8, fog: false }));
  const stars = new THREE.Points(starGeo, starMat);
  scene.add(stars);

  // Cool moon and a faint sky fill at night, a warm sun and a bright fill by day
  const hemi = new THREE.HemisphereLight(0x9fb7d6, 0x3a2c20, 0.95);
  scene.add(hemi);
  const moon = new THREE.DirectionalLight(0xd6e2f5, 1.6);
  moon.position.set(-30, 40, 20);
  scene.add(moon);
  // Light bounced up from the sea of clouds, so the rock under an island keeps its shape
  const bounce = new THREE.DirectionalLight(0x7f93b4, 0.9);
  bounce.position.set(10, -30, 26);
  scene.add(bounce);

  // Brass needs something to reflect: a small environment made of the sky itself, with the moon or the sun
  // and the clouds below as bright patches. Rendered once per theme.
  const pmrem = track(new THREE.PMREMGenerator(renderer));
  const reflected = new THREE.Scene();
  const lightCard = (radius: number) => {
    const material = track(new THREE.MeshBasicMaterial({ fog: false }));
    const mesh = new THREE.Mesh(track(new THREE.SphereGeometry(radius, 12, 8)), material);
    reflected.add(mesh);
    return { mesh, material };
  };
  reflected.add(new THREE.Mesh(sky.geometry, sky.material));
  const reflectedSun = lightCard(34);
  reflectedSun.mesh.position.copy(moon.position).normalize().multiplyScalar(150);
  const reflectedClouds = lightCard(120);
  reflectedClouds.mesh.position.set(0, -190, 0);
  let environment: THREE.WebGLRenderTarget | undefined;
  disposables.push({ dispose: () => environment?.dispose() });

  /** day: whether the light theme is on. glow: the factor for a scene's own window and lamp lights. */
  const env = { day: false, glow: 1 };
  const themed: ((day: boolean) => void)[] = [];
  /** Registers a scene's own day/night changes; runs once now and again whenever the theme switches. */
  const onTheme = (apply: (day: boolean) => void) => {
    themed.push(apply);
    apply(env.day);
  };
  const applyTheme = () => {
    env.day = getTheme() === "light";
    const v = env.day ? SKIES.day : SKIES.night;
    skyUniforms.top.value.setHex(v.top);
    skyUniforms.mid.value.setHex(v.mid);
    skyUniforms.horizon.value.setHex(v.horizon);
    fog.color.setHex(v.fog);
    starMat.opacity = v.stars;
    stars.visible = v.stars > 0;
    hemi.color.setHex(v.hemiSky);
    hemi.groundColor.setHex(v.hemiGround);
    hemi.intensity = v.hemi;
    moon.color.setHex(v.sun);
    moon.intensity = v.sunIntensity;
    bounce.color.setHex(v.bounce);
    bounce.intensity = v.bounceIntensity;
    reflectedSun.material.color.setHex(v.sun).multiplyScalar(env.day ? 6 : 9);
    reflectedClouds.material.color.setHex(v.clouds).multiplyScalar(env.day ? 1.1 : 0.8);
    environment?.dispose();
    environment = pmrem.fromScene(reflected, 0.03, 1, 400);
    scene.environment = environment.texture;
    scene.environmentIntensity = v.reflections;
    renderer.toneMappingExposure = v.exposure;
    env.glow = v.glow;
    themed.forEach((apply) => apply(env.day));
  };
  applyTheme();

  const box = (w: number, h: number, d: number, material: THREE.Material) =>
    new THREE.Mesh(track(new THREE.BoxGeometry(w, h, d)), material);

  /** A floating island: grass on top at y = 0.5, rock hanging below. The model is one unit wide and 1.45 deep. */
  const island = (radius: number, depth: number) => {
    const g = new THREE.Group();
    const rock = piece("island");
    rock.scale.set(radius, depth / 1.45, radius);
    rock.position.y = 0.5;
    g.add(rock);
    return g;
  };

  const paneGeo = track(new THREE.PlaneGeometry(0.22, 0.3));
  /** Window panes on the front face of a box centred on its origin. */
  const windowsOn = (
    target: THREE.Object3D,
    w: number,
    h: number,
    d: number,
    rows: number,
    cols: number,
    material: THREE.Material,
  ) => {
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const pane = new THREE.Mesh(paneGeo, material);
        pane.position.set(-w / 2 + (w / (cols + 1)) * (c + 1), -h / 2 + (h / (rows + 1)) * (r + 1), d / 2 + 0.01);
        target.add(pane);
      }
    }
  };

  return { renderer, scene, camera, fog, disposables, track, mat, basic, m, skin, piece, fuse, box, island, windowsOn, env, onTheme, applyTheme };
}

export type Stage = ReturnType<typeof createStage>;

/** A sea of clouds drifting below the islands. Returns the per-frame update. */
export function seaOfClouds(stage: Stage, count = 220) {
  const geo = stage.track(new THREE.IcosahedronGeometry(1, 1));
  const material = stage.track(
    new THREE.MeshStandardMaterial({ color: 0x6f7f96, roughness: 1, flatShading: true, transparent: true, opacity: 0.55 }),
  );
  stage.onTheme((day) => {
    material.color.setHex(day ? SKIES.day.clouds : SKIES.night.clouds);
    material.opacity = day ? SKIES.day.cloudOpacity : SKIES.night.cloudOpacity;
  });
  const clouds = stage.track(new THREE.InstancedMesh(geo, material, count));
  const data = Array.from({ length: count }, () => ({
    x: (Math.random() - 0.5) * 160,
    y: -9 - Math.random() * 6,
    z: -70 + Math.random() * 90,
    s: 2 + Math.random() * 4.5,
    speed: 0.15 + Math.random() * 0.25,
  }));
  stage.scene.add(clouds);
  const dummy = new THREE.Object3D();
  const update = (t: number) => {
    data.forEach((c, i) => {
      dummy.position.set((((c.x + t * c.speed + 80) % 160) + 160) % 160 - 80, c.y, c.z);
      dummy.scale.set(c.s * 1.6, c.s * 0.6, c.s);
      dummy.updateMatrix();
      clouds.setMatrixAt(i, dummy.matrix);
    });
    clouds.instanceMatrix.needsUpdate = true;
  };
  update(0);
  return update;
}

/** The automaton, an AI agent: a brass body with a steam-blue eye, and a copper ring that spins around it. */
export function makeAutomaton(stage: Stage) {
  const group = stage.piece("automaton");
  const ring = part(group, "ring");
  ring.rotation.x = 0.35;
  return { group, ring };
}

/** The airship, a deploy: cream envelope, copper fins and gondola, a spinning propeller. Points along +x. */
export function makeAirship(stage: Stage) {
  const group = stage.piece("airship");
  return { group, propeller: part(group, "propeller") };
}

/** A brass plaque with text, always facing the camera. Height in world units; width follows the text. */
export function makeLabel(stage: Stage, text: string, height = 0.8) {
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d");
  const texture = stage.track(new THREE.CanvasTexture(canvas));
  texture.colorSpace = THREE.SRGBColorSpace;
  const material = stage.track(new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false, fog: false }));
  const sprite = new THREE.Sprite(material);
  const draw = () => {
    if (!ctx) return;
    const font = "700 88px Cinzel, Georgia, serif";
    ctx.font = font;
    const textWidth = Math.ceil(ctx.measureText(text).width);
    canvas.width = textWidth + 96;
    canvas.height = 144;
    ctx.font = font;
    ctx.fillStyle = "rgba(7, 22, 41, 0.82)";
    ctx.strokeStyle = "#c9952a";
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.roundRect(3, 3, canvas.width - 6, canvas.height - 6, 14);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#f6ecd3";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, canvas.width / 2, canvas.height / 2 + 3);
    texture.needsUpdate = true;
    sprite.scale.set((height * canvas.width) / canvas.height, height, 1);
  };
  draw();
  // Cinzel may not be loaded yet: ask for it, then draw again
  document.fonts?.load("700 88px Cinzel").then(draw).catch(() => undefined);
  return { sprite, material };
}

/** Sparks that burst from a point and fall back. Returns the trigger and the per-frame update. */
export function makeBurst(stage: Stage, parent: THREE.Object3D, count: number, color: number, size = 0.16) {
  const pos = new Float32Array(count * 3);
  const vel = Array.from({ length: count }, () => {
    const v = new THREE.Vector3(Math.random() - 0.5, Math.random() - 0.3, Math.random() - 0.5).normalize();
    return v.multiplyScalar(2.5 + Math.random() * 2);
  });
  const geo = stage.track(new THREE.BufferGeometry());
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  const material = stage.track(new THREE.PointsMaterial({ color, size, transparent: true, opacity: 0, depthWrite: false }));
  parent.add(new THREE.Points(geo, material));
  const origin = new THREE.Vector3();
  /** age: seconds since the burst started, at the given origin. */
  const update = (at: THREE.Vector3, age: number, life = 1.4) => {
    if (age < 0 || age > life) {
      material.opacity = 0;
      return;
    }
    origin.copy(at);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = origin.x + vel[i].x * age;
      pos[i * 3 + 1] = origin.y + vel[i].y * age - 1.6 * age * age;
      pos[i * 3 + 2] = origin.z + vel[i].z * age;
    }
    geo.attributes.position.needsUpdate = true;
    material.opacity = 1 - age / life;
  };
  return update;
}

type View = { base: THREE.Vector3; target: THREE.Vector3; fog?: number };

/**
 * Runs the scene: resize, a camera that leans toward the pointer, a loop that pauses off screen, a
 * single still frame under reduced motion, and the switch between night and day when the theme changes.
 * Returns the cleanup.
 */
export function run(
  stage: Stage,
  container: HTMLDivElement,
  options: { reducedMotion: boolean; still: number; layout: (aspect: number) => View; frame: (t: number) => void },
): Cleanup {
  const { renderer, camera, scene, fog } = stage;
  let view: View = options.layout(1);

  const pointer = { x: 0, y: 0 };
  const onPointer = (event: PointerEvent) => {
    pointer.x = (event.clientX / window.innerWidth) * 2 - 1;
    pointer.y = (event.clientY / window.innerHeight) * 2 - 1;
  };
  window.addEventListener("pointermove", onPointer, { passive: true });

  const render = (t: number) => {
    options.frame(t);
    camera.position.x += (view.base.x + pointer.x * 2 - camera.position.x) * 0.04;
    camera.position.y += (view.base.y - pointer.y * 1.1 - camera.position.y) * 0.04;
    camera.position.z = view.base.z;
    camera.lookAt(view.target);
    renderer.render(scene, camera);
  };

  const resize = () => {
    const { clientWidth: w, clientHeight: h } = container;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    renderer.domElement.style.width = "100%";
    renderer.domElement.style.height = "100%";
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    view = options.layout(camera.aspect);
    fog.density = view.fog ?? 0.012;
    camera.position.copy(view.base);
    if (options.reducedMotion) render(options.still);
  };
  const ro = new ResizeObserver(resize);
  ro.observe(container);
  resize();

  let visible = true;
  const io = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
  });
  io.observe(container);

  const offTheme = onThemeChange(() => {
    stage.applyTheme();
    if (options.reducedMotion) render(options.still);
  });

  const start = performance.now();
  let raf = 0;
  const loop = () => {
    raf = requestAnimationFrame(loop);
    if (visible && !document.hidden) render((performance.now() - start) / 1000);
  };
  if (options.reducedMotion) render(options.still);
  else loop();

  return () => {
    cancelAnimationFrame(raf);
    offTheme();
    io.disconnect();
    ro.disconnect();
    window.removeEventListener("pointermove", onPointer);
    stage.disposables.forEach((d) => d.dispose());
    renderer.dispose();
    renderer.domElement.remove();
  };
}
