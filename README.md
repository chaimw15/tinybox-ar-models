# TinyBox AR models

Life-size 3D models of the TinyBox Dojo and Bunkie for the "See it in your yard" section on tinybox.ca landing pages.

- Built from the Dojo and Bunkie specs in the TinyBox AI OS (`assets/tinybox/models/`) with `build_model.py --foundation none` (footings sit below grade on real builds, so the building sits on the ground), then `ar_export.py` (metres, centred, AR-safe materials, overlapping surfaces removed so nothing flickers) and `gltf-transform optimize --compress draco`.
- One file per model and siding: `steel-wood`, `ee-dover-cliffs` (Engineered Earth), `engineered-wood`, `mirror`.
- Served to the page through jsDelivr from a fixed commit, e.g.
  `https://cdn.jsdelivr.net/gh/chaimw15/tinybox-ar-models@c77d9259b2dea6b8517221976f572de1d2f6096c/models/tinybox-dojo-steel-wood.glb`

The models are a close guide for visualising size and look, not construction drawings.

To update a model: rebuild and export it in AI OS, replace the file here, push, and point the page (`AR_MODELS` in `Landing/LandingProduct.tsx`) at the new commit. jsDelivr caches files at a fixed commit permanently, so an old link never changes.

`env/yard-sky.jpg` is the outdoor light map for the 3D preview on the page (pale sky, horizon, light ground), so the mirror siding reflects a horizon instead of reading as black. In the camera view, iPhone and Android light the model from the real yard.

`usdz/` holds the iPhone (AR Quick Look) versions, made with `tools/ar_export.py --usdz` and `tools/usdz_fix.py` (glass opacity, ARKit packaging). Their origin sits 1.2 m in front of the front wall, because Quick Look anchors a model by its origin at the spot the person aims at: this way the building appears beyond that spot with its doors facing them, instead of on top of them.
