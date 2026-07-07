#!/usr/bin/env python3
"""Validate .spec/ STD scaffold — steering, feature triplets, feature-map consistency."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from loop_common import (  # noqa: E402
    FEATURE_MAP_PATH,
    ROOT as LOOP_ROOT,
    SPEC_DIR,
    get_spec_dir_for_feature,
    load_feature_map,
    load_roadmap,
    validate_spec_triplet,
)

STEERING_FILES = ("product.md", "tech.md", "structure.md")
VALIDATION_FILES = ("suites.md", "autonomous-ops.md")
TRIPLET = ("requirement.md", "design.md", "task.md")


def validate_steering() -> list[str]:
    errors: list[str] = []
    steering = SPEC_DIR / "steering"
    for name in STEERING_FILES:
        if not (steering / name).is_file():
            errors.append(f"missing steering/{name}")
    return errors


def validate_validation_docs() -> list[str]:
    errors: list[str] = []
    val_dir = SPEC_DIR / "validation"
    for name in VALIDATION_FILES:
        if not (val_dir / name).is_file():
            errors.append(f"missing validation/{name}")
    return errors


def validate_feature_folders(fmap: dict) -> list[str]:
    errors: list[str] = []
    features_root = SPEC_DIR / "features"
    if not features_root.is_dir():
        return ["missing .spec/features/ directory"]

    # Every folder under features/ must have full triplet
    for spec_dir in sorted(features_root.iterdir()):
        if not spec_dir.is_dir():
            continue
        triplet = validate_spec_triplet(spec_dir)
        if not triplet["ok"]:
            errors.append(f"{triplet['spec_dir']}: missing {triplet['missing']}")

    # Every feature-map entry must point to existing folder with triplet
    features_map = fmap.get("features") or {}
    for feat_id, entry in features_map.items():
        folder = entry.get("spec") if isinstance(entry, dict) else entry
        if not folder:
            errors.append(f"feature-map {feat_id}: no spec folder")
            continue
        spec_dir = features_root / str(folder)
        triplet = validate_spec_triplet(spec_dir)
        if not triplet["ok"]:
            errors.append(f"feature-map {feat_id} → {folder}: missing {triplet['missing']}")

    return errors


def validate_roadmap_coverage(fmap: dict) -> list[str]:
    """Warn-style: roadmap features without explicit map still resolve via epic/default."""
    errors: list[str] = []
    data = load_roadmap()
    features_map = fmap.get("features") or {}
    for feat in data.get("features") or []:
        fid = feat.get("id")
        if not fid:
            continue
        spec_dir = get_spec_dir_for_feature(fid, feat)
        if not spec_dir.is_dir():
            errors.append(f"roadmap {fid}: resolved spec dir missing: {spec_dir.relative_to(ROOT)}")
            continue
        triplet = validate_spec_triplet(spec_dir)
        if not triplet["ok"]:
            errors.append(f"roadmap {fid}: {triplet['spec_dir']} missing {triplet['missing']}")
        if fid not in features_map and str(feat.get("status", "")).lower() not in {"done", "deferred", "blocked"}:
            # informational only — epic fallback is OK
            pass
    return errors


def main() -> int:
    if not SPEC_DIR.is_dir():
        print(json.dumps({"ok": False, "error": ".spec/ directory missing"}))
        return 1

    if not FEATURE_MAP_PATH.is_file():
        print(json.dumps({"ok": False, "error": "feature-map.yaml missing"}))
        return 1

    fmap = load_feature_map()
    errors: list[str] = []
    errors.extend(validate_steering())
    errors.extend(validate_validation_docs())
    errors.extend(validate_feature_folders(fmap))
    errors.extend(validate_roadmap_coverage(fmap))

    result = {
        "ok": len(errors) == 0,
        "spec_root": str(SPEC_DIR.relative_to(LOOP_ROOT)),
        "feature_folders": len(list((SPEC_DIR / "features").iterdir())),
        "errors": errors,
    }
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
