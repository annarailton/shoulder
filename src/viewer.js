import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

const directions = {
  home: [-0.5, 0.09, 1],
  front: [0, 0, 1],
  back: [0, 0, -1],
  side: [-1, 0, 0],
  full: [-0.25, 0.04, 1],
};

export async function makeViewer(container, catalog, events) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setClearColor(0, 0);
  container.append(renderer.domElement);
  const canvas = renderer.domElement;
  canvas.setAttribute(
    "aria-label",
    "Right upper limb model. Select a structure here or in the structure list.",
  );
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(32, 1, 0.003, 10);
  const controls = new OrbitControls(camera, canvas);
  controls.minDistance = 0.025;
  controls.maxDistance = 2.8;
  controls.rotateSpeed = 0.75;
  controls.zoomSpeed = 0.85;
  const sky = new THREE.HemisphereLight(0xfffcf0, 0xb2aa96, 1.45);
  const key = new THREE.DirectionalLight(0xfff4e8, 1.65);
  key.position.set(-1, 1.6, 2);
  const rim = new THREE.DirectionalLight(0xf1f7ff, 0.95);
  rim.position.set(1, 1, -2);
  scene.add(sky, key, rim);
  const meshes = new Map();
  const entries = new Map(catalog.entries.map((e) => [e.id, e]));
  const layers = new Map(catalog.layers.map((l) => [l.id, l]));
  const bounds = new Map();
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  await Promise.all(
    catalog.layers.map(async (layer) => {
      const gltf = await loader.loadAsync("/atlas/" + layer.file);
      gltf.scene.traverse((object) => {
        if (!object.isMesh) return;
        const id = object.userData.name || object.name;
        const entry = entries.get(id);
        if (!entry) throw new Error("Unrecognised atlas mesh: " + id);
        object.userData.structure = id;
        object.material = new THREE.MeshStandardMaterial({
          color: layers.get(entry.layer).color,
          roughness: 0.76,
          metalness: 0,
          side: THREE.DoubleSide,
        });
        meshes.set(id, object);
      });
      scene.add(gltf.scene);
    }),
  );
  if (meshes.size !== entries.size) throw new Error("Incomplete geometry.");
  scene.updateMatrixWorld(true);
  for (const [id, mesh] of meshes)
    bounds.set(id, new THREE.Box3().setFromObject(mesh));

  const hidden = new Set();
  let selected = new Set();
  let faded = new Set();
  let occlusionTimer;
  let presetChange = false;
  const draw = () => renderer.render(scene, camera);
  function appearance() {
    for (const [id, mesh] of meshes) {
      mesh.visible = !hidden.has(id);
      const mat = mesh.material;
      const dim = faded.has(id);
      if (mat.transparent !== dim) {
        mat.transparent = dim;
        mat.depthWrite = !dim;
        mat.needsUpdate = true;
      }
      mat.opacity = dim ? 0.115 : 1;
      const entry = entries.get(id);
      const isSelected = selected.has(id);
      mat.color.set(isSelected ? "#31a993" : layers.get(entry.layer).color);
      mat.emissive.set(isSelected ? 0x124c40 : 0);
      mat.emissiveIntensity = 0.35;
    }
    draw();
  }
  // Probe the silhouette from the current camera. A surface only fades if a ray
  // hits its triangles between the camera and a point on the selected anatomy.
  const probe = new THREE.Raycaster();
  function reveal() {
    faded = new Set();
    const targets = [...selected].filter((id) => !hidden.has(id));
    if (targets.length) {
      const point = new THREE.Vector3();
      const direction = new THREE.Vector3();
      const hits = [];
      const candidates = [...meshes].filter(
        ([id]) => !hidden.has(id) && !selected.has(id),
      );
      for (const target of targets) {
        const mesh = meshes.get(target);
        const vertices = mesh.geometry.getAttribute("position");
        const step = Math.max(1, Math.floor(vertices.count / 90));
        for (let i = 0; i < vertices.count; i += step) {
          point.fromBufferAttribute(vertices, i).applyMatrix4(mesh.matrixWorld);
          direction.subVectors(point, camera.position);
          probe.far = direction.length() - 0.0001;
          probe.set(camera.position, direction.normalize());
          for (const [id, other] of candidates) {
            if (faded.has(id) || !probe.ray.intersectsBox(bounds.get(id)))
              continue;
            hits.length = 0;
            other.raycast(probe, hits);
            if (hits.length) faded.add(id);
          }
        }
      }
    }
    appearance();
  }
  function select(ids, follow = true) {
    selected = new Set(ids);
    const visible = ids.filter((id) => !hidden.has(id));
    if (follow && visible.length) {
      const centre = boxFor(visible)
        .getCenter(new THREE.Vector3())
        .project(camera);
      if (
        Math.abs(centre.x) > 0.75 ||
        Math.abs(centre.y) > 0.76 ||
        centre.z > 1
      )
        frame(visible);
    }
    clearTimeout(occlusionTimer);
    reveal();
  }
  function visibility(ids, on) {
    for (const id of ids) on ? hidden.delete(id) : hidden.add(id);
    reveal();
  }
  function boxFor(ids) {
    const box = new THREE.Box3();
    for (const id of ids) box.union(bounds.get(id));
    return box;
  }
  function place(target, direction, height) {
    const distance =
      height / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)));
    controls.target.copy(target);
    camera.position
      .copy(target)
      .addScaledVector(direction.normalize(), distance);
    camera.updateProjectionMatrix();
    controls.update();
    draw();
  }
  function preset(name) {
    presetChange = true;
    const full = name === "full";
    const target = full
      ? new THREE.Vector3(0, 0.44, 0)
      : new THREE.Vector3(0.025, 0.59, -0.005);
    const height = Math.max(full ? 1.02 : 0.6, 0.47 / camera.aspect);
    place(target, new THREE.Vector3(...directions[name]), height);
    presetChange = false;
    events.view(name);
  }
  function frame(ids) {
    const box = boxFor(ids);
    const size = box.getSize(new THREE.Vector3());
    const height =
      Math.max(size.length() * 1.4, 0.075) / Math.min(camera.aspect, 1);
    place(
      box.getCenter(new THREE.Vector3()),
      camera.position.clone().sub(controls.target),
      height,
    );
  }
  function zoom(factor) {
    const delta = camera.position.clone().sub(controls.target);
    delta.setLength(
      THREE.MathUtils.clamp(
        delta.length() * factor,
        controls.minDistance,
        controls.maxDistance,
      ),
    );
    camera.position.copy(controls.target).add(delta);
    controls.update();
  }
  controls.addEventListener("change", () => {
    draw();
    if (!presetChange) events.view("custom");
    if (selected.size) {
      clearTimeout(occlusionTimer);
      occlusionTimer = setTimeout(reveal, 100);
    }
  });
  function resize() {
    const { width, height } = container.getBoundingClientRect();
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    draw();
    if (selected.size) reveal();
  }
  resize();
  new ResizeObserver(resize).observe(container);
  preset("home");

  const pick = new THREE.Raycaster();
  const start = new THREE.Vector2();
  let dragged = false;
  canvas.addEventListener("pointerdown", (event) => {
    if (event.isPrimary) {
      start.set(event.clientX, event.clientY);
      dragged = false;
    } else dragged = true;
  });
  canvas.addEventListener("pointermove", (event) => {
    if (
      event.buttons &&
      Math.hypot(event.clientX - start.x, event.clientY - start.y) > 5
    )
      dragged = true;
  });
  canvas.addEventListener("pointerup", (event) => {
    if (dragged || event.button !== 0 || !event.isPrimary) return;
    const r = canvas.getBoundingClientRect();
    pick.setFromCamera(
      new THREE.Vector2(
        (2 * (event.clientX - r.left)) / r.width - 1,
        1 - (2 * (event.clientY - r.top)) / r.height,
      ),
      camera,
    );
    const hit = pick.intersectObjects(
      [...meshes.values()].filter(
        (m) => m.visible && !faded.has(m.userData.structure),
      ),
      false,
    )[0];
    events.pick(hit?.object.userData.structure ?? null);
  });
  return { select, visibility, preset, zoom, frame, hidden };
}
