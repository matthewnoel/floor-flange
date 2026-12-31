# floor-flange

A 3D-printable floor flange with an extra-long socket, for setting a tabletop on
the tubes of an industrial shelf. Screw one to the underside of the top for each
tube, then lower the top so the sockets drop over the tubes. The top can't slide
around, and still lifts straight off.

![The flange from above, below, the front and the top](images/floor-flange.png)

The tube diameter, socket length, screw holes and every other size are CLI flags.
The defaults suit a tube 1" across the outside and #8 flat-head wood screws.

A single-file `build123d` CLI that generates printable STLs. Scaffolded by
[Partwright](https://github.com/matthewnoel/partwright).

## Setup

You need [uv](https://docs.astral.sh/uv/).

```sh
uv venv .venv --python 3.12
uv pip install -r requirements.txt
```

## Usage

Measure your tube's outside diameter, then:

```sh
.venv/bin/python generate.py --tube-od 1in
```

This writes `floor-flange.stl`. Lengths are in millimeters, or in inches with an
`in` suffix.

| Flag | Default | |
|---|---|---|
| `--tube-od` | 1in | Outside diameter of the tube |
| `--tube-gap` | 0.4 | Clearance around the tube, per side |
| `--socket-length` | 60 | How far the tube slides in |
| `--socket-wall` | 5 | Wall thickness of the socket |
| `--rim-width` | 28 | Flange width past the socket |
| `--plate-thickness` | 6 | Thickness of the flange |
| `--cap-thickness` | 6 | Material over the tube's end; 0 leaves it open |
| `--screw-count` | 4 | Number of screws |
| `--screw-hole` | 4.5 | Screw clearance hole |
| `--screw-head` | 9 | Countersink diameter; 0 for flat-bottomed heads |

Add `--check` to test the geometry at those sizes without writing a file.

## Printing

Print it flat side down, without supports. Use about 4 walls and 40% infill, which
takes about 61 g of PLA at the default size. Print one and try it on a tube
before you print the rest.

## Mounting

- The tube needs at least the socket's length of bare metal at its top.
- Pick screws that end inside the tabletop: the plate is 6 mm thick.
- Many light tabletops are hollow, with a paper core. Screws only hold in their
  solid frame, so use anchors anywhere else.

Neither the fit nor the strength has been tested on a printed part yet.

## Development

`preview.py` renders `preview.png`, a multi-view check of the geometry.
[DESIGN_BRIEF.md](DESIGN_BRIEF.md) records the design's intent. To format:

```sh
uv pip install -r requirements-dev.txt
.venv/bin/black *.py
```

## License

[MIT](LICENSE). Use, change, print and sell it freely.
