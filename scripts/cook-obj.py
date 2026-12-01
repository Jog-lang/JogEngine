#!/usr/bin/env python3
"""Cook a Wavefront OBJ into JogEngine-ready mesh formats (offline Should S6).

Outputs (under a demo content root — never into engine/ library core):
  *.obj      — triangulated v/vt/vn with f i/i/i; Z-up; +octant; optional atlas UVs
  *.meshbin  — optional GPU blob: u32 nverts, u32 nidx, interleaved f32 POS/UV/NRM
               (32 B/vert), then u32 indices (0-based)

Generalizes examples/dust2_fps/tools/cook_obj.py. Deterministic: stable weld keys,
fixed float formatting, face order preserved from source triangulation.

Usage:
  scripts/cook-obj.py src.obj -o content/meshes/cube.obj
  scripts/cook-obj.py src.obj -o content/meshes/cube.obj --meshbin content/meshes/cube.meshbin
  scripts/cook-obj.py src.obj -o out.obj --scale 0.5 --atlas-uv   # dust2 defaults
  scripts/cook-obj.py src.obj -o out.obj --keep-uv --no-axis-swap
"""
from __future__ import annotations

import argparse
import math
import struct
import sys
from pathlib import Path

# Match engine/assets/mesh.jog defaults (loaders may reject larger meshes).
MESH_VERT_CAP = 12000
MESH_TRI_CAP = 10000

# Atlas quadrant bases: planar micro-UV lives in [0.05, 0.45] within each.
QUAD_BASE = (
    (0.0, 0.0),  # 0 floor/ceil (|nz|)
    (0.5, 0.0),  # 1 |nx|
    (0.0, 0.5),  # 2 |ny|
    (0.5, 0.5),  # 3 else
)


def _parse_face_corner(tok: str) -> tuple[int, int | None, int | None]:
    parts = tok.split("/")
    vi = int(parts[0])
    vti = int(parts[1]) if len(parts) > 1 and parts[1] else None
    vni = int(parts[2]) if len(parts) > 2 and parts[2] else None
    return vi, vti, vni


def _normalize(n: tuple[float, float, float]) -> tuple[float, float, float]:
    x, y, z = n
    L = math.sqrt(x * x + y * y + z * z)
    if L < 1e-12:
        return (0.0, 0.0, 1.0)
    return (x / L, y / L, z / L)


def _face_normal(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    c: tuple[float, float, float],
) -> tuple[float, float, float]:
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    return _normalize((uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx))


def _dominant_quadrant(n: tuple[float, float, float]) -> int:
    ax, ay, az = abs(n[0]), abs(n[1]), abs(n[2])
    if az >= ax and az >= ay:
        return 0
    if ax >= ay and ax >= az:
        return 1
    if ay >= ax and ay >= az:
        return 2
    return 3


def _frac01(x: float) -> float:
    return x - math.floor(x)


def _atlas_uv(
    pos: tuple[float, float, float],
    face_n: tuple[float, float, float],
) -> tuple[float, float]:
    q = _dominant_quadrant(face_n)
    bx, by = QUAD_BASE[q]
    if q == 0:
        s, t = pos[0], pos[1]
    elif q == 1:
        s, t = pos[1], pos[2]
    elif q == 2:
        s, t = pos[0], pos[2]
    else:
        s, t = pos[0], pos[1]
    u = bx + 0.05 + _frac01(s * 0.25) * 0.40
    v = by + 0.05 + _frac01(t * 0.25) * 0.40
    return (u, v)


def _qkey(
    p: tuple[float, float, float],
    uv: tuple[float, float],
    n: tuple[float, float, float],
) -> tuple[int, ...]:
    return (
        int(round(p[0] * 1000.0)),
        int(round(p[1] * 1000.0)),
        int(round(p[2] * 1000.0)),
        int(round(uv[0] * 1000.0)),
        int(round(uv[1] * 1000.0)),
        int(round(n[0] * 1000.0)),
        int(round(n[1] * 1000.0)),
        int(round(n[2] * 1000.0)),
    )


def _fmt6(x: float) -> str:
    return f"{x:.6f}"


def cook(
    src: Path,
    dst: Path,
    *,
    scale: float = 1.0,
    axis_swap: bool = True,
    atlas_uv: bool = False,
    keep_uv: bool = True,
    octant_pad: float = 1.0,
    vert_cap: int = MESH_VERT_CAP,
    tri_cap: int = MESH_TRI_CAP,
    meshbin: Path | None = None,
) -> dict[str, int | float]:
    raw_v: list[tuple[float, float, float]] = []
    raw_vt: list[tuple[float, float]] = []
    raw_vn: list[tuple[float, float, float]] = []
    raw_faces: list[list[tuple[int, int | None, int | None]]] = []

    with src.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("v "):
                _, xs, ys, zs = line.split()[:4]
                x, y, z = float(xs), float(ys), float(zs)
                if axis_swap:
                    # Y-up → Z-up: (x,y,z) → (x,z,y)
                    x, y, z = x * scale, z * scale, y * scale
                else:
                    x, y, z = x * scale, y * scale, z * scale
                raw_v.append((x, y, z))
            elif line.startswith("vt "):
                parts = line.split()
                raw_vt.append((float(parts[1]), float(parts[2])))
            elif line.startswith("vn "):
                parts = line.split()
                nx, ny, nz = float(parts[1]), float(parts[2]), float(parts[3])
                if axis_swap:
                    raw_vn.append(_normalize((nx, nz, ny)))
                else:
                    raw_vn.append(_normalize((nx, ny, nz)))
            elif line.startswith("f "):
                parts = line.split()[1:]
                corners = [_parse_face_corner(p) for p in parts]
                for i in range(1, len(corners) - 1):
                    raw_faces.append([corners[0], corners[i], corners[i + 1]])

    if not raw_v or not raw_faces:
        raise SystemExit(f"no verts/faces in {src}")

    minx = min(v[0] for v in raw_v)
    miny = min(v[1] for v in raw_v)
    minz = min(v[2] for v in raw_v)
    # +octant pad — engine milli SoA poke64 is unsigned-safe for non-negative coords.
    ox = minx - octant_pad
    oy = miny - octant_pad
    oz = minz - octant_pad
    pos = [(x - ox, y - oy, z - oz) for x, y, z in raw_v]

    out_v: list[tuple[float, float, float]] = []
    out_vt: list[tuple[float, float]] = []
    out_vn: list[tuple[float, float, float]] = []
    out_f: list[tuple[int, int, int]] = []
    weld: dict[tuple[int, ...], int] = {}

    def emit_corner(
        vi: int,
        vti: int | None,
        vni: int | None,
        face_n: tuple[float, float, float],
    ) -> int:
        p = pos[vi - 1]
        if vni is not None and 1 <= vni <= len(raw_vn):
            n = raw_vn[vni - 1]
        else:
            n = face_n
        if atlas_uv:
            uv = _atlas_uv(p, face_n)
        elif keep_uv and vti is not None and 1 <= vti <= len(raw_vt):
            uv = raw_vt[vti - 1]
        else:
            uv = (0.0, 0.0)
        key = _qkey(p, uv, n)
        idx = weld.get(key)
        if idx is not None:
            return idx
        idx = len(out_v) + 1  # 1-based OBJ
        weld[key] = idx
        out_v.append(p)
        out_vt.append(uv)
        out_vn.append(n)
        return idx

    for tri in raw_faces:
        (a_vi, a_vt, a_vn), (b_vi, b_vt, b_vn), (c_vi, c_vt, c_vn) = tri
        pa, pb, pc = pos[a_vi - 1], pos[b_vi - 1], pos[c_vi - 1]
        face_n = _face_normal(pa, pb, pc)
        ia = emit_corner(a_vi, a_vt, a_vn, face_n)
        ib = emit_corner(b_vi, b_vt, b_vn, face_n)
        ic = emit_corner(c_vi, c_vt, c_vn, face_n)
        out_f.append((ia, ib, ic))

    if len(out_v) > vert_cap or len(out_f) > tri_cap:
        kept: list[tuple[int, int, int]] = []
        for a, b, c in out_f:
            if a <= vert_cap and b <= vert_cap and c <= vert_cap:
                kept.append((a, b, c))
            if len(kept) >= tri_cap:
                break
        out_f = kept
        if len(out_v) > vert_cap:
            out_v = out_v[:vert_cap]
            out_vt = out_vt[:vert_cap]
            out_vn = out_vn[:vert_cap]

    dst.parent.mkdir(parents=True, exist_ok=True)
    mode = "atlas UV" if (atlas_uv or not keep_uv) else "source UV"
    axis = "Y-up→Z-up" if axis_swap else "axis keep"
    with dst.open("w", encoding="utf-8", newline="\n") as out:
        out.write(
            f"# Cooked for JogEngine: {axis}, scale {scale}, "
            f"recenter +octant, {mode}, f i/i/i\n"
        )
        out.write(f"# verts={len(out_v)} tris={len(out_f)}\n")
        for x, y, z in out_v:
            out.write(f"v {_fmt6(x)} {_fmt6(y)} {_fmt6(z)}\n")
        for u, v in out_vt:
            out.write(f"vt {_fmt6(u)} {_fmt6(v)}\n")
        for nx, ny, nz in out_vn:
            out.write(f"vn {_fmt6(nx)} {_fmt6(ny)} {_fmt6(nz)}\n")
        for a, b, c in out_f:
            out.write(f"f {a}/{a}/{a} {b}/{b}/{b} {c}/{c}/{c}\n")

    if meshbin is not None:
        write_meshbin(meshbin, out_v, out_vt, out_vn, out_f)

    stats: dict[str, int | float] = {
        "verts": len(out_v),
        "tris": len(out_f),
        "offset_x": -ox,
        "offset_y": -oy,
        "offset_z": -oz,
    }
    print(f"wrote {dst} verts={len(out_v)} tris={len(out_f)}")
    if meshbin is not None:
        print(f"wrote {meshbin}")
    print(f"offset ({-ox}, {-oy}, {-oz})")
    return stats


def write_meshbin(
    path: Path,
    verts: list[tuple[float, float, float]],
    uvs: list[tuple[float, float]],
    norms: list[tuple[float, float, float]],
    faces: list[tuple[int, int, int]],
) -> None:
    """GPU meshbin: LE u32 nverts, u32 nidx, then POS/UV/NRM f32 × nverts, u32 idx."""
    nverts = len(verts)
    indices: list[int] = []
    for a, b, c in faces:
        indices.extend((a - 1, b - 1, c - 1))  # 0-based
    nidx = len(indices)
    path.parent.mkdir(parents=True, exist_ok=True)
    parts = [struct.pack("<II", nverts, nidx)]
    for i in range(nverts):
        x, y, z = verts[i]
        u, v = uvs[i]
        nx, ny, nz = norms[i]
        parts.append(struct.pack("<8f", x, y, z, u, v, nx, ny, nz))
    if indices:
        parts.append(struct.pack(f"<{nidx}I", *indices))
    path.write_bytes(b"".join(parts))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("src", type=Path, help="Source Wavefront OBJ")
    ap.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Cooked OBJ path (under demo content root)",
    )
    ap.add_argument(
        "dst",
        nargs="?",
        type=Path,
        help="Cooked OBJ path (positional; dust2-compatible)",
    )
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument(
        "--atlas-uv",
        action="store_true",
        help="Ignore source vt; assign face-normal atlas UVs (dust2)",
    )
    ap.add_argument(
        "--keep-uv",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Keep source vt when not using --atlas-uv (default: true)",
    )
    ap.add_argument(
        "--axis-swap",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Y-up→Z-up (x,y,z)→(x,z,y) (default: true)",
    )
    ap.add_argument("--octant-pad", type=float, default=1.0)
    ap.add_argument("--vert-cap", type=int, default=MESH_VERT_CAP)
    ap.add_argument("--tri-cap", type=int, default=MESH_TRI_CAP)
    ap.add_argument(
        "--meshbin",
        type=Path,
        default=None,
        help="Also write GPU meshbin next to / at this path",
    )
    # dust2 preset: scale 0.5 + atlas UV (engine vert cap still applies)
    ap.add_argument(
        "--dust2",
        action="store_true",
        help="dust2 defaults: --scale 0.5 --atlas-uv --axis-swap",
    )
    args = ap.parse_args()
    out = args.output or args.dst
    if out is None:
        ap.error("need -o/--output or positional dst")
    scale = args.scale
    atlas = args.atlas_uv
    axis = args.axis_swap
    if args.dust2:
        scale = 0.5 if args.scale == 1.0 else args.scale
        atlas = True
        axis = True
    cook(
        args.src,
        out,
        scale=scale,
        axis_swap=axis,
        atlas_uv=atlas,
        keep_uv=args.keep_uv and not atlas,
        octant_pad=args.octant_pad,
        vert_cap=args.vert_cap,
        tri_cap=args.tri_cap,
        meshbin=args.meshbin,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
