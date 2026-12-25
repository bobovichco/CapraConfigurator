"""Assemble the Ouroboros GLB from its printable files.

Uses the current "New 3.5mm Version" housings and yoke. Every part shares one
cup frame (X up, Y front-to-back, Z outward). The plain housings that take no
fascia are exported as style variants.
"""

import argparse
from pathlib import Path

import numpy as np
import trimesh

from capra_assembly import (
    MIRROR_X, PIVOT_SCREW_SOLIDS, Assembly, cup_tilt, load_part, placed,
    round_pad, satyr4_part, translation,
)


parser = argparse.ArgumentParser()
parser.add_argument('parts', type=Path, help='Folder holding the Ouroboros print files')
parser.add_argument('satyr4', help='Assembled Satyr 4 GLB')
parser.add_argument('output', help='Destination GLB')
args = parser.parse_args()
satyr4 = trimesh.load(args.satyr4, force='scene')

# Left yoke frame -> assembled headband frame. Fitted by registering the yoke's
# headband socket to the Satyr 4 one; both mount to the same H3-03 arm.
YOKE_TRANSFORM = np.array([
    [0.626015212, 0.110639799, 0.771922139, 32.866458117],
    [0.756317137, 0.155005098, -0.635576752, -74.357920948],
    [-0.189971951, 0.981698658, 0.013356774, 0.968801104],
    [0.0, 0.0, 0.0, 1.0],
])
# Satyr 4 cup axes (X inward, Y down) -> Ouroboros cup axes.
FROM_SATYR_4 = np.array([
    [0.0, -1.0, 0.0, 0.0],
    [0.0, 0.0, 1.0, 0.0],
    [-1.0, 0.0, 0.0, 0.0],
    [0.0, 0.0, 0.0, 1.0],
])
# Yoke pivot (-1.67, 0, 6.1) in the yoke file against (0, 0, 6) in the housing.
CUP_OFFSET = translation(-1.67, 0, 0.1)
# Right cup frame -> mirrored left cup frame: a half turn that keeps X up.
RIGHT_CUP = MIRROR_X @ YOKE_TRANSFORM

tilt = cup_tilt(YOKE_TRANSFORM, pivot=[-1.67, 0, 6.1], axis=[0, 1, 0], outward=[0, 0, 1], target=[1, -0.07, 0])
FLIP_Y = np.diag([1.0, -1.0, 1.0, 1.0])
left_cup = YOKE_TRANSFORM @ tilt @ CUP_OFFSET
right_cup = RIGHT_CUP @ tilt @ CUP_OFFSET @ FLIP_Y

current = args.parts / 'New 3.5mm Version'
fascia = load_part(current / 'ouroboros-fascia.3mf')
yoke = load_part(current / 'ouroboros-yoke-l.3mf')
# The pad mount file sits 1 mm too deep; seat its rim against the housing. The
# baffle stack behind it is drawn uncompressed, so hidden faces still overlap.
pad_mount = placed(load_part(args.parts / 'pad-mountf.stl'), translation(0, 0, -1))
shared = [pad_mount] + [load_part(args.parts / name) for name in (
    'grilled.stl', 'baffle-material-retention-platee.stl', 'driver-mountc.stl', 'tpu-gasketb.stl',
)]

# Stand-in for the salvaged 60 mm ring-radiator driver, which has no CAD.
driver = trimesh.creation.cylinder(radius=29.5, height=5, sections=96, transform=translation(0, 0, 6.6))
pad = round_pad(face_z=-5, inner_r=29.5, outer_r=53.5, thickness=18)
screws = [
    satyr4_part(satyr4, index, translation(-1.67, shift, -7.4) @ FROM_SATYR_4)
    for index, shift in zip(PIVOT_SCREW_SOLIDS, (-10.2, 10.2))
]

assembly = Assembly()
assembly.add_headband(satyr4)
for cup, side_yoke, side in ((right_cup, RIGHT_CUP, 'r'), (left_cup, YOKE_TRANSFORM, 'l')):
    assembly.add(placed(load_part(current / f'ouroboros-rear-housing-{side}.3mf'), cup))
    assembly.add(placed(fascia, cup))
    for mesh in shared:
        assembly.add(placed(mesh, cup))
    assembly.add(placed(yoke, side_yoke))
for cup, side_yoke in ((right_cup, RIGHT_CUP), (left_cup, YOKE_TRANSFORM)):
    assembly.add(placed(pad, cup))
    assembly.add(placed(driver, cup))
    for mesh in screws:
        assembly.add(placed(mesh, side_yoke))
for index, cup, side in ((100, right_cup, 'r'), (101, left_cup, 'l')):
    assembly.add_variant(index, placed(load_part(current / f'ouroboros-rear-housing-{side}-no-fascia.3mf'), cup))
assembly.export(args.output)
