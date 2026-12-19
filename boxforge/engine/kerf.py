"""Laser kerf, clearance, and standard finger-joint helpers."""
from __future__ import annotations

from dataclasses import dataclass

from .types import BoxParams


@dataclass(frozen=True)
class FitSpec:
    """Derived laser-cutting fit dimensions from material thickness, kerf, and clearance.

    Physics of a laser cutter:
      - Cutting along a closed outer outline removes `kerf / 2` from the outside (part shrinks by `kerf`).
      - Cutting along a closed inner hole removes `kerf / 2` from the inside (hole grows by `kerf`).

    Therefore:
      - For a **press-fit** tab-in-slot (like vbox.dxf):
          nominal tab = `tab`, drawn slot width = `tab - kerf`, drawn slot height = `t - kerf`.
          After cutting: actual tab = `tab - kerf`, actual slot = `(tab - kerf) + kerf = tab` -> tight press-fit!
          With user clearance `c`: drawn slot width = `tab - kerf + c`, drawn slot height = `t - kerf + c`.
      - For **interlocking finger joints** (two panels sharing an edge):
          male fingers are widened by `+kerf` (split `+kerf/2` per side), OR female notches are narrowed by `-kerf`,
          so the actual cut gap equals `clearance`.
    """
    t: float
    kerf: float
    clearance: float
    finger: float

    @property
    def slot_thickness(self) -> float:
        """Drawn width of a closed slot meant to accept a panel of thickness `t`."""
        return max(0.4, self.t - self.kerf + self.clearance)

    def slot_length(self, nominal_tab: float) -> float:
        """Drawn length of a closed slot meant to accept a tab of nominal width `nominal_tab`."""
        return max(1.0, nominal_tab - self.kerf + self.clearance)

    @property
    def finger_comp(self) -> float:
        """Net per-edge kerf compensation (positive = tighter fit, negative = looser)."""
        return self.kerf - self.clearance

    @property
    def slip_gap(self) -> float:
        """Clearance for removable lids, drawers, and sliding parts."""
        return max(0.25, self.clearance + 0.2)


def get_fit(p: BoxParams) -> FitSpec:
    t = max(0.8, float(p.t))
    kerf = max(0.0, min(0.6, float(p.kerf)))
    clearance = max(0.0, min(1.0, float(p.clearance)))
    finger = max(4.0, min(60.0, float(p.finger)))
    return FitSpec(t=t, kerf=kerf, clearance=clearance, finger=finger)


def resolve_dims(p: BoxParams, wall_extra_w: float = 0.0, wall_extra_d: float = 0.0, wall_extra_h: float = 0.0) -> tuple[float, float, float]:
    """Convert user W/D/H (which may be Inside or Outside) into outer W, D, H."""
    if p.inside_dims:
        return (
            max(20.0, p.W + wall_extra_w),
            max(20.0, p.D + wall_extra_d),
            max(12.0, p.H + wall_extra_h),
        )
    return (max(20.0, p.W), max(20.0, p.D), max(12.0, p.H))
