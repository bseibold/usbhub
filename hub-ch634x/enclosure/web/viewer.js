// Exploded view of the hub in its enclosure: the GLB files of
// enclosure.py --web (manifest.json), moved apart along y by the slider.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { DRACOLoader } from "three/addons/loaders/DRACOLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const canvas = document.getElementById("view");
const stage = document.getElementById("stage");
const status = document.getElementById("status");
const slider = document.getElementById("explode");

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
// Neutral tone mapping keeps light colours light without washing them out
// (ACES pushes near-white to white).
renderer.toneMapping = THREE.NeutralToneMapping;

const scene = new THREE.Scene();
// Lit like a CAD viewer: a key light from the upper left of the view, which
// turns with the camera, so faces at different angles (engraved text, edges)
// differ in brightness from any side; little ambient light. The room only
// gives metals something to reflect.
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.3;
scene.add(new THREE.HemisphereLight(0xffffff, 0x8090a0, 0.45));

const camera = new THREE.PerspectiveCamera(35, 1, 0.002, 5);
scene.add(camera);
const ahead = new THREE.Object3D();
ahead.position.set(0, 0, -1);
camera.add(ahead);
for (const [x, y, z, i] of [[-0.6, 0.8, 0.4, 2.2], [0.8, -0.2, 0.5, 0.5]]) {   // key, fill
  const light = new THREE.DirectionalLight(0xffffff, i);
  light.position.set(x, y, z);
  light.target = ahead;
  camera.add(light);
}
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.minDistance = 0.04;
controls.maxDistance = 1.0;

const draco = new DRACOLoader().setDecoderPath("./three/addons/libs/draco/gltf/");
const loader = new GLTFLoader().setDRACOLoader(draco);

let manifest;
const groups = {};          // name -> THREE.Group (moved by the slider)
const objects = {};         // file -> Promise of its THREE.Object3D (loaded on demand)
let variant = "plain";
let pending = 0;

function setStatus(text) {
  status.textContent = text;
}

function group(name) {
  if (!groups[name]) {
    const g = new THREE.Group();
    g.name = name;
    scene.add(g);
    groups[name] = g;
  }
  return groups[name];
}

async function load(file) {
  pending++;
  setStatus("Loading …");
  try {
    return (await loader.loadAsync(file)).scene;
  } finally {
    if (--pending === 0) setStatus("");
  }
}

function place() {
  const t = Number(slider.value);
  const [cx, , cz] = manifest.centre;
  for (const [name, g] of Object.entries(groups)) {
    const shift = (manifest.shift && manifest.shift[name]) || 0;
    g.position.set(-cx, shift + t * (manifest.explode[name] || 0), -cz);
  }
}

function object(name, file) {
  if (!objects[file]) {
    objects[file] = load(file).then((o) => {
      o.userData.file = file;
      // the light pipes are made of transparent resin
      if (name === "pipes") o.traverse((m) => { if (m.isMesh) Object.assign(m.material, { transparent: true, opacity: 0.6 }); });
      group(name).add(o);
      return o;
    });
  }
  return objects[file];
}

// Shows the parts of the chosen variant, each in its group; loads what is
// missing.
async function show() {
  for (const b of document.querySelectorAll("[data-variant]")) {
    b.setAttribute("aria-pressed", String(b.dataset.variant === variant));
  }
  const shown = variant, want = manifest.variants[variant];
  await Promise.all(Object.entries(want).map(([name, file]) => object(name, file)));
  if (shown !== variant) return;          // changed meanwhile
  for (const [name, g] of Object.entries(groups)) {
    for (const o of g.children) o.visible = o.userData.file === want[name];
  }
  place();
}

function resize() {
  const w = stage.clientWidth, h = stage.clientHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  // narrow screens: the same width of the scene as in a square view
  const half = Math.tan(THREE.MathUtils.degToRad(35 / 2));
  camera.fov = 2 * THREE.MathUtils.radToDeg(Math.atan(half / Math.min(1, camera.aspect)));
  camera.updateProjectionMatrix();
}

async function main() {
  manifest = await (await fetch("manifest.json")).json();
  // from the front left, above
  camera.position.set(-0.12, 0.115, 0.15);
  controls.target.set(0, 0.021, 0);
  controls.update();
  await show();
}

slider.addEventListener("input", place);
for (const b of document.querySelectorAll("[data-variant]")) {
  b.addEventListener("click", () => { variant = b.dataset.variant; show().catch(failed); });
}
for (const c of document.querySelectorAll("#parts input")) {
  c.addEventListener("change", () => { group(c.dataset.group).visible = c.checked; });
}
new ResizeObserver(resize).observe(stage);
resize();
renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });

function failed(e) {
  console.error(e);
  setStatus(`Could not load the model: ${e.message}`);
}

main().catch(failed);
