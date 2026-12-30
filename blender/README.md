# Blender sources

Everything used to make the models lives here. The website never loads this folder: it only loads the finished files in `public/models`.

| Folder | Contents |
|---|---|
| `heart/` | `Heart.blend` master, sculpting, cutaway, blood and wireframe scripts, preview renders |
| `eye/` | `Eye.blend` master, build scripts, preview renders |
| `lungs/` | `Lungs.blend` master, lobe, airway-tree and export scripts |
| `reference/` | `anatomyatelier.org-three-scene-0.glb`, for private comparison only. Redistribution rights are unconfirmed. Never publish it or copy it to `public` |
| `.libs/` | Python packages (numpy, scipy, scikit-image, Pillow for Python 3.13) shared by the sculpting scripts |

`*.blend`, `.libs`, `reference` and generated work files are ignored by git because of their size or rights. Back up this folder separately.

## Rebuild

Blender 4.5 runs in the background: `blender -b -P script.py -- arguments`. Each script states its arguments in its first lines.

- Heart: `bash make.sh 0.019 final`, then `export_glb.py` with 1, 2 and join. Copy `Heart.glb` to `heart/export/heart.glb`.
- Opened heart: `cut_dump.py`, `cut.py`, `cut_valves.py`, `cut_export.py`. Write it to `heart/export/heart-cut.glb`.
- Blood and wireframe: `inside.py`, `export_inside.py`. Write `heart-blood.glb` and `heart-wire.glb` to `heart/export`.
- Eye: `build.py -- web` writes `Eye-High.glb`, copied to `eye/export/eye.glb`. `export_cover.py -- web` writes `cover.glb`, also for `eye/export`. Use `mobile` for a lighter version or `ultra` for a heavier one.

- Lungs: `bash draft.sh .013 <picture folder>` sculpts everything and renders check pictures. Then `export.py` with outside, cut and tree.
- Always finish with `npm run pack -- <organ>` in the project folder. It shrinks `export/*.glb` into `public/models`.

## New models

Give each organ its own folder here, with its master and scripts. Export to its `export` folder, pack it, then register it in `src/data.ts` and `src/scene.ts`.

## Accuracy and review

The eye is a procedural teaching illustration pending ophthalmology review. It uses a nominal 12 mm globe radius. The high GLB lens is about 9.28 mm across and 4.46 mm thick. The retinal surface ends behind the ciliary region. The optic disc and fovea are approximately 4.6 mm apart along the retinal surface. Macular shading is part of the retina. The fovea has its own mesh.

The vessels are illustrative. Review their trajectories, orientation and branching, tissue boundaries, layer thickness, lens suspension and optic nerve attachment before teaching. The pupil shadow is a removable display aid. The fovea is indicated by a colored patch. Clear media and refraction are simplified, the lens is tinted and the vitreous is omitted. The web materials simplify the Blender shaders. Obtain expert sign-off before presenting this as medically validated.

References used for proportions and landmarks include [Webvision retinal anatomy](https://www.ncbi.nlm.nih.gov/books/NBK11533/), [Khng and Osher on lens and corneal dimensions](https://pubmed.ncbi.nlm.nih.gov/18299075/), [Assia and Apple on lens shape](https://pubmed.ncbi.nlm.nih.gov/1731729/) and [NEI anatomy overview](https://www.nei.nih.gov/eye-health-information/healthy-vision/nei-for-kids/about-eye).
