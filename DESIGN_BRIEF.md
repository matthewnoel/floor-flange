# Design Brief — floor-flange

A 3D-printed floor flange with an extra-long socket. It screws to the underside
of a tabletop, and the socket drops over the top of a vertical tube, such as the
leg of an industrial shelf. One flange per tube keeps the tabletop from sliding.
The top can still be lifted straight off, which is intended.

## Constraints

- Prints in PLA, flat face down, without supports.
- Every size is adjustable, because neither the tube nor the screws had been
  measured when this was designed.
- The socket is much longer than on a normal floor flange.
- It must suit a hollow-core tabletop, so the tube's load is spread over the
  whole flange.

## Parameters

| Flag | Default | Meaning |
|---|---|---|
| `--tube-od` | 1.25in | Tube outside diameter. **Assumed, not measured** |
| `--tube-gap` | 0.4 mm | Clearance around the tube, per side |
| `--socket-length` | 60 mm | How far the tube slides in |
| `--socket-wall` | 5 mm | Socket wall thickness |
| `--rim-width` | 28 mm | Flange width past the socket |
| `--plate-thickness` | 6 mm | Flange thickness |
| `--cap-thickness` | 6 mm | Material over the tube's end; 0 leaves it open |
| `--screw-count` | 4 | Screws, evenly spaced |
| `--screw-hole` | 4.5 mm | Clearance hole. **Assumed: #8 or 4 mm wood screw** |
| `--screw-head` | 9 mm | 90° countersink diameter; 0 for flat-bottomed heads |

Derived: bore = tube + 2 × gap. Flange diameter = bore + 2 × wall + 2 × rim, and
the rim grows by itself for large screw heads.

## Open questions

- The tube's real outside diameter, and how much bare tube there is at its top.
- Which screws. They must be shorter than the plate plus the tabletop.
- The fit and strength have not been checked on a printed part.
