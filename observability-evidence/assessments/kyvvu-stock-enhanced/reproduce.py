"""Fetch pinned source bytes into a temporary directory, then reproduce the assessment."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parent
read = lambda path: json.loads(path.read_text())

def sha(data):
    return hashlib.sha256(data).hexdigest()

with tempfile.TemporaryDirectory(prefix="aaif82-public-reproduction-") as temporary:
    stage = Path(temporary)
    for name in ("reader.py", "compare.py", "compatibility-check.py", "facilitator-map.json", "blind-results-freeze.json", "pinned-file-receipts.json", "results-digests.json"):
        shutil.copy2(ROOT / name, stage / name)
    for receipt in read(ROOT / "pinned-file-receipts.json"):
        destination = stage / receipt["file"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        if len(sys.argv) == 2:
            data = (Path(sys.argv[1]) / receipt["file"]).read_bytes()
        else:
            assert receipt["url"].startswith("https://raw.githubusercontent.com/")
            with urllib.request.urlopen(receipt["url"], timeout=30) as response:
                data = response.read(10_000_001)
            assert len(data) <= 10_000_000
        assert sha(data) == receipt["sha256"], receipt["file"]
        assert hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == receipt["git_blob"]
        destination.write_bytes(data)
    (stage / "blind-inputs").mkdir()
    (stage / "blind-results").mkdir()
    for row in read(stage / "facilitator-map.json"):
        item = stage / row["source"]
        destination = stage / "blind-inputs" / (row["id"] + ".json")
        shutil.copyfile(item, destination)
        context = {"evaluation_context": {"action": "P4"}}
        if row["family"] == "kyvvu":
            context = {"evaluation_context": read(item.parent / "basis.json")["evaluation_context"]}
        destination.with_name(row["id"] + ".context.json").write_text(json.dumps(context))
    subprocess.run([sys.executable, "-I", "-S", "-B", str(ROOT / "verify.py"), str(stage)], check=True)
