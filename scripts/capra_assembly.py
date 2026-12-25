"""Shared helpers for assembling Capra headphones from their print files.

The V3 Capra headband, drivers, and screws are identical across the range, so
they are reused from the assembled Satyr 4 GLB.
"""

from pathlib import Path

import numpy as np
import trimesh


# Satyr 4 left cup frame (see build_satyr_outer_grille_variants.py): X inward,
# Y down, origin at the driver axis on the baffle's ear-side face.
SATYR_4_LEFT = np.array([
    [-0.982007375529, -0.164920840979, -0.091992557401, 32.798948169558],
    [0.180144844956, -0.964248624870, -0.194351290895, -80.234069162479],
    [0.056651118633, 0.207426386092, -0.976608900794, 3.479662623225],
    [0.0, 0.0, 0.0, 1.0],
])
MIRROR_X = np.diag([-1.0, 1.0, 1.0, 1.0])
HEADBAND_SOLIDS = range(6)
DRIVER_SOLIDS = range(48, 54)
OVAL_PAD_SOLID = 86
PIVOT_SCREW_SOLIDS = (64, 65)


def translation(x: float, y: float, z: float) -> np.ndarray:
    return trimesh.transformations.translation_matrix([x, y, z])


def load_part(path: Path) -> trimesh.Trimesh:
    scene = trimesh.load(path, force='scene')
    nodes = list(scene.graph.nodes_geometry)
    if len(nodes) != 1:
        raise RuntimeError(f'Expected one body in {path}; found {len(nodes)}')
    transform, geometry_name = scene.graph[nodes[0]]
    mesh = scene.geometry[geometry_name].copy()
    mesh.apply_transform(transform)
    return mesh


def placed(mesh: trimesh.Trimesh, *transforms: np.ndarray) -> trimesh.Trimesh:
    """Copy a mesh and apply transforms, rightmost first."""
    result = mesh.copy()
    result.apply_transform(np.linalg.multi_dot([np.eye(4), *transforms, np.eye(4)]))
    return result


def satyr4_part(satyr4: trimesh.Scene, index: int, cup_from_satyr4: np.ndarray) -> trimesh.Trimesh:
    """Bring a Satyr 4 left-cup solid into another left cup's frame."""
    return placed(satyr4.geometry[f'solid_{index:03d}'], cup_from_satyr4, np.linalg.inv(SATYR_4_LEFT))


def round_pad(face_z: float, inner_r: float, outer_r: float, thickness: float) -> trimesh.Trimesh:
    """Generic round pad below face_z; pads are bought parts with no CAD release."""
    center_r, half_r = (outer_r + inner_r) / 2, (outer_r - inner_r) / 2
    half_z = thickness / 2
    angles = np.linspace(0, 2 * np.pi, 41)
    exponent = 2 / 3.2
    profile = np.column_stack([
        center_r + half_r * np.sign(np.cos(angles)) * np.abs(np.cos(angles)) ** exponent,
        face_z - half_z + half_z * np.sign(np.sin(angles)) * np.abs(np.sin(angles)) ** exponent,
    ])
    profile[-1] = profile[0]
    return trimesh.creation.revolve(profile, sections=96)


def cup_tilt(yoke_transform: np.ndarray, pivot, axis, outward, target) -> np.ndarray:
    """Swing a cup about its yoke pivot until `outward` faces `target`."""
    axis, outward = np.asarray(axis, float), np.asarray(outward, float)
    local = np.linalg.inv(yoke_transform[:3, :3]) @ np.asarray(target, float)
    local = local - axis * (local @ axis)
    angle = np.arctan2(np.cross(outward, local) @ axis, outward @ local)
    return trimesh.transformations.rotation_matrix(angle, axis, pivot)


class Assembly:
    """Numbers meshes the way the configurator expects them."""

    def __init__(self):
        self.scene = trimesh.Scene()
        self.solids = 0

    def add(self, mesh: trimesh.Trimesh):
        self._store(f'solid_{self.solids:03d}', mesh)
        self.solids += 1

    def add_variant(self, index: int, mesh: trimesh.Trimesh):
        self._store(f'replacement_{index:03d}', mesh)

    def add_headband(self, satyr4: trimesh.Scene):
        for index in HEADBAND_SOLIDS:
            self.add(satyr4.geometry[f'solid_{index:03d}'].copy())

    def export(self, destination: str):
        self.scene.export(destination, file_type='glb')
        print(f'Solids: {self.solids}')
        print(f'Output: {destination}')

    def _store(self, name: str, mesh: trimesh.Trimesh):
        self.scene.add_geometry(mesh, node_name=name, geom_name=name)
