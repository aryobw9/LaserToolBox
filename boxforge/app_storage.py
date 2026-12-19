"""Persistent Application Storage (~/.boxforge/): Recent Projects, User Presets, Materials, & 3D Thumbnails."""
from __future__ import annotations

import json
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .engine.types import BoxParams, JoineryStyle

APP_DIR = Path.home() / ".boxforge"
CACHE_DIR = APP_DIR / "cache" / "thumbs_v3"


@dataclass
class MaterialProfile:
    id: str
    name: str
    thickness: float
    kerf: float
    clearance: float = 0.05
    cut_speed: float = 15.0
    builtin: bool = False


@dataclass
class RecentProject:
    path: str
    name: str
    generator: str
    joinery: str
    updated_at: float


@dataclass
class UserPreset:
    id: str
    name: str
    generator: str
    notes: str
    params: dict[str, Any]
    created_at: float


DEFAULT_MATERIALS: list[MaterialProfile] = [
    MaterialProfile("birch-3", "3 mm Birch Plywood", 3.0, 0.14, 0.05, 15.0, True),
    MaterialProfile("mdf-3", "3 mm MDF", 3.0, 0.16, 0.05, 14.0, True),
    MaterialProfile("ply-4", "4 mm Poplar Plywood", 4.0, 0.15, 0.06, 11.0, True),
    MaterialProfile("ply-6", "6 mm Birch Plywood", 6.0, 0.18, 0.06, 7.5, True),
    MaterialProfile("acrylic-3", "3 mm Cast Acrylic", 3.0, 0.12, 0.08, 12.0, True),
    MaterialProfile("basswood-15", "1.5 mm Basswood", 1.5, 0.10, 0.04, 24.0, True),
]


class AppStorage:
    """Thread-safe local JSON storage for BoxForge desktop settings and libraries."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base = base_dir or APP_DIR
        self.base.mkdir(parents=True, exist_ok=True)
        self.thumb_dir = self.base / "cache" / "thumbs_v4"
        self.thumb_dir.mkdir(parents=True, exist_ok=True)

    def _read_json(self, filename: str, default: Any) -> Any:
        p = self.base / filename
        if not p.exists():
            return default
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return default

    def _write_json(self, filename: str, data: Any) -> None:
        p = self.base / filename
        p.write_text(json.dumps(data, indent=2), encoding="utf-8")

    # ---- Recent Projects ----
    def load_recent(self) -> list[RecentProject]:
        raw = self._read_json("recent_projects.json", [])
        out: list[RecentProject] = []
        for item in raw:
            try:
                rp = RecentProject(**item)
                if Path(rp.path).exists():
                    out.append(rp)
            except Exception:
                pass
        return out[:16]

    def add_recent(self, path: str, name: str, generator: str, joinery: str = "finger") -> None:
        items = [r for r in self.load_recent() if Path(r.path) != Path(path)]
        items.insert(0, RecentProject(path=str(path), name=name, generator=generator, joinery=joinery, updated_at=time.time()))
        self._write_json("recent_projects.json", [asdict(r) for r in items[:16]])

    # ---- Materials Library ----
    def load_materials(self) -> list[MaterialProfile]:
        raw = self._read_json("materials.json", None)
        if not raw:
            self._write_json("materials.json", [asdict(m) for m in DEFAULT_MATERIALS])
            return list(DEFAULT_MATERIALS)
        out: list[MaterialProfile] = []
        for item in raw:
            try:
                out.append(MaterialProfile(**item))
            except Exception:
                pass
        return out or list(DEFAULT_MATERIALS)

    def save_material(self, mat: MaterialProfile) -> MaterialProfile:
        mats = self.load_materials()
        if not mat.id:
            mat.id = f"mat-{uuid.uuid4().hex[:8]}"
        updated = False
        for i, m in enumerate(mats):
            if m.id == mat.id:
                mats[i] = mat
                updated = True
                break
        if not updated:
            mats.append(mat)
        self._write_json("materials.json", [asdict(m) for m in mats])
        return mat

    def delete_material(self, mat_id: str) -> None:
        mats = [m for m in self.load_materials() if m.id != mat_id or m.builtin]
        self._write_json("materials.json", [asdict(m) for m in mats])

    # ---- User Presets ----
    def load_presets(self) -> list[UserPreset]:
        raw = self._read_json("user_presets.json", [])
        out: list[UserPreset] = []
        for item in raw:
            try:
                out.append(UserPreset(**item))
            except Exception:
                pass
        return out

    def save_preset(self, name: str, params: BoxParams, notes: str = "") -> UserPreset:
        presets = self.load_presets()
        up = UserPreset(
            id=f"pre-{uuid.uuid4().hex[:8]}",
            name=name.strip() or f"{params.generator} preset",
            generator=params.generator,
            notes=notes.strip(),
            params=asdict(params),
            created_at=time.time(),
        )
        presets.insert(0, up)
        self._write_json("user_presets.json", [asdict(p) for p in presets])
        return up

    def delete_preset(self, preset_id: str) -> None:
        presets = [p for p in self.load_presets() if p.id != preset_id]
        self._write_json("user_presets.json", [asdict(p) for p in presets])

    # ---- Project File (.boxforge) Save / Load ----
    @staticmethod
    def save_project_file(path: str, params: BoxParams, manual_placements: dict[str, dict[str, Any]] | None = None) -> None:
        payload = {
            "format": "boxforge-project",
            "version": 3,
            "updated_at": time.time(),
            "params": asdict(params),
            "manual_placements": manual_placements or {},
        }
        Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @staticmethod
    def load_project_file(path: str) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if "params" in data and isinstance(data["params"], dict):
            return data["params"], data.get("manual_placements", {})
        # Backward compatibility with V2 flat preset JSON files
        return data, {}

    def thumb_cache_path(self, gen_id: str, joinery: JoineryStyle) -> Path:
        return self.thumb_dir / f"{gen_id}_{joinery}.png"
