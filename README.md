# Shoulder atlas

This is the code for [shoulder.railton.dev](https://shoulder.railton.dev/), a way of me exploring my shoulder injury and learning about the shoulder more generally. 

- Based off of the Open3DModel upper arm atlas (it was for the right side but I flipped it to left)
- Built with Three.js 
- Metal work and incision created by GPT Astra 6.2 using my X-rays, it turns out to be a [PHILOS plate](https://www.jnjmedtech.com/en-EMEA/product/philos-system) in there, pretty cool

## References

The 3D anatomical model:

- [Open3D project overview by Eungyeol Lee](https://www.eungyeol-lee.com/open3dman)
- [Ana3D atlas and credit](https://ana3d.app/en/atlas/o3d-upper-limb/)
- [Ana3D geometry manifest](https://cdn.ana3d.app/atlases/o3d-upper-limb/manifest.json)

The various anatomical descriptions

- [FIPAT Terminologia Anatomica, second edition](https://fipat.library.dal.ca/ta2/)
- [OpenStax Anatomy and Physiology 2e, upper-limb muscles](https://openstax.org/books/anatomy-and-physiology-2e/pages/11-5-muscles-of-the-pectoral-girdle-and-upper-limbs)

## Dev stuff

### Firebase deployment

The `shoulder-atlas-railton` project uses Firebase Hosting, Google sign-in and a Cloud Function in `europe-west1`. Its OpenRouter key is stored in Google Secret Manager.

```bash
npm ci
npm --prefix functions ci
npx firebase-tools functions:secrets:set OPENROUTER_API_KEY
npx firebase-tools deploy --only functions,hosting
```
