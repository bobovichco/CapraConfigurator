"""Assemble the Satyr 3 GLB from its printable files.

The release ships left-side parts only, all exported in one shared cup frame
(X front-to-back, Y up, Z outward).
"""

import argparse
from pathlib import Path

import numpy as np
import trimesh

from capra_assembly import (
    DRIVER_SOLIDS, MIRROR_X, PIVOT_SCREW_SOLIDS, Assembly, cup_tilt,
    load_part, placed, round_pad, satyr4_part, translation,
)


parser = argparse.ArgumentParser()
parser.add_argument('parts', type=Path, help='Folder holding the Satyr 3 print files')
parser.add_argument('satyr4', help='Assembled Satyr 4 GLB')
parser.add_argument('output', help='Destination GLB')
args = parser.parse_args()
satyr4 = trimesh.load(args.satyr4, force='scene')

# Left yoke frame -> assembled headband frame. Fitted by registering the yoke's
# headband socket to the Satyr 4 one; both mount to the same H3-03 arm.
YOKE_TRANSFORM = np.array([
    [-0.120964461, 0.691890774, 0.711796851, 31.595290473],
    [-0.142126693, 0.697602602, -0.702246832, -68.843688392],
    [-0.982429439, -0.186112242, 0.013951025, 0.600602135],
    [0.0, 0.0, 0.0, 1.0],
])
# Satyr 4 cup axes (X inward, Y down) -> Satyr 3 cup axes.
FROM_SATYR_4 = np.array([
    [0.0, 0.0, -1.0, 0.0],
    [0.0, -1.0, 0.0, 0.0],
    [-1.0, 0.0, 0.0, 0.0],
    [0.0, 0.0, 0.0, 1.0],
])
# Nearly upright: Satyr 4 leans further, but round pads would then touch.
tilt = cup_tilt(YOKE_TRANSFORM, pivot=[0, 0, 6], axis=[1, 0, 0], outward=[0, 0, 1], target=[1, -0.07, 0])

# (left mesh, moves with the cup, mirrored for the right side)
# Unmirrored parts are printed twice as-is, so their lettering stays readable.
colored = [
    (load_part(args.parts / 'housing-l.stl'), True, True),
    (load_part(args.parts / 'fascia.stl'), True, False),
    (load_part(args.parts / 'pad-frame.3mf'), True, False),
    (load_part(args.parts / 'driver-grille.3mf'), True, False),
    # The yoke file sits 1 mm inboard of the housing's pivot bores.
    (placed(load_part(args.parts / 'yoke-l.stl'), translation(0, 0, 1)), False, True),
]
hardware = [
    (round_pad(face_z=-5, inner_r=29.5, outer_r=52.5, thickness=18), True, True),
    *[(satyr4_part(satyr4, index, translation(0, 0, -2) @ FROM_SATYR_4), True, True) for index in DRIVER_SOLIDS],
    *[(satyr4_part(satyr4, index, translation(shift, 0, -7.5) @ FROM_SATYR_4), False, True)
      for index, shift in zip(PIVOT_SCREW_SOLIDS, (7.5, -7.5))],
]

assembly = Assembly()
assembly.add_headband(satyr4)
for group in (colored, hardware):
    for right in (True, False):
        for mesh, in_cup, mirrored in group:
            placement = YOKE_TRANSFORM @ tilt if in_cup else YOKE_TRANSFORM
            if right:
                placement = MIRROR_X @ placement if mirrored else MIRROR_X @ placement @ MIRROR_X
            assembly.add(placed(mesh, placement))
assembly.export(args.output)
