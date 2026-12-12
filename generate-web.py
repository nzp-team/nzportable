import hashlib
import json
import shutil
import tempfile
from pathlib import Path


def generate_manifest(content):
    files = []
    for path in sorted((content / "nzp").rglob("*")):
        if path.is_file():
            data = path.read_bytes()
            files.append({
                "path": path.relative_to(content).as_posix(),
                "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            })

    maps = sorted(path.stem for path in (content / "nzp/maps").glob("*.bsp"))
    if not maps:
        raise SystemExit("No maps found, is this a valid asset package? Bailing!")

    manifest = {
        "version": 1,
        "files": files,
        "maps": maps,
        "bytes": sum(entry["size"] for entry in files),
    }
    data = json.dumps(manifest, separators=(",", ":")).encode()
    (content / "manifest.json").write_bytes(data)
    return hashlib.sha256(data).hexdigest()[:16]


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    shutil.unpack_archive("web-nzp-sdl.zip", root)
    shutil.copytree("pc-assembly/assets/nzp", root / "content/nzp")

    for name in ("index.html", "engine.js", "engine.wasm", "launcher.js", "content.js",
                 "manifest.webmanifest", "vendor/js-sha256.min.js", "vendor/fflate.min.js",
                 "content/nzp/progs.dat", "content/nzp/version.txt"):
        if not (root / name).stat().st_size:
            raise SystemExit(f"Got a zero-size binary in web build: [{name}], bailing!")

    content_id = generate_manifest(root / "content")
    worker = root / "service-worker.js"
    script = worker.read_text()
    if "vril-shell-" not in script:
        raise SystemExit("Missing service worker cache name")
    worker.write_text(script.replace("vril-shell-", f"vril-shell-{content_id}-", 1))
    shutil.make_archive("out/nzportable-web", "zip", root)
