# Shoulder atlas

A local Three.js atlas of the left shoulder, chest and upper limb, mirrored from the right-side Open3DModel. Run `npm ci` and `npm run dev`, then open the local URL printed by Vite. `npm run build` creates a self-contained static site in `dist/`. Model files and notes are served locally.

Drag to orbit, right-drag to pan and scroll to zoom. On touchscreens use one finger to orbit and two to pan or zoom. Select a surface or search English and Latin names. Selection changes the structure’s colour. To uncover it, hide the overlying anatomy with the eye toggles in the left-hand list. Select **Hidden** to restore individual structures. **Frame** brings a selected part into close view. **Full limb** includes the hand skeleton.

## Geometry and learning content

The six adapted GLB scenes under `public/atlas/` are licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). “Open3DModel - Upper limb - English labels” by the Open3D project, Jan Kooloos, RadboudUMC, Eungyeol Lee, LUMC et al., based on BodyParts3D and Z-Anatomy. The 3D Anatomy project converted the geometry to compressed glTF without textures. This edition filters scene nodes, uses constituent meshes for compound structures and applies the source tissue palette. Geometry and source differ in the scope of the limb shown. The cuff ends are continuous with their respective muscle meshes.

- [Original AnatomyTOOL model](https://anatomytool.org/open3dmodel)
- [Ana3D atlas and credit](https://ana3d.app/en/atlas/o3d-upper-limb/)
- [Ana3D geometry manifest](https://cdn.ana3d.app/atlases/o3d-upper-limb/manifest.json)
- [FIPAT Terminologia Anatomica, second edition](https://fipat.library.dal.ca/ta2/)
- [OpenStax Anatomy and Physiology 2e, upper-limb muscles](https://openstax.org/books/anatomy-and-physiology-2e/pages/11-5-muscles-of-the-pectoral-girdle-and-upper-limbs)

To regenerate the atlas, download the source manifest above as `manifest.json` and the six GLBs it names for bones, cartilages, joints-ligaments, muscles, tendons-fascia and bursae into one directory. Run `python3 scripts/make_atlas.py /path/to/that/directory`. The script verifies source SHA-256 checksums before preparing the scenes.
