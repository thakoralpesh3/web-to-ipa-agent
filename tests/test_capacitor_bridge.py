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


def test_scaffold_capacitor_android_and_ree(tmp_path):
    from web2ipa.capacitor_bridge import scaffold_capacitor_android
    from web2ipa.reverse_engineer_everything_bridge import analyze_artifact

    src = tmp_path / "site"
    src.mkdir()
    (src / "index.html").write_text("<script>function runApp(){}</script>")
    out = tmp_path / "cap_android"
    res = scaffold_capacitor_android(src, "MyApp", "com.example.android", out)
    assert res["status"] == "success"
    assert (out / "android" / "app" / "src" / "main" / "assets" / "public" / "index.html").exists()
    ree = analyze_artifact(target_path=src, web_url="https://example.com")
    assert ree["status"] == "success"
    assert "runApp" in ree["discovered_functions"]


def test_fullscreen_main_activity_and_tv_bridge(tmp_path):
    from web2ipa.capacitor_bridge import _inject_tv_bridge, _write_fullscreen_main_activity

    www = tmp_path / "www"
    www.mkdir()
    (www / "index.html").write_text("<html><body></body></html>")
    _inject_tv_bridge(www)
    assert "capacitor-tv-bridge.js" in (www / "index.html").read_text()

    android = tmp_path / "android"
    _write_fullscreen_main_activity(android, "com.test.ipa", False)
    java = (android / "app/src/main/java/com/test/ipa/MainActivity.java").read_text()
    assert "onShowCustomView" in java and "dispatchKeyEvent" in java
