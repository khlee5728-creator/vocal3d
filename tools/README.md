# Tools

Scripts for rebuilding the character model and for checking the page. The page itself is the single file `index.html`; nothing here is needed to use it.
Comments inside the scripts are in Korean.

## Requirements

- Python 3 with `websockets` (`pip install websockets`) and Google Chrome: the checking tools drive a headless Chrome.
  A served page is read without the browser cache, so an edit shows on the next run.
- [Blender](https://www.blender.org/) 5.x, only for rebuilding the model.
- A local server for the repository folder while a tool runs:

  ```
  python -m http.server 8131
  ```

  Another address can be given with the `V3D_URL` environment variable, and Chrome's location with `CHROME` (see `_common.py`).

## Rebuilding the model

The hair, clothes, ears and accessories are drawn by a Blender script on top of the head that the page draws in code.

1. Build (writes a Draco-compressed file; `NN` is the next number):

   ```
   DRACO=14,10,10 blender --background --factory-startup --python tools/blender_host_look.py -- tools/src/head_base6.glb assets/v3d-blender/host_lookNN_draco.glb
   ```

   In PowerShell set the variable first: `$env:DRACO = '14,10,10'`. Shape options are environment variables read in the script (`WR_*` wreath, `GL_*` glasses, `CAP_*` cap, `HP_*` headphones, `EAR_*` ears).
2. Bake the contact shade into the file (the page computes it once, the tool stores it):

   ```
   python tools/bake_ao.py host_lookNN_draco.glb host_lookNN.glb
   ```

3. Write the copy used when `index.html` is opened by double-click:

   ```
   python tools/glb_to_js.py assets/v3d-blender/host_lookNN.glb
   ```

4. Try it without changing the page: `http://localhost:8131/?shell=assets/v3d-blender/host_lookNN.glb`.
   To make it the default, change the file name in the small script at the top of `index.html` (`sp || 'assets/v3d-blender/…glb'`).

`tools/src/head_base6.glb` is the code-drawn head exported from the page (`export_v3d_glb.py`); the Blender script fits everything to it.
With the files in this repository, steps 1 to 3 reproduce `host_look26.glb` byte for byte.

## Checking tools

| Script | What it does |
|---|---|
| `cap_acc.py <prefix> <query> [views]` | Screenshots of looks and accessories from set angles, whole or cut (`front`, `q`, `side`, `back`, `xq`, `cutq`, …) |
| `cap_shell.py <file.glb> <prefix>` | Screenshots of one model file from nine angles |
| `capture_vocal3d.py NAME W H DPR "QUERY"` | One screenshot at a given size (the share preview image `assets/og.jpg` was made this way) |
| `qa_sweep.py [viewports] [query]` | Walks through the page at seven window sizes (desktop, laptop, slide embed, tablet, phone upright and sideways, small phone): every sound, the views, Practice from lobby to result. Reports script errors, page overflow, controls off screen, cut-off text, small touch targets and overlapping boxes; exit code 1 if anything is found |
| `cap_sounds.py [side\|q\|front\|xq] [query]` | One picture per sound, gathered into contact sheets, for checking every articulation by eye (needs Pillow) |
| `file_open_test.py <out.png>` | Opens `index.html` as a local file, as a double-click does |
| `perf_test.py [gpu\|soft] [query]` | Download size, time to first picture on throttled connections, cost of one frame |
| `cold_profile.py [query]` | First visit with an empty cache: long tasks on the main thread, shader programs prepared |
| `export_v3d_glb.py [out.glb]` | Exports the code-drawn head as the input for Blender |

Output goes to `tools/out/`; the tools' own Chrome profiles are in `tools/.cache/`. Neither is committed.

## Page switches for testing

| Address option | Effect |
|---|---|
| `?shell=none` | Code-drawn look only, no model file |
| `?shell=assets/v3d-blender/file.glb` | Load another model file |
| `?look=a,b,c` | Preview hair colour, jacket colour and accessory without touching saved progress |
| `?sdelay=3000` | Pretend the model file arrives late (milliseconds) |
| `?warm=0` · `?par=0` | Prepare shaders the old way, on the first picture (for comparison) |
| `?spull=0` | Turn off the depth pull on the inside of the scalp (default 10); shows the hair marks it hides in the cut view |
