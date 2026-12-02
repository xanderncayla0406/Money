"""Fill the business-site templates with config.json values and write them to out/.

Usage: python3 business-site/build.py [config.json]
"""
import json
import pathlib
import shutil
import sys

here = pathlib.Path(__file__).parent
cfg_path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else here / "config.json"
cfg = json.loads(cfg_path.read_text())
src, out = here / "src", here / "out"
if out.exists():
    shutil.rmtree(out)
out.mkdir()
for f in src.iterdir():
    if f.is_dir():
        shutil.copytree(f, out / f.name)
        continue
    text = f.read_text()
    for key, val in cfg.items():
        text = text.replace("{{" + key + "}}", val)
    left = [t for t in ("{{BUSINESS}}", "{{OWNER}}", "{{EMAIL}}", "{{LOCATION}}", "{{YEAR}}", "{{DATE}}") if t in text]
    if left:
        sys.exit(f"{f.name}: unfilled {left}")
    (out / f.name).write_text(text)
print(f"built {len(list(out.iterdir()))} files in {out}")
