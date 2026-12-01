"""Build and smoke-test a desktop bundle for the current OS and architecture."""
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
DIST = REPO / "dist"
NAME = "OMARG Studio"
system = platform.system()
subprocess.run([
    sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed",
    "--name", NAME, "--distpath", str(DIST), "--add-data", str(HERE / "forest.omarg.json") + ":.",
    "--add-data", str(REPO / "LICENSE") + ":.", str(HERE / "studio.py")
], cwd=REPO, check=True)

bundle = DIST / (NAME + ".app" if system == "Darwin" else NAME)
exe = bundle / ("Contents/MacOS/" + NAME if system == "Darwin" else NAME + (".exe" if system == "Windows" else ""))
with tempfile.TemporaryDirectory() as temp:
    marker = Path(temp) / "ready"
    subprocess.run([str(exe), "--smoke-test", str(marker)], check=True, timeout=90)
    if marker.read_text() != "ready":
        raise RuntimeError("Packaged smoke test did not finish")
out = REPO / "packages"
out.mkdir(exist_ok=True)
archive = out / ("OMARG-Studio-" + system + "-" + platform.machine())
if system == "Windows":
    with zipfile.ZipFile(str(archive) + ".zip", "w", zipfile.ZIP_DEFLATED) as z:
        for item in bundle.rglob("*"):
            if item.is_file():
                z.write(item, item.relative_to(DIST))
        z.write(REPO / "LICENSE", "LICENSE")
elif system == "Darwin":
    subprocess.run(["ditto","-c","-k","--sequesterRsrc","--keepParent",str(bundle),str(archive)+".zip"], check=True)
else:
    with tarfile.open(str(archive) + ".tar.gz", "w:gz") as t:
        t.add(bundle, arcname=bundle.name)
        t.add(REPO / "LICENSE", arcname="LICENSE")
