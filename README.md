# Shoulder atlas

A Three.js atlas of the left shoulder, chest and upper limb, mirrored from the right-side Open3DModel. Run `npm ci` and `npm run dev`, then open the local URL printed by Vite. `npm run build` builds the Firebase Hosting frontend in `dist/`. The hosted frontend requires Firebase Google sign-in and an authenticated backend for atlas files and grading.

Drag to orbit, right-drag to pan and scroll to zoom. On touchscreens use one finger to orbit and two to pan or zoom. Select a surface or search English and Latin names. Selection changes the structure’s colour. To uncover it, hide the overlying anatomy with the eye toggles in the left-hand list. Select **Hidden** to restore individual structures. **Frame** brings a selected part into close view. **Full limb** includes the hand skeleton.

## Geometry and learning content

The **Metal work + incision** layer includes a separately selectable deltopectoral incision, fitted to the muscle surface from the reference photograph. The layer also models the 90 mm, three-shaft-hole [PHILOS plate](https://www.jnjmedtech.com/en-EMEA/product/philos-system). The outline and openings follow the manufacturer’s A–H diagram. The nine screws have recessed T15 StarDrive (Torx) heads. Six upper screws and three shaft screws approximate the supplied left-shoulder X-rays. Their paths are fitted to the atlas humerus. The mesh is stored in `public/atlas/metal-work.glb` and shares the bone’s left-side reflection.

The six adapted GLB scenes under `public/atlas/` are licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). “Open3DModel - Upper limb - English labels” by the Open3D project, Jan Kooloos, RadboudUMC, Eungyeol Lee, LUMC et al., based on BodyParts3D and Z-Anatomy. The 3D Anatomy project converted the geometry to compressed glTF without textures. This edition filters scene nodes, uses constituent meshes for compound structures and applies the source tissue palette. Geometry and source differ in the scope of the limb shown. The cuff ends are continuous with their respective muscle meshes.

- [Open3D project overview by Eungyeol Lee](https://www.eungyeol-lee.com/open3dman)
- [Ana3D atlas and credit](https://ana3d.app/en/atlas/o3d-upper-limb/)
- [Ana3D geometry manifest](https://cdn.ana3d.app/atlases/o3d-upper-limb/manifest.json)
- [FIPAT Terminologia Anatomica, second edition](https://fipat.library.dal.ca/ta2/)
- [OpenStax Anatomy and Physiology 2e, upper-limb muscles](https://openstax.org/books/anatomy-and-physiology-2e/pages/11-5-muscles-of-the-pectoral-girdle-and-upper-limbs)

To regenerate the atlas, download the source manifest above as `manifest.json` and the six GLBs it names for bones, cartilages, joints-ligaments, muscles, tendons-fascia and bursae into one directory. Run `python3 scripts/make_atlas.py /path/to/that/directory`. The script verifies source SHA-256 checksums before preparing the scenes.

## Firebase deployment

The `shoulder-atlas-railton` project uses Firebase Hosting, Google sign-in and a Cloud Function in `europe-west1`. The function verifies the Firebase ID token and only serves atlas files or grades recordings for `anna.railton@gmail.com` signed in with Google. Deploying the function requires the Blaze plan. Its OpenRouter key is stored in Google Secret Manager.

```bash
npm ci
npm --prefix functions ci
npx firebase-tools functions:secrets:set OPENROUTER_API_KEY
npx firebase-tools deploy --only functions,hosting
```

Set the secret when first deploying or rotating the key. The function deploy copies the current atlas into its private bundle. Firebase Hosting builds the public sign-in page and frontend. The `shoulder.railton.dev` custom domain needs a CNAME record pointing to `shoulder-atlas-railton.web.app`.

## Grade a spoken answer

Set `OPENROUTER_API_KEY` in the repository's `.env`, then run `npm run dev` and open its localhost URL. The local Vite server sends the recording to OpenRouter for transcription. Exact English and Latin matches are graded locally, and other answers go to Gemini 2.5 Flash-Lite through OpenRouter.

Choose **Quiz mode** and click a structure on the model. Hold **Space** to record and release to submit, or use **Record answer** and **Stop and submit**. Recordings stop and submit automatically after 10 seconds. A verdict reveals the structure card and shows the transcript under **You said**. Microphone and grading errors leave the answer hidden so you can retry.

### Standalone Python grader

The standalone Python script sends a recording to OpenAI for transcription, accepts an exact word match regardless of case or punctuation, and sends other nonempty answers to GPT-6 Luna through the Decisions API. On macOS, install `uv` with `brew install uv` if needed. `uv run` installs the dependencies declared in the script.

Set `OPENAI_API_KEY` in the `.env` file at the repository root. The script loads this file automatically and uses the exported environment variable if the file has no key.

```dotenv
OPENAI_API_KEY=your-api-key
```

In QuickTime Player, choose **File → New Audio Recording**, say “Teres minor”, and save the recording as `Recording.m4a` on your Desktop. From the repository root, run:

```zsh
uv run scripts/grade_spoken_answer.py \
  ~/Desktop/Recording.m4a "Teres minor" --show-transcript
```

Pass the recording path first and the expected anatomical name second. The script prints a JSON object with a boolean `matches`, the `transcript`, and API usage under `usage.transcription` and `usage.decisions`. Transcription usage can be reported in tokens or seconds. A usage entry is `null` when the API omits it or the call is skipped. The optional `--show-transcript` flag prints what it heard to stderr. API failures exit with a nonzero status.
