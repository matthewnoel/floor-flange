#!/usr/bin/env python3
"""Generate an STL for floor-flange.

Coordinate system (right-handed), in print orientation: the flat flange face
sits on the build plate at z = 0, centered in X and Y, and the tube socket opens
toward +Z. In use the part is upside down: z = 0 screws to the underside of the
desk and the socket drops over the tube.

All geometry constants are at the top of this file and exposed on the CLI. See
--help.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from build123d import (
    Align,
    Cone,
    Cylinder,
    GeomType,
    Pos,
    chamfer,
    export_stl,
    fillet,
)

# === Part geometry ==========================================================
IN = 25.4

TUBE_OD_MM = 1.0 * IN  # actual outside diameter of the tube; measure yours
TUBE_GAP_MM = 0.4  # clearance around the tube, per side
SOCKET_LENGTH_MM = 60.0  # how far the tube slides in
SOCKET_WALL_MM = 5.0
RIM_WIDTH_MM = 28.0  # flange width past the socket
PLATE_THICKNESS_MM = 6.0
CAP_THICKNESS_MM = 6.0  # material over the tube's end; 0 = open right through
SCREW_COUNT = 4
SCREW_HOLE_MM = 4.5  # clearance hole for a #8 or 4 mm wood screw
SCREW_HEAD_MM = 9.0  # 90 degree countersink; <= SCREW_HOLE_MM = no countersink

SCREW_EDGE_MARGIN_MM = 5.0  # from a screw head to the flange's edge
MIN_FLARE_ROOM_MM = 9.0  # rim width kept beyond a screw head's diameter
MAX_FLARE_MM = 12.0  # radius of the flare between socket and flange
MIN_COUNTERSINK_FLOOR_MM = 1.5  # plate left under a countersink
LEAD_IN_MM = 2.0  # chamfer that guides the tube in
MOUTH_FILLET_MM = 1.5
RIM_FILLET_MM = 2.0
BED_CHAMFER_MM = 0.6  # offsets first-layer spread

_OVERSHOOT_MM = 1.0  # cutters pass the faces they open, for robust Booleans

DEFAULT_OUTPUT = "floor-flange.stl"

_UP = (Align.CENTER, Align.CENTER, Align.MIN)


# ----------------------------------------------------------------------------
# Geometry helpers
# ----------------------------------------------------------------------------


def _circles(part, *, radius: float, z: float):
    """The part's axis-centered circular edges of one radius at one height."""
    found = [
        e
        for e in part.edges().filter_by(GeomType.CIRCLE)
        if abs(e.radius - radius) < 1e-3
        and abs(e.arc_center.Z - z) < 1e-3
        and math.hypot(e.arc_center.X, e.arc_center.Y) < 1e-3
    ]
    if not found:
        raise RuntimeError(f"no circular edge of radius {radius:.2f} at z = {z:.2f}")
    return found


# ----------------------------------------------------------------------------
# Assembly
# ----------------------------------------------------------------------------


def _validate(**sizes) -> None:
    for name in ("tube_od", "socket_length", "socket_wall", "rim_width"):
        if sizes[name] <= 0:
            raise ValueError(f"{name} must be more than 0")
    if sizes["tube_gap"] < 0 or sizes["cap_thickness"] < 0:
        raise ValueError("tube_gap and cap_thickness can't be negative")
    if sizes["socket_wall"] < 2:
        raise ValueError("socket_wall must be at least 2 mm")
    if sizes["plate_thickness"] < 3:
        raise ValueError("plate_thickness must be at least 3 mm")
    if sizes["screw_count"] < 1 or sizes["screw_hole"] <= 0:
        raise ValueError("screw_count and screw_hole must be more than 0")
    height = sizes["cap_thickness"] + sizes["socket_length"]
    if height < sizes["plate_thickness"] + 6:
        raise ValueError("cap + socket must rise at least 6 mm above the plate")


def build_part(
    *,
    tube_od: float = TUBE_OD_MM,
    tube_gap: float = TUBE_GAP_MM,
    socket_length: float = SOCKET_LENGTH_MM,
    socket_wall: float = SOCKET_WALL_MM,
    rim_width: float = RIM_WIDTH_MM,
    plate_thickness: float = PLATE_THICKNESS_MM,
    cap_thickness: float = CAP_THICKNESS_MM,
    screw_count: int = SCREW_COUNT,
    screw_hole: float = SCREW_HOLE_MM,
    screw_head: float = SCREW_HEAD_MM,
):
    """Build the flange as one solid, flat face down at z = 0."""
    _validate(**locals())

    head = max(screw_head, screw_hole)
    bore_r = tube_od / 2 + tube_gap
    socket_r = bore_r + socket_wall
    # Big screw heads widen the flange, so they never run into the flare.
    flange_r = socket_r + max(rim_width, head + MIN_FLARE_ROOM_MM)
    height = cap_thickness + socket_length
    # Screws sit near the edge, which leaves room for a driver beside the socket.
    screw_r = flange_r - head / 2 - SCREW_EDGE_MARGIN_MM
    flare = min(
        MAX_FLARE_MM,
        screw_r - socket_r - head / 2 - 1.0,
        (height - plate_thickness) / 2,
    )
    if 2 * screw_r * math.sin(math.pi / max(screw_count, 2)) < head + 2:
        raise ValueError("too many screws to fit around the flange")

    part = Cylinder(flange_r, plate_thickness, align=_UP)
    part += Cylinder(socket_r, height, align=_UP)
    part = fillet(_circles(part, radius=socket_r, z=plate_thickness), flare)

    bore_from = cap_thickness if cap_thickness > 0 else -_OVERSHOOT_MM
    part -= Pos(0, 0, bore_from) * Cylinder(
        bore_r, height + _OVERSHOOT_MM - bore_from, align=_UP
    )

    part = chamfer(
        _circles(part, radius=bore_r, z=height), min(LEAD_IN_MM, socket_wall * 0.45)
    )
    part = fillet(
        _circles(part, radius=socket_r, z=height),
        min(MOUTH_FILLET_MM, socket_wall * 0.3),
    )
    part = fillet(
        _circles(part, radius=flange_r, z=plate_thickness),
        min(RIM_FILLET_MM, plate_thickness / 2),
    )
    part = chamfer(_circles(part, radius=flange_r, z=0), BED_CHAMFER_MM)

    # A 90 degree countersink is as deep as it is wider than the hole, per side.
    sink = min((head - screw_hole) / 2, plate_thickness - MIN_COUNTERSINK_FLOOR_MM)
    for i in range(screw_count):
        angle = math.radians(360 / screw_count * (i + 0.5))
        at = Pos(screw_r * math.cos(angle), screw_r * math.sin(angle), 0)
        part -= (
            at
            * Pos(0, 0, -_OVERSHOOT_MM)
            * Cylinder(screw_hole / 2, plate_thickness + 2 * _OVERSHOOT_MM, align=_UP)
        )
        if sink > 0:
            part -= (
                at
                * Pos(0, 0, plate_thickness - sink)
                * Cone(
                    screw_hole / 2,
                    screw_hole / 2 + sink + _OVERSHOOT_MM,
                    sink + _OVERSHOOT_MM,
                    align=_UP,
                )
            )
    return part


# ----------------------------------------------------------------------------
# Geometry self-check
# ----------------------------------------------------------------------------


def check_part(solid=None, **sizes) -> bool:
    """Check for one valid solid with the expected size and features."""
    if solid is None:
        solid = build_part(**sizes)
    p = {k: sizes.get(k, v) for k, v in build_part.__kwdefaults__.items()}
    head = max(p["screw_head"], p["screw_hole"])
    bore_r = p["tube_od"] / 2 + p["tube_gap"]
    flange_d = 2 * (
        bore_r + p["socket_wall"] + max(p["rim_width"], head + MIN_FLARE_ROOM_MM)
    )
    height = p["cap_thickness"] + p["socket_length"]

    size = solid.bounding_box().size
    n_solids = len(solid.solids())
    walls = solid.faces().filter_by(GeomType.CYLINDER)
    bores = [f for f in walls if abs(f.radius - bore_r) < 1e-3]
    screws = [f for f in walls if abs(f.radius - p["screw_hole"] / 2) < 1e-3]

    print("geometry self-check:")
    print(f"  solids        : {n_solids}")
    print(f"  bounding box  : {size.X:.2f} x {size.Y:.2f} x {size.Z:.2f} mm")
    print(f"  socket bore   : {2 * bore_r:.2f} mm")
    print(f"  screw holes   : {len(screws)}")

    problems = []
    if n_solids != 1 or not solid.is_valid:
        problems.append(f"expected one valid solid, got {n_solids}")
    for axis, got, want in zip(
        "XYZ", (size.X, size.Y, size.Z), (flange_d, flange_d, height)
    ):
        if abs(got - want) > 0.1:
            problems.append(f"{axis} = {got:.2f} mm, expected {want:.2f}")
    if len(bores) != 1:
        problems.append(f"expected 1 socket bore, found {len(bores)}")
    if len(screws) != p["screw_count"]:
        problems.append(f"expected {p['screw_count']} screw holes, got {len(screws)}")

    for problem in problems:
        print(f"  FAIL: {problem}")
    if not problems:
        print("  OK")
    return not problems


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------


def _length(text: str) -> float:
    """Parse millimeters ("31.75", "31.75mm") or inches ("1.25in", '1.25"')."""
    value = text.strip().lower()
    scale = 1.0
    for suffix, factor in (("mm", 1.0), ("in", IN), ('"', IN)):
        if value.endswith(suffix):
            value, scale = value[: -len(suffix)], factor
            break
    try:
        return float(value) * scale
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"{text!r} is not a length such as 31.75 or 1.25in"
        ) from None


# (flag, help) for every length; each default comes from build_part.
_LENGTH_FLAGS = (
    ("tube-od", "outside diameter of the tube"),
    ("tube-gap", "clearance around the tube, per side"),
    ("socket-length", "how far the tube slides in"),
    ("socket-wall", "wall thickness of the socket"),
    ("rim-width", "flange width past the socket"),
    ("plate-thickness", "thickness of the flange"),
    ("cap-thickness", "material over the tube's end; 0 leaves it open"),
    ("screw-hole", "screw clearance hole diameter"),
    ("screw-head", "countersink diameter; 0 for flat-bottomed screw heads"),
)


def _parse_args():
    p = argparse.ArgumentParser(
        description="Generate an STL for floor-flange. Lengths are in mm, or in "
        "inches with an 'in' suffix, as in --tube-od 1.25in.",
    )
    defaults = build_part.__kwdefaults__
    for flag, text in _LENGTH_FLAGS:
        default = defaults[flag.replace("-", "_")]
        p.add_argument(
            f"--{flag}",
            type=_length,
            default=default,
            metavar="LENGTH",
            help=f"{text}. Default: {default:g} mm.",
        )
    p.add_argument(
        "--screw-count",
        type=int,
        default=SCREW_COUNT,
        metavar="N",
        help=f"number of screw holes. Default: {SCREW_COUNT}.",
    )
    p.add_argument(
        "--output",
        type=Path,
        default=Path(DEFAULT_OUTPUT),
        metavar="PATH",
        help=f"STL output path. Default: {DEFAULT_OUTPUT}.",
    )
    p.add_argument(
        "--check",
        action="store_true",
        help="run the geometry self-check at the given sizes and exit.",
    )
    return p.parse_args()


def main():
    args = _parse_args()
    sizes = {name: getattr(args, name) for name in build_part.__kwdefaults__}

    try:
        solid = build_part(**sizes)
    except ValueError as error:
        sys.exit(f"error: {error}")

    if args.check:
        sys.exit(0 if check_part(solid, **sizes) else 1)

    print("floor-flange — resolved parameters:")
    for name, value in sizes.items():
        unit = "" if name == "screw_count" else " mm"
        print(f"  {name.replace('_', ' '):<16}: {value:g}{unit}")
    print()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    export_stl(solid, str(args.output))
    print(f"Wrote STL: {args.output}")


if __name__ == "__main__":
    main()
