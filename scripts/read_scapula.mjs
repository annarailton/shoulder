// Decode the source mesh with the same glTF and meshopt loaders as the viewer.
import { readFileSync } from "node:fs";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { Vector3 } from "three";

const bytes = readFileSync(process.argv[2]);
const { scene } = await new GLTFLoader()
  .setMeshoptDecoder(MeshoptDecoder)
  .parseAsync(
    bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
    "",
  );
const mesh = scene.children.find((node) => node.userData.name === "Scapula.r.");
function vectors(attribute) {
  return Array.from({ length: attribute.count }, (_, i) =>
    new Vector3().fromBufferAttribute(attribute, i).toArray(),
  );
}
console.log(
  JSON.stringify({
    positions: vectors(mesh.geometry.attributes.position),
    normals: vectors(mesh.geometry.attributes.normal),
    indices: Array.from(mesh.geometry.index.array),
  }),
);
