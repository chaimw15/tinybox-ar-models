"""Post-process a Blender USDZ for AR Quick Look: glass opacity (Blender exports 1.0) and an ARKit-packaged usdz.
Usage: python3 usdz_fix.py in.usdz out.usdz"""
import sys, os, tempfile, zipfile, shutil
from pxr import Usd, UsdShade, UsdUtils, Sdf
src, out = sys.argv[1], sys.argv[2]
tmp = tempfile.mkdtemp()
z = zipfile.ZipFile(src); z.extractall(tmp)
layer = [f for f in z.namelist() if f.endswith((".usdc", ".usda"))][0]
st = Usd.Stage.Open(os.path.join(tmp, layer))
n = 0
for prim in st.Traverse():
    if prim.IsA(UsdShade.Shader) and "Glass" in str(prim.GetPath()):
        sh = UsdShade.Shader(prim)
        if sh.GetIdAttr().Get() == "UsdPreviewSurface":
            sh.CreateInput("opacity", Sdf.ValueTypeNames.Float).Set(0.32)
            sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.05)
            sh.CreateInput("opacityThreshold", Sdf.ValueTypeNames.Float).Set(0.0)
            n += 1
st.GetRootLayer().Save()
if os.path.exists(out): os.remove(out)
ok = UsdUtils.CreateNewARKitUsdzPackage(Sdf.AssetPath(os.path.join(tmp, layer)), out)
shutil.rmtree(tmp)
print("USDZ_FIXED", out, "glass shaders", n, "ok", ok, os.path.getsize(out))
