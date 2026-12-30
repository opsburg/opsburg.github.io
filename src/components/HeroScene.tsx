"use client";

import * as THREE from "three";
import SceneMount from "./scene/SceneMount";
import { COLORS, ENGINE, createStage, ease, makeAirship, makeAutomaton, part, run, seaOfClouds, swap } from "./scene/kit";

/*
 * The hero: Opsburg floating over a sea of clouds, at night or by day with the theme. The city is the
 * "hero" model, laid out in Blender (blender/build.py): this file gives it its weather and its moving parts.
 * Every ten seconds a storm rolls in and lightning strikes a boiler house: its windows go dark and a red
 * lamp blinks. A brass automaton flies out of the clocktower, repairs it with a shower of sparks, the
 * lights come back and the lamp turns green. The city keeps flying. Plain three.js, no post-processing.
 */

function build(container: HTMLDivElement, reducedMotion: boolean, library: THREE.Object3D) {
  const stage = createStage(container, library);
  const { scene, camera, track, basic, mat, piece, skin } = stage;
  const clouds = seaOfClouds(stage, 260);

  // Warm glow from the windows: strong at night, a hint by day
  const cityGlow = new THREE.PointLight(COLORS.window, 18, 30, 1.6);
  cityGlow.position.set(0, 4, 3);
  scene.add(cityGlow);

  // ---------- the city ----------
  const city = new THREE.Group();
  scene.add(city);
  const hero = piece("hero");
  city.add(hero);
  city.updateMatrixWorld(true);
  /** Where a part of the model is, in the city's coordinates. */
  const at = (node: THREE.Object3D) => city.worldToLocal(node.getWorldPosition(new THREE.Vector3()));

  const hourHand = part(hero, "hand_hour");
  const minuteHand = part(hero, "hand_minute");
  const gear = part(hero, "hero_gear");
  const smallGear = part(hero, "hero_gear_small");

  // The second boiler house is the one the storm strikes: its windows and its tank can go dark
  const struck = part(hero, "hero_boiler_b");
  const struckWindowMat = basic(COLORS.window);
  const struckEngine = mat(ENGINE);
  swap(struck, skin.window, struckWindowMat);
  swap(struck, skin.engine, struckEngine);
  const STRIKE = at(part(struck, "roof"));
  // The automaton waits beside the clocktower's spire
  const HOME = at(part(hero, "top")).add(new THREE.Vector3(1.0, -0.9, 0.6));

  const chimneyTops: THREE.Vector3[] = [];
  hero.traverse((child) => {
    if (/__steam_\d$/.test(child.name)) chimneyTops.push(at(child));
  });

  // The alarm lamp on the struck boiler's mast: red while broken, green once repaired
  const lampMat = basic(COLORS.red);
  const lamp = new THREE.Mesh(track(new THREE.SphereGeometry(0.2, 10, 8)), lampMat);
  lamp.position.copy(at(part(struck, "lamp")));
  city.add(lamp);

  stage.fuse(hero, [hourHand, minuteHand, gear, smallGear]);

  // Satellite islands: observatory and lightning spire
  const satellites: { group: THREE.Group; base: THREE.Vector3; phase: number }[] = [];
  const satellite = (radius: number, depth: number, model: string, base: THREE.Vector3, phase: number) => {
    const group = stage.island(radius, depth);
    const building = piece(model);
    building.position.y = 0.5;
    group.add(building);
    scene.add(group);
    satellites.push({ group, base, phase });
  };
  // High and far back, so it stays clear of the headline
  satellite(2.2, 3.4, "observatory", new THREE.Vector3(-8.5, 9, -14), 1.3);
  satellite(1.8, 3, "spire", new THREE.Vector3(10.5, 4, -6), 2.6);

  // Loose rocks drifting around the city
  const rocks = (
    [
      ["rock_a", 8.4, -4.6, 2.5, 1.2],
      ["rock_b", 9.6, -2.2, -1.5, 0.9],
      ["rock_a", 6.8, 8.2, -10, 1.5],
      ["rock_b", -5.2, -7.4, -5, 1.4],
    ] as const
  ).map(([model, x, y, z, size], i) => {
    const rock = piece(model);
    rock.scale.setScalar(size);
    scene.add(rock);
    return { rock, base: new THREE.Vector3(x, y, z), phase: i * 1.7 };
  });

  const { group: airship, propeller } = makeAirship(stage);
  scene.add(airship);

  // ---------- the storm and the automaton ----------
  // A dark cloud that drifts in over the boiler
  const storm = new THREE.Group();
  const stormMat = track(new THREE.MeshStandardMaterial({ color: 0x2b3445, roughness: 1, flatShading: true, transparent: true, opacity: 0.95 }));
  const puffGeo = track(new THREE.IcosahedronGeometry(1, 1));
  [
    [0, 0, 0, 1.8],
    [1.8, -0.3, 0.4, 1.4],
    [-1.7, -0.2, -0.3, 1.5],
    [0.6, 0.8, -0.5, 1.3],
    [-0.8, 0.6, 0.6, 1.2],
    [2.9, -0.5, -0.2, 1],
    [-2.8, -0.4, 0.3, 1],
  ].forEach(([x, y, z, s]) => {
    const puff = new THREE.Mesh(puffGeo, stormMat);
    puff.position.set(x, y, z);
    puff.scale.set(s * 1.3, s * 0.8, s);
    storm.add(puff);
  });
  city.add(storm);
  // Low enough to stay in the frame under the navigation, and off to the side of the clocktower
  const STORM_HEIGHT = 8.9;
  const STORM_ASIDE = 1.3;

  // The bolt: a zigzag from the cloud to the roof
  const boltPath = new THREE.CurvePath<THREE.Vector3>();
  const boltPoints = [
    [0.3, 1],
    [-0.5, 0.78],
    [0.6, 0.58],
    [-0.3, 0.34],
    [0.2, 0.14],
    [0, 0],
  ].map(([dx, up], i) => new THREE.Vector3(STRIKE.x + dx, STRIKE.y + (STORM_HEIGHT - 1 - STRIKE.y) * up, STRIKE.z + (i % 2 ? 0.1 : -0.1) * Math.sign(up)));
  for (let i = 0; i < boltPoints.length - 1; i++) boltPath.add(new THREE.LineCurve3(boltPoints[i], boltPoints[i + 1]));
  const boltMat = basic(0xe8f4ff, { transparent: true, opacity: 0 });
  const bolt = new THREE.Mesh(track(new THREE.TubeGeometry(boltPath, 40, 0.09, 5, false)), boltMat);
  city.add(bolt);
  const flash = new THREE.PointLight(0xcfe3ff, 0, 40, 1.5);
  flash.position.set(STRIKE.x, STRIKE.y + 3, STRIKE.z + 1.4);
  city.add(flash);

  const { group: automaton, ring } = makeAutomaton(stage);
  automaton.scale.setScalar(1.25);
  automaton.position.copy(HOME);
  city.add(automaton);

  // Sparks while it repairs
  const sparkCount = 28;
  const sparkPos = new Float32Array(sparkCount * 3);
  const sparkGeo = track(new THREE.BufferGeometry());
  sparkGeo.setAttribute("position", new THREE.BufferAttribute(sparkPos, 3));
  const sparkMat = track(new THREE.PointsMaterial({ color: COLORS.brassLight, size: 0.14, transparent: true, opacity: 0 }));
  city.add(new THREE.Points(sparkGeo, sparkMat));

  // Steam from the chimneys
  const steamGeo = track(new THREE.SphereGeometry(0.22, 6, 4));
  const steamMat = track(new THREE.MeshStandardMaterial({ color: 0xd9d2c3, transparent: true, opacity: 0.5, flatShading: true }));
  const steam = Array.from({ length: 40 }, (_, i) => {
    const mesh = new THREE.Mesh(steamGeo, steamMat);
    city.add(mesh);
    return { mesh, source: chimneyTops[i % chimneyTops.length], offset: Math.random() };
  });

  // Storm cycle, 10 s: the storm comes in (0–2), lightning (2), broken (2.2–7), the automaton flies out
  // (2.6–4.2), repairs (4.2–6.8), lights back and a green lamp (7–8.2), the automaton flies home (7–8.6)
  const CYCLE = 10;
  const flyPoint = new THREE.Vector3();
  const fly = (from: THREE.Vector3, to: THREE.Vector3, u: number, out: THREE.Vector3) => {
    const k = ease(u);
    out.lerpVectors(from, to, k);
    out.y += Math.sin(k * Math.PI) * 1.6;
    return out;
  };
  const REPAIR = STRIKE.clone().add(new THREE.Vector3(0.2, 1.1, 0.9));

  const frame = (t: number) => {
    const p = t % CYCLE;

    // The storm drifts in from the right, then leaves to the left and fades
    const arrive = ease(p / 2);
    const leave = ease((p - 6) / 3.5);
    storm.position.set(STRIKE.x + STORM_ASIDE + (1 - arrive) * 14 - leave * 16, STORM_HEIGHT + leave * 2, STRIKE.z);
    stormMat.opacity = 0.95 * arrive * (1 - leave);
    storm.visible = stormMat.opacity > 0.02;

    // Lightning
    const strike = p >= 2 && p < 2.35;
    boltMat.opacity = strike ? (Math.sin(p * 90) > -0.3 ? 1 : 0.2) : 0;
    flash.intensity = strike ? 70 : 0;

    // Broken, then repaired
    const broken = p >= 2.2 && p < 7;
    struckWindowMat.color.setHex(broken ? COLORS.dim : COLORS.window);
    struckEngine.emissiveIntensity = broken ? 0 : (ENGINE.emissiveIntensity ?? 0);
    if (broken) {
      lamp.visible = Math.sin(p * 9) > 0;
      lampMat.color.setHex(COLORS.red);
    } else if (p >= 7 && p < 8.2) {
      lamp.visible = true;
      lampMat.color.setHex(COLORS.green);
    } else {
      lamp.visible = false;
    }
    cityGlow.intensity = (broken ? 14 : 18) * stage.env.glow;

    // The automaton: out, repair, home
    if (p >= 2.6 && p < 4.2) {
      automaton.position.copy(fly(HOME, REPAIR, (p - 2.6) / 1.6, flyPoint));
    } else if (p >= 4.2 && p < 7) {
      automaton.position.set(REPAIR.x + Math.sin(p * 6) * 0.08, REPAIR.y + Math.sin(p * 4) * 0.12, REPAIR.z);
    } else if (p >= 7 && p < 8.6) {
      automaton.position.copy(fly(REPAIR, HOME, (p - 7) / 1.6, flyPoint));
    } else {
      automaton.position.set(HOME.x, HOME.y + Math.sin(t * 2) * 0.1, HOME.z);
    }
    ring.rotation.y = t * 6;
    automaton.lookAt(camera.position);

    const repairing = p >= 4.4 && p < 6.8;
    sparkMat.opacity = repairing ? 0.9 : 0;
    if (repairing) {
      for (let i = 0; i < sparkCount; i++) {
        const a = Math.random() * Math.PI * 2;
        const r = Math.random() * 0.7;
        sparkPos[i * 3] = STRIKE.x + Math.cos(a) * r;
        sparkPos[i * 3 + 1] = STRIKE.y + 0.3 + Math.random() * 0.6;
        sparkPos[i * 3 + 2] = STRIKE.z + 0.6 + Math.sin(a) * r * 0.5;
      }
      sparkGeo.attributes.position.needsUpdate = true;
    }

    // Everything keeps flying
    city.position.y = Math.sin(t * 0.6) * 0.35;
    city.rotation.y = Math.sin(t * 0.15) * 0.08;
    gear.rotation.z = t * 0.5;
    // Nine teeth against fourteen: the small one turns the other way, faster
    smallGear.rotation.z = 0.2 - t * 0.5 * (14 / 9);
    hourHand.rotation.z = -t * 0.05;
    minuteHand.rotation.z = -t * 0.6;
    satellites.forEach((s) => {
      s.group.position.set(s.base.x, s.base.y + Math.sin(t * 0.7 + s.phase) * 0.5, s.base.z);
    });
    rocks.forEach((r) => {
      r.rock.position.set(r.base.x, r.base.y + Math.sin(t * 0.5 + r.phase) * 0.4, r.base.z);
      r.rock.rotation.y = t * 0.1 + r.phase;
    });
    const a = t * 0.12;
    airship.position.set(Math.cos(a) * 14, 9 + Math.sin(t * 0.5) * 0.6, Math.sin(a) * 9 - 2);
    airship.rotation.y = -a + Math.PI / 2;
    propeller.rotation.x = t * 18;
    steam.forEach((s) => {
      const u = (s.offset + t * 0.25) % 1;
      s.mesh.position.set(s.source.x + Math.sin(u * 6 + s.offset * 10) * 0.25, s.source.y + u * 2.6, s.source.z - u * 0.6);
      s.mesh.scale.setScalar(0.6 + u * 1.6);
    });
    clouds(t);
  };

  // The city is the protagonist: close up and filling the frame's height. Wide screens frame it on the
  // right, past the headline; narrow ones put it across the top, with the rock running down behind the text.
  const tan = Math.tan(THREE.MathUtils.degToRad(19));
  return run(stage, container, {
    reducedMotion,
    // One still frame, mid-repair, so the story is still told
    still: 5,
    frame,
    layout: (aspect) => {
      if (aspect > 1.1) {
        const distance = 32;
        // Shift the view left so the city sits about two thirds of the way across
        const shift = 0.34 * tan * distance * aspect;
        return { base: new THREE.Vector3(-shift + 1, 6.5, distance), target: new THREE.Vector3(-shift, 1.2, 0) };
      }
      // Fit the main island across the width
      const distance = Math.max(7.6 / (tan * aspect), 26);
      return { base: new THREE.Vector3(0, 4, distance), target: new THREE.Vector3(0, -0.6, 0) };
    },
  });
}

export default function HeroScene() {
  return <SceneMount build={build} />;
}
