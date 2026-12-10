# TinyBox AR models

Life-size 3D models of the TinyBox Dojo and Bunkie for the "See it in your yard" section on tinybox.ca landing pages.

- Built from the Dojo and Bunkie specs in the TinyBox AI OS (`assets/tinybox/models/`) with `build_model.py` (adjustable footings), then `ar_export.py` (metres, centred, AR-safe materials) and `gltf-transform optimize --compress draco`.
- One file per model and siding: `steel-wood`, `ee-dover-cliffs` (Engineered Earth), `engineered-wood`, `mirror`.
- Served to the page through jsDelivr from a version tag, e.g.
  `https://cdn.jsdelivr.net/gh/chaimw15/tinybox-ar-models@v1/models/tinybox-dojo-steel-wood.glb`

The models are a close guide for visualising size and look, not construction drawings.

To update a model: rebuild and export it in AI OS, replace the file here, push, and create a new tag (v2, v3, ...). Then point the page at the new tag. jsDelivr caches tagged files permanently, so an old tag never changes.
