# Forma

A local anatomy viewer for interactive displays, PCs and tablets. The application opens in Single organ mode with HeartAtelier. No accounts, network asset requests or external services are required at runtime.

## Run

From D:\projects\Anatomy use Node 22.12+ or Node 24. Run npm ci if dependencies are missing, then npm run dev and open the local URL printed by Vite. Run npm run build for the deployable dist directory and npm run preview to check the production build. Serve dist over HTTP at the root of a site. The GLB files cannot be loaded by double-clicking index.html.

After building, run npm test with Chrome installed for a headless interaction check. The test uses a temporary Vite preview server and writes screenshots in tests. It covers loading, hotspots, aorta sections, isolation, zoom, rotate, search, locked items, unavailable full body, the opened heart and its valves, eye layers, bookmarks, narrow layouts, heartbeat, wireframe and blood flow.

## Assets and behavior

- public/models/heart.glb is the supplied HeartAtelier/Heart.glb. Its own Aorta and RightAtrium objects are selectable. Other cardiac highlights and aorta subdivisions are approximate surface selections calculated from triangle positions in src/scene.ts. They do not represent medically segmented structures or illustrated cut surfaces.
- public/models/eye.glb is EyeV2/Eye-High.glb. cover.glb comes from the removable section in EyeV2 via export_cover.py. Interior parts open the cutaway automatically.
- public/organs.png is a newly illustrated 4 by 2 sprite sheet. Its order matches the list in src/data.ts. The remaining six organs are locked. Both full body actions display an availability message.
- Heart Cross-section shows public/models/heart-cut.glb, the same heart with its front removed. It loads only when first opened. Parts and text are in heartCut, src/data.ts; mesh names are the CUT_ material names. To rebuild it, run cut_dump.py, cut.py, cut_valves.py and cut_export.py in D:/BlenderModels/anatomy_assets/HeartAtelier.
- Heart views: Exterior, Cross-section, Wireframe and Blood flow. Wireframe draws public/models/heart-wire.glb, a quad mesh of the same heart. Blood flow (src/flow.ts) shows public/models/heart-blood.glb inside it with moving cells, four opening valves, a heart-rate slider, an oxygen filter and an eight-step guided path (text in flowSteps, src/data.ts). Beat animates the heart in the other views. The chambers in Blood flow are simpler shapes than the ones in Cross-section.
- The chambers, valves, blood paths and timing are simplified teaching shapes, not patient or simulation data. The inferior vena cava is not modelled. Blue for oxygen-poor blood is a convention.
- To regenerate both files, use inside.py and export_inside.py in D:/BlenderModels/anatomy_assets/HeartAtelier.
- Drag or touch to orbit, right-drag or use two fingers to pan, scroll or pinch to zoom. Select a circle or use the right panel. Reset returns to the organ overview. The bookmark stores the current organ or detail path locally on this device.
- The educational text and mesh selections require subject-matter review before classroom publication. Do not infer physical device performance from desktop browser tests. No public deployment was performed.

Future work includes medically segmented heart sections, a complete body model, teacher annotations, guided lessons, quizzes and testing on actual classroom hardware.

