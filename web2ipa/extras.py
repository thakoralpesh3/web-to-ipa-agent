"""Web2IPA enhancements: OTA manifest.plist, AltStore apps.json, macOS cloud build, and APK handoff."""

import json
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, Any, Optional


def generate_ota_manifest_plist(
    ipa_https_url: str,
    bundle_id: str,
    version: str,
    title: str,
    output_dir: Path,
) -> Path:
    """Generates an iOS itms-services:// OTA manifest.plist."""
    output_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "items": [
            {
                "assets": [{"kind": "software-package", "url": ipa_https_url}],
                "metadata": {
                    "bundle-identifier": bundle_id,
                    "bundle-version": version,
                    "kind": "software",
                    "title": title,
                },
            }
        ]
    }
    out_file = output_dir / "manifest.plist"
    with open(out_file, "wb") as f:
        plistlib.dump(payload, f)
    return out_file


def generate_altstore_source(
    source_name: str,
    app_name: str,
    bundle_id: str,
    version: str,
    ipa_url: str,
    output_dir: Path,
) -> Path:
    """Generates an AltStore / SideStore compatible apps.json source feed."""
    output_dir.mkdir(parents=True, exist_ok=True)
    source = {
        "name": source_name,
        "identifier": f"{bundle_id}.source",
        "apps": [
            {
                "name": app_name,
                "bundleIdentifier": bundle_id,
                "versions": [{"version": version, "downloadURL": ipa_url}],
            }
        ],
    }
    out_file = output_dir / "apps.json"
    out_file.write_text(json.dumps(source, indent=2), encoding="utf-8")
    return out_file


def dispatch_macos_cloud_build(
    repo: str,
    workflow: str = "build_ipa.yml",
    ref: str = "main",
) -> Dict[str, Any]:
    """Dispatches a GitHub Actions macos-latest workflow to compile & sign Xcode project."""
    gh = shutil.which("gh")
    if not gh:
        return {"status": "skipped", "reason": "gh CLI not found in PATH"}
    res = subprocess.run(
        [gh, "workflow", "run", workflow, "--repo", repo, "--ref", ref],
        capture_output=True,
        text=True,
        timeout=30,
    )
    return {"status": "success" if res.returncode == 0 else "failed", "returncode": res.returncode}


def handoff_to_apk_agent(
    url_or_dir: str,
    is_url: bool = True,
    apk_agent_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Invokes web-to-apk-agent for unified iOS + Android mobile builds."""
    apk_dir = apk_agent_dir or (Path.home() / "web-to-apk-agent")
    entry = apk_dir / "agent.py"
    if not entry.exists():
        return {"status": "skipped", "reason": f"web-to-apk-agent not found at {entry}"}
    venv_py = apk_dir / ".venv" / "bin" / "python"
    py_bin = str(venv_py) if venv_py.exists() else sys.executable
    flag = "--url" if is_url else "--dir"
    res = subprocess.run(
        [py_bin, str(entry), flag, url_or_dir, "--no-serve"],
        cwd=str(apk_dir),
        capture_output=True,
        text=True,
        timeout=120,
    )
    return {"status": "success" if res.returncode == 0 else "failed", "returncode": res.returncode}
