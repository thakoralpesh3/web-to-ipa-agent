import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from web2ipa.capacitor_bridge import scaffold_capacitor_ios


def test_scaffold_capacitor_ios(tmp_path):
    src = tmp_path / "site"
    src.mkdir()
    (src / "index.html").write_text("<h1>Hello iOS</h1>")
    out = tmp_path / "cap_ios"
    res = scaffold_capacitor_ios(src, "MyiOSApp", "com.example.ios", out)
    assert res["status"] == "success"
    cfg = json.loads((out / "capacitor.config.json").read_text())
    assert cfg["appId"] == "com.example.ios"
    assert (out / "ios" / "App" / "App" / "public" / "index.html").exists()
