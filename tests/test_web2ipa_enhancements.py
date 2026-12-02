import json
import plistlib
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from web2ipa.extras import (
    generate_ota_manifest_plist,
    generate_altstore_source,
    dispatch_macos_cloud_build,
    handoff_to_apk_agent,
)


def test_generate_ota_manifest_plist(tmp_path):
    p = generate_ota_manifest_plist("https://example.com/app.ipa", "com.example.ios", "1.0", "MyApp", tmp_path)
    assert p.exists()
    data = plistlib.loads(p.read_bytes())
    assert data["items"][0]["metadata"]["bundle-identifier"] == "com.example.ios"


def test_generate_altstore_source(tmp_path):
    s = generate_altstore_source("MyRepo", "MyApp", "com.example.ios", "1.0", "https://example.com/app.ipa", tmp_path)
    assert s.exists()
    data = json.loads(s.read_text())
    assert data["apps"][0]["bundleIdentifier"] == "com.example.ios"


def test_dispatch_macos_cloud_build_mock():
    with patch("web2ipa.extras.shutil.which", return_value="/usr/bin/gh"), \
         patch("web2ipa.extras.subprocess.run", return_value=MagicMock(returncode=0)):
        res = dispatch_macos_cloud_build("thakoralpesh3/web-to-ipa-agent")
    assert res["status"] == "success"


def test_handoff_to_apk_agent(tmp_path):
    apk_dir = tmp_path / "web-to-apk-agent"
    apk_dir.mkdir()
    (apk_dir / "agent.py").write_text("print('ok')")
    with patch("web2ipa.extras.subprocess.run", return_value=MagicMock(returncode=0)) as m:
        res = handoff_to_apk_agent("https://example.com", is_url=True, apk_agent_dir=apk_dir)
    assert res["status"] == "success"
    assert "--url" in m.call_args.args[0]
