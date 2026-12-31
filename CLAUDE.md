# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A single-file Python CLI (`generate.py`) that uses `build123d` to produce STLs.
All geometry is parameterized via named constants at the top of `generate.py`,
and every size a maker would change is exposed via argparse — see `--help`. Default STL output, written to
CWD, is `floor-flange.stl`.

This repo was scaffolded by Partwright. The part is implemented in `build_part`.

## Design documents

`DESIGN_BRIEF.md` is the design record — what the part is, the constraints that
matter, and which dimensions are still assumptions. It is the authority on
intent. The design interview was skipped, so there is no `BUILD_PLAN.md`.

Express derived dimensions as live Python, never as pre-computed numbers:

```python
bore_r = tube_od / 2 + tube_gap   # yes
bore_r = 16.275                   # no
```

A frozen literal makes the part look parametric while quietly ignoring the CLI
flag it depends on — the printed part then refuses to change when the maker
tunes that flag.

## Visual verification loop

This repo can render itself, so **verify geometry visually before declaring a
change done, and show the user the rendered preview.** For every geometry change:

1. Read `DESIGN_BRIEF.md` for the intended geometry, and
   check `reference/` for sketches (see below).
2. Implement or edit `build_part` in `generate.py`.
3. Run `.venv/bin/python generate.py` — exports the STL and surfaces build errors.
4. Run `.venv/bin/python preview.py` — renders `preview.png`, a 2x2 contact sheet
   (isometric, top, front, right).
5. **`Read` `preview.png`** and check it against the brief: right overall shape,
   +Z up, floor on z = 0, centered in X/Y, features placed correctly, no gaps
   from Boolean issues.
6. If it is wrong, fix `build_part` and repeat from step 3. If it is right,
   **show the user `preview.png`** and summarize what changed.

`preview.py` imports `build_part` from `generate.py` and calls it with no
arguments, so **`build_part` must always be callable with no arguments** (every
parameter keeps a default). The renderer is installed by
`uv pip install -r requirements.txt`. For a multi-component part, extend
`preview.py` to render each component (loop over them, or fuse for a combined view).

## Coordinate system

Print orientation: the flat flange face sits on the build plate at z = 0 and the
socket opens toward +Z. In use the part is upside down, with z = 0 against the
underside of the desk.

The part is centered in X and Y unless a geometry decision says otherwise.

## Python environment caveat

The README uses `uv` because some local Homebrew Python installs have a broken
`pyexpat` that makes `python -m venv` fail at `ensurepip`. `uv` sidesteps this
by managing its own Python. Don't restructure `generate.py` to "work around" a
broken interpreter — use `uv` to get a clean Python 3.12.

## Code style

Python is formatted with [black](https://black.readthedocs.io/) (pinned in
`requirements-dev.txt`). Black is **not** in the runtime venv, so install the dev
deps once before formatting:

```sh
uv pip install -r requirements-dev.txt
```

Then run `.venv/bin/black generate.py` after edits — black is the source of
truth, so don't hand-align constants or wrap lines manually.

## Boolean-robustness conventions

OCCT booleans are flaky when an operation must resolve two coincident faces, and
the artifacts only show up after STL export. When you add a feature that cuts or
fuses to a face of the parent solid, give the cutter a small overshoot (a
`_FACE_OVERLAP_MM`-style tab) so the Boolean never resolves a coincident face.

Fillets need the same care on edge selection. A single scalar radius usually
cannot be applied to a whole edge set at once — at a tight concave corner the
requested radius exceeds the available room and OCCT raises
`ValueError: Failed creating a fillet`. Select the edges deliberately (filter by
position or orientation, e.g. only the four vertical outer corners) rather than
filleting every edge, and keep the radius within what the geometry allows.

## Reference sketches

The `reference/` folder holds design-intent drawings — SVGs from
`partwright sketch` and reference photos. **Look there before implementing
geometry** and reconcile `build_part` against what you find. Precise-mode SVGs
carry a real millimeter scale in their metadata; treat those dimensions as
authoritative.

## Non-obvious geometry decisions

- **The socket is closed by default** (`CAP_THICKNESS_MM`). The tube then pushes
  on the whole flange instead of on one spot of a hollow-core desktop.
- **Flange size follows the socket and the screw heads.** It is not a parameter
  of its own, so a bigger tube or screw can't run the socket's flare into the
  screw holes.
- **Screws sit near the edge** to leave room for a driver beside the long socket.
