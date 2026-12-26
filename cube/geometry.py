"""N 阶几何：角块、棱块、中心块槽位与坐标索引（文档 95_05）。

用途与边界：
- 由 0..N-1 坐标生成三类表面槽位；
- 角块面顺序保持二阶既有定义，棱块主面使用固定面优先级；
- 只描述几何，不保存游戏状态、不实现转动。
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import product

from cube.config import (
    FACE_B,
    FACE_D,
    FACE_F,
    FACE_L,
    FACE_R,
    FACE_U,
    validate_cube_n,
)

PIECE_KINDS = ("corner", "edge", "center")
ORIENT_COUNTS = {"corner": 3, "edge": 2, "center": 1}
EDGE_FACE_PRIORITY = (FACE_U, FACE_D, FACE_F, FACE_B, FACE_R, FACE_L)


@dataclass(frozen=True)
class Slot:
    coords: tuple[int, int, int]
    faces: tuple[str, ...]


@dataclass(frozen=True)
class CubeGeometry:
    n: int
    corner_slots: tuple[Slot, ...]
    edge_slots: tuple[Slot, ...]
    center_slots: tuple[Slot, ...]

    def __post_init__(self) -> None:
        indices = {
            kind: {slot.coords: index for index, slot in enumerate(self.slots(kind))}
            for kind in PIECE_KINDS
        }
        object.__setattr__(self, "_indices", indices)

    def slots(self, kind: str) -> tuple[Slot, ...]:
        if kind == "corner":
            return self.corner_slots
        if kind == "edge":
            return self.edge_slots
        if kind == "center":
            return self.center_slots
        raise ValueError(f"未知块类型: {kind!r}")

    def slot_index(self, kind: str, coords: tuple[int, int, int]) -> int:
        try:
            return self._indices[kind][coords]
        except KeyError as exc:
            raise ValueError(f"坐标 {coords!r} 不是 {kind!r} 槽位") from exc


# 角块编号与二阶既有文档一致：URF/UFL/ULB/UBR/DFR/DLF/DBL/DRB。
CORNER_FACE_ORDER = (
    (FACE_U, FACE_R, FACE_F),
    (FACE_U, FACE_F, FACE_L),
    (FACE_U, FACE_L, FACE_B),
    (FACE_U, FACE_B, FACE_R),
    (FACE_D, FACE_F, FACE_R),
    (FACE_D, FACE_L, FACE_F),
    (FACE_D, FACE_B, FACE_L),
    (FACE_D, FACE_R, FACE_B),
)
CORNER_UNIT_COORDS = (
    (1, 1, 1),
    (0, 1, 1),
    (0, 1, 0),
    (1, 1, 0),
    (1, 0, 1),
    (0, 0, 1),
    (0, 0, 0),
    (1, 0, 0),
)


def _coords_faces(coords: tuple[int, int, int], last: int) -> tuple[str, ...]:
    x, y, z = coords
    faces = []
    if x == 0:
        faces.append(FACE_L)
    elif x == last:
        faces.append(FACE_R)
    if y == 0:
        faces.append(FACE_D)
    elif y == last:
        faces.append(FACE_U)
    if z == 0:
        faces.append(FACE_B)
    elif z == last:
        faces.append(FACE_F)
    return tuple(faces)


def _build_geometry(n: int) -> CubeGeometry:
    last = n - 1
    corners = tuple(
        Slot(tuple(value * last for value in unit), faces)
        for unit, faces in zip(CORNER_UNIT_COORDS, CORNER_FACE_ORDER)
    )
    edges: list[Slot] = []
    centers: list[Slot] = []
    for coords in product(range(n), repeat=3):
        boundary_count = sum(value in (0, last) for value in coords)
        if boundary_count == 2:
            faces = tuple(
                face for face in EDGE_FACE_PRIORITY if face in _coords_faces(coords, last)
            )
            edges.append(Slot(coords, faces))
        elif boundary_count == 1:
            centers.append(Slot(coords, _coords_faces(coords, last)))
    return CubeGeometry(n, corners, tuple(edges), tuple(centers))


@lru_cache(maxsize=None)
def get_geometry(n: int) -> CubeGeometry:
    validate_cube_n(n)
    return _build_geometry(n)
