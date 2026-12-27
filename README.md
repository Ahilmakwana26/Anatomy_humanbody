# Forma

A local anatomy viewer for interactive displays, PCs and tablets. The application opens in Single organ mode with HeartAtelier. No accounts, network asset requests or external services are required at runtime.

## Run

From D:\projects\Anatomy use Node 22.12+ or Node 24. Run npm ci if dependencies are missing, then npm run dev and open the local URL printed by Vite. Run npm run build for the deployable dist directory and npm run preview to check the production build. Serve dist over HTTP at the root of a site. The GLB files cannot be loaded by double-clicking index.html.

After building, run npm test with Chrome installed for a headless interaction check. The test uses a temporary Vite preview server and writes screenshots in tests. It covers loading, hotspots, aorta sections, isolation, zoom, rotate, search, locked items, unavailable full body and cross-section, eye layers, bookmarks and narrow layouts.

## Assets and behavior

- public/models/heart.glb is the supplied HeartAtelier/Heart.glb. Its own Aorta and RightAtrium objects are selectable. Other cardiac highlights and aorta subdivisions are approximate surface selections calculated from triangle positions in src/scene.ts. They do not represent medically segmented structures or illustrated cut surfaces.
- public/models/eye.glb is EyeV2/Eye-High.glb. cover.glb comes from the removable section in EyeV2 via export_cover.py. Interior parts open the cutaway automatically.
- public/organs.png is a newly illustrated 4 by 2 sprite sheet. Its order matches the list in src/data.ts. The remaining six organs are locked. Both full body actions display an availability message. The heart is exterior only.
- Drag or touch to orbit, scroll or pinch to zoom. Select a circle or use the right panel. Reset returns to the organ overview. The bookmark stores the current organ or detail path locally on this device.
- The educational text and mesh selections require subject-matter review before classroom publication. Do not infer physical device performance from desktop browser tests. No public deployment was performed.

Future work includes medically segmented heart sections, a complete body model, teacher annotations, guided lessons, quizzes and testing on actual classroom hardware.

