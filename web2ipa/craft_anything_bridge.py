"""Craft Anything (github.com/storytold/craft-anything) integration for Web2IPA."""

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_CRAFT_ANYTHING_REPO = Path.home() / "craft-anything"


def _find_craft_cli(craft_repo: Path) -> Optional[Path]:
    which = shutil.which("craft-anything-cli")
    if which:
        return Path(which)
    for candidate in (
        craft_repo / "target" / "release" / "craft-anything-cli",
        craft_repo / "target" / "debug" / "craft-anything-cli",
        Path.home() / ".local" / "bin" / "craft-anything-cli",
    ):
        if candidate.is_file():
            return candidate
    return None


def _read_craft_version(craft_repo: Path) -> str:
    cargo_toml = craft_repo / "Cargo.toml"
    if not cargo_toml.is_file():
        return "unknown"
    for line in cargo_toml.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.strip().startswith("version ="):
            return line.split("=", 1)[1].strip().strip('"')
    return "unknown"


def craft_ios_blueprint(
    source_dir: Optional[Path],
    app_name: str,
    bundle_id: str,
    output_dir: Path,
    web_url: Optional[str] = None,
    framework: str = "unknown",
    permissions: Optional[List[str]] = None,
    repairs: Optional[List[str]] = None,
    ipa_path: Optional[Path] = None,
    craft_repo: Optional[Path] = None,
) -> Dict[str, Any]:
    """Generates a Craft Anything clean-room blueprint and runs craft-anything-cli triage if compiled."""
    repo = craft_repo or DEFAULT_CRAFT_ANYTHING_REPO
    if not repo.exists():
        return {"status": "error", "error": f"craft-anything repo not found at {repo}"}

    output_dir.mkdir(parents=True, exist_ok=True)
    cli_bin = _find_craft_cli(repo)
    cli_output: Optional[Any] = None

    target_for_cli = str(ipa_path) if (ipa_path and ipa_path.is_file()) else (web_url or (str(source_dir) if source_dir else ""))
    if cli_bin and target_for_cli:
        try:
            proc = subprocess.run(
                [str(cli_bin), "--json", "triage", target_for_cli],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                try:
                    cli_output = json.loads(proc.stdout)
                except json.JSONDecodeError:
                    cli_output = proc.stdout.strip()
        except Exception as exc:
            cli_output = {"warning": f"craft-anything-cli triage skipped: {exc}"}

    blueprint = {
        "source_repo": "https://github.com/storytold/craft-anything",
        "local_repo": str(repo),
        "craft_anything_version": _read_craft_version(repo),
        "target_type": "web-to-iphone",
        "app_name": app_name,
        "bundle_id": bundle_id,
        "web_url": web_url,
        "source_dir": str(source_dir) if source_dir else None,
        "ipa_path": str(ipa_path) if ipa_path else None,
        "framework": framework,
        "permissions": permissions or [],
        "repairs": repairs or [],
        "cli_available": cli_bin is not None,
        "cli_path": str(cli_bin) if cli_bin else None,
        "cli_triage": cli_output,
        "recommended_commands": {
            "triage": f"craft-anything-cli --json triage {target_for_cli}" if target_for_cli else None,
            "rebuild": f"craft-anything-cli rebuild {web_url or target_for_cli}" if (web_url or target_for_cli) else None,
        },
    }

    bp_path = output_dir / f"{bundle_id}_craft_anything.json"
    bp_path.write_text(json.dumps(blueprint, indent=2), encoding="utf-8")

    return {
        "status": "success",
        "blueprint_path": str(bp_path),
        "cli_available": cli_bin is not None,
        "craft_repo": str(repo),
    }
