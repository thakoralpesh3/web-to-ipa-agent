"""Capacitor iOS integration for Web2IPA using local /home/alpesh/capacitor templates."""

import json
import shutil
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional


DEFAULT_CAPACITOR_REPO = Path.home() / "capacitor"


def scaffold_capacitor_ios(
    source_dir: Optional[Path],
    app_name: str,
    bundle_id: str,
    output_dir: Path,
    web_url: Optional[str] = None,
    capacitor_repo: Optional[Path] = None,
) -> Dict[str, Any]:
    """Scaffolds a Capacitor iOS (SPM) project from capacitor/ios-spm-template."""
    cap_repo = capacitor_repo or DEFAULT_CAPACITOR_REPO
    template_dir = cap_repo / "ios-spm-template"
    if not template_dir.exists():
        return {"status": "error", "error": f"Capacitor ios-spm-template not found at {template_dir}"}

    output_dir.mkdir(parents=True, exist_ok=True)
    config: Dict[str, Any] = {
        "appId": bundle_id,
        "appName": app_name,
        "webDir": "www",
    }
    if web_url:
        config["server"] = {"url": web_url}
    (output_dir / "capacitor.config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")

    pkg_json = {
        "name": bundle_id.replace(".", "-").lower(),
        "version": "1.0.0",
        "private": True,
        "dependencies": {"@capacitor/core": "^7.0.0", "@capacitor/ios": "^7.0.0"},
    }
    (output_dir / "package.json").write_text(json.dumps(pkg_json, indent=2), encoding="utf-8")

    www_dir = output_dir / "www"
    if source_dir and source_dir.exists():
        shutil.copytree(source_dir, www_dir, dirs_exist_ok=True)
    else:
        www_dir.mkdir(parents=True, exist_ok=True)
        if web_url:
            (www_dir / "index.html").write_text(
                f"<!doctype html><html><head><meta http-equiv='refresh' content='0;url={web_url}'></head></html>",
                encoding="utf-8",
            )

    ios_dir = output_dir / "ios"
    shutil.copytree(template_dir, ios_dir, dirs_exist_ok=True)

    public_assets = ios_dir / "App" / "App" / "public"
    public_assets.mkdir(parents=True, exist_ok=True)
    if www_dir.exists():
        shutil.copytree(www_dir, public_assets, dirs_exist_ok=True)

    synced = False
    npx = shutil.which("npx")
    if npx:
        res = subprocess.run([npx, "cap", "sync", "ios"], cwd=str(output_dir), capture_output=True, text=True)
        synced = res.returncode == 0

    return {
        "status": "success",
        "project_dir": str(output_dir),
        "ios_dir": str(ios_dir),
        "cap_synced": synced,
    }
