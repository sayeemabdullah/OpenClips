# PyInstaller recipe: the engine as one executable (the Mac app's sidecar).
# Build with scripts/build-engine.sh.
from PyInstaller.utils.hooks import collect_all

datas, binaries, hidden = [], [], []
for pkg in ("rapidocr_onnxruntime", "onnxruntime", "imageio_ffmpeg", "openclips"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hidden += h

a = Analysis(
    ["entry.py"],
    datas=datas,
    binaries=binaries,
    hiddenimports=hidden,
    excludes=["tkinter", "matplotlib", "pytest", "IPython"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas,
    name="openclips",
    console=True,
    target_arch="arm64",
    upx=False,
)
