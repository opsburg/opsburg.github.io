import type * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

/*
 * The buildings, islands, airship and automaton of the page scenes, modelled in Blender. blender/build.py
 * writes public/models/opsburg.glb: every model once, standing on the origin, plus "hero", the home page's
 * city already laid out. Meshes carry no normals (the scenes shade flat) and a vertex colour with the
 * ambient occlusion baked in. Materials are matched by name in kit.ts.
 */

const MODELS_URL = "/models/opsburg.glb";

let pending: Promise<THREE.Object3D> | undefined;

/** Loads the library once per visit, however many scenes ask for it. */
export function loadModels(): Promise<THREE.Object3D> {
  pending ??= new GLTFLoader()
    .loadAsync(MODELS_URL)
    .then((gltf) => gltf.scene)
    .catch((error) => {
      // A failed download can be tried again by the next scene
      pending = undefined;
      throw error;
    });
  return pending;
}
