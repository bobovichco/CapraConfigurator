"""Assemble the Satyr 2 GLB from its printable files.

Uses the current "New 3.5mm (more screws)" housings and yokes. Both sides are
exported in the Satyr 4 cup frame, but with Y up (X inward, origin on the
baffle's ear-side face).
"""

import argparse
from pathlib import Path

import numpy as np
import trimesh

from capra_assembly import (
    DRIVER_SOLIDS, MIRROR_X, OVAL_PAD_SOLID, PIVOT_SCREW_SOLIDS, Assembly,
    cup_tilt, load_part, placed, satyr4_part, translation,
)


parser = argparse.ArgumentParser()
parser.add_argument('parts', type=Path, help='Folder holding the Satyr 2 print files')
parser.add_argument('satyr4', help='Assembled Satyr 4 GLB')
parser.add_argument('output', help='Destination GLB')
args = parser.parse_args()
satyr4 = trimesh.load(args.satyr4, force='scene')

# Yoke frames -> assembled headband frame. Fitted by registering each yoke's
# headband socket to the Satyr 4 one; both mount to the same H3-03 arm.
LEFT_YOKE = np.array([
    [-0.768948468, 0.632560942, -0.092654781, 35.761826003],
    [0.637182186, 0.746480016, -0.191745788, -74.005901114],
    [-0.052125954, -0.206480606, -0.977061229, 1.994507062],
    [0.0, 0.0, 0.0, 1.0],
])
RIGHT_YOKE = np.array([
    [0.768774882, -0.632457742, -0.094775448, -35.726927500],
    [0.637717898, 0.747027949, 0.187790110, -74.038858063],
    [-0.047969401, -0.204808319, 0.977625945, 1.888316041],
    [0.0, 0.0, 0.0, 1.0],
])
FLIP_Y = np.diag([1.0, -1.0, 1.0, 1.0])
# The housings are exported 5 mm inboard of the baffle, frame, and yokes.
HOUSING_OFFSET = translation(-5, 0, 0)
PIVOT = [-13.5, 0, 0]
# Same lean as the Satyr 4 cups, which take the same oval pads.
LEAN = np.array([0.982, -0.180, 0.0])

current = args.parts / 'New 3.5mm (more screws)'
baffle_frame = load_part(args.parts / 'baffle-frame.stl')
baffle = load_part(args.parts / '50mm-baffle.stl')
cup_hardware = [satyr4_part(satyr4, index, FLIP_Y) for index in (OVAL_PAD_SOLID, *DRIVER_SOLIDS)]
pivot_screws = [satyr4_part(satyr4, index, FLIP_Y) for index in PIVOT_SCREW_SOLIDS]

sides = []
for housing, yoke, yoke_transform, lean in (
    ('satyr-2-rear-housing-right.3mf', 'satyr-2-yoke-right.3mf', RIGHT_YOKE, MIRROR_X[:3, :3] @ LEAN),
    ('satyr-2-housing-left.3mf', 'satyr-2-yoke-left.3mf', LEFT_YOKE, LEAN),
):
    cup = yoke_transform @ cup_tilt(yoke_transform, PIVOT, axis=[0, 0, 1], outward=[-1, 0, 0], target=lean)
    sides.append((
        [
            placed(load_part(current / housing), cup, HOUSING_OFFSET),
            placed(baffle_frame, cup),
            placed(baffle, cup),
            placed(load_part(current / yoke), yoke_transform),
        ],
        [*(placed(mesh, cup) for mesh in cup_hardware), *(placed(mesh, yoke_transform) for mesh in pivot_screws)],
    ))

assembly = Assembly()
assembly.add_headband(satyr4)
for group in (0, 1):
    for side in sides:
        for mesh in side[group]:
            assembly.add(mesh)
assembly.export(args.output)
