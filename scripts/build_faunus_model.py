"""Assemble the Faunus v1.1 GLB from its printable files.

Faunus clips onto a bought Koss-style headband (KSC75 / Porta Pro), which has
no CAD release, so a simplified steel band stands in for it here. Cup files
share one frame: X front-to-back, Y up, Z outward.
"""

import argparse
from pathlib import Path

import numpy as np
import trimesh
from scipy.interpolate import CubicSpline

from capra_assembly import Assembly, MIRROR_X, load_part, placed, round_pad, translation


parser = argparse.ArgumentParser()
parser.add_argument('parts', type=Path, help='Folder holding the Faunus print files')
parser.add_argument('output', help='Destination GLB')
args = parser.parse_args()

# Left cup frame -> headphone frame (Z outward becomes +X, X becomes -Z).
LEFT_CUP = (
    translation(20, 0, 0)
    @ trimesh.transformations.rotation_matrix(np.radians(-7), [0, 0, 1])
    @ np.array([[0.0, 0.0, 1.0, 0.0], [0.0, 1.0, 0.0, 0.0], [-1.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0]])
)
# The right cup is the left placement turned half way round, not mirrored.
FLIP_X = np.diag([-1.0, 1.0, 1.0, 1.0])
RIGHT_CUP = MIRROR_X @ LEFT_CUP @ FLIP_X
# Center of the clip bar on the back of each cup.
BAR = (LEFT_CUP @ [0, 0, 13.5, 1])[:2]


def sweep(path: np.ndarray, width: float, thickness: float) -> trimesh.Trimesh:
    """Sweep a flat strip along an XY path; width runs along Z."""
    tangent = np.gradient(path, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    normal = np.column_stack([-tangent[:, 1], tangent[:, 0]]) * thickness / 2
    rings = np.stack([
        np.column_stack([path + sign * normal, np.full(len(path), z)])
        for sign, z in ((1, -width / 2), (1, width / 2), (-1, width / 2), (-1, -width / 2))
    ], axis=1)
    faces = []
    for i in range(len(path) - 1):
        for j in range(4):
            a, b = i * 4 + j, i * 4 + (j + 1) % 4
            faces += [[a, b, b + 4], [a, b + 4, a + 4]]
    last = (len(path) - 1) * 4
    faces += [[0, 2, 1], [0, 3, 2], [last, last + 1, last + 2], [last, last + 2, last + 3]]
    mesh = trimesh.Trimesh(rings.reshape(-1, 3), faces)
    mesh.fix_normals()
    return mesh


points = np.array([[0, 158], [48, 138], [74, 92], [66, 48], [BAR[0] + 8, 18], [BAR[0] + 1.5, -5]])
length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
curve = CubicSpline(length, points, bc_type=((1, [1.0, 0.0]), 'not-a-knot'))
arm_start = length[3]
half_band = curve(np.linspace(0, arm_start + 12, 80))
band = sweep(np.vstack([half_band[:0:-1] * [-1, 1], half_band]), width=9, thickness=1.2)
left_arm = trimesh.util.concatenate([
    sweep(curve(np.linspace(arm_start - 8, length[-1], 50)), width=11, thickness=4),
    trimesh.creation.box([7, 10, 9], transform=translation(BAR[0], BAR[1], 0)),
])

connector = args.parts / '3.5mm Connector'
grille = load_part(args.parts / 'faunus-1-grille.stl')
# The grille presses into the pad rim, flush with its ear side.
grille_offset = translation(0, 0, -3)
pad = round_pad(face_z=-1.5, inner_r=9, outer_r=28, thickness=12)
driver = trimesh.creation.cylinder(radius=18.8, height=3, sections=96, transform=translation(0, 0, 1.7))

assembly = Assembly()
for cup, side in ((RIGHT_CUP, 'right'), (LEFT_CUP, 'left')):
    assembly.add(placed(load_part(connector / f'faunus-1-35mm-{side}.stl'), cup))
    assembly.add(placed(grille, cup, grille_offset))
for cup in (RIGHT_CUP, LEFT_CUP):
    assembly.add(placed(pad, cup))
    assembly.add(placed(driver, cup))
assembly.add(band)
assembly.add(placed(left_arm, MIRROR_X))
assembly.add(left_arm)
assembly.export(args.output)
