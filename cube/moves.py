"""按 N 生成外层转动：坐标映射 + 面法线旋转 + orient_map（文档 95_05）。

用途与边界：
- 从统一空间公式生成 U/D/L/R/F/B 及反向动作；
- 每个受影响槽位保存 src、dest 和朝向映射，不手工维护二阶 delta 表；
- 转动表按 (N, 动作名) 缓存，不持有游戏状态。

踩坑记录：
- 现象：旧二阶手工表中 L/B 的块循环方向与从面外观察的顺时针相反，F 的朝向增量与统一公式不一致。
  根因：手工表方向与主面编号容易出错，四转复原与正逆抵消测试无法发现。
  规避：统一使用坐标与法线公式生成，并用六面单步方向样例锁定结果。
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from cube.config import FACE_B, FACE_D, FACE_F, FACE_L, FACE_R, FACE_U, validate_cube_n
from cube.geometry import PIECE_KINDS, get_geometry

BASE_MOVE_NAMES = (FACE_U, FACE_D, FACE_L, FACE_R, FACE_F, FACE_B)
ALL_MOVES = BASE_MOVE_NAMES + tuple(name + "'" for name in BASE_MOVE_NAMES)

FACE_NORMALS = {
    FACE_U: (0, 1, 0),
    FACE_D: (0, -1, 0),
    FACE_F: (0, 0, 1),
    FACE_B: (0, 0, -1),
    FACE_R: (1, 0, 0),
    FACE_L: (-1, 0, 0),
}
NORMAL_FACES = {normal: face for face, normal in FACE_NORMALS.items()}


@dataclass(frozen=True)
class PieceMove:
    src: int
    dest: int
    orient_map: tuple[int, ...] = ()


@dataclass(frozen=True)
class Move:
    name: str
    corner: tuple[PieceMove, ...]
    edge: tuple[PieceMove, ...]
    center: tuple[PieceMove, ...]

    def entries(self, kind: str) -> tuple[PieceMove, ...]:
        if kind == "corner":
            return self.corner
        if kind == "edge":
            return self.edge
        if kind == "center":
            return self.center
        raise ValueError(f"未知块类型: {kind!r}")


def _rotate_coords_once(face: str, coords: tuple[int, int, int], last: int) -> tuple[int, int, int]:
    x, y, z = coords
    if face == FACE_R:
        return x, z, last - y
    if face == FACE_L:
        return x, last - z, y
    if face == FACE_U:
        return last - z, y, x
    if face == FACE_D:
        return z, y, last - x
    if face == FACE_F:
        return y, last - x, z
    if face == FACE_B:
        return last - y, x, z
    raise ValueError(f"未知面: {face!r}")


def _rotate_normal_once(face: str, normal: tuple[int, int, int]) -> tuple[int, int, int]:
    nx, ny, nz = normal
    if face == FACE_R:
        return nx, nz, -ny
    if face == FACE_L:
        return nx, -nz, ny
    if face == FACE_U:
        return -nz, ny, nx
    if face == FACE_D:
        return nz, ny, -nx
    if face == FACE_F:
        return ny, -nx, nz
    if face == FACE_B:
        return -ny, nx, nz
    raise ValueError(f"未知面: {face!r}")


def rotate_coords(face: str, coords: tuple[int, int, int], n: int, inverse: bool = False) -> tuple[int, int, int]:
    result = coords
    for _ in range(3 if inverse else 1):
        result = _rotate_coords_once(face, result, n - 1)
    return result


def rotate_face(face: str, sticker_face: str, inverse: bool = False) -> str:
    normal = FACE_NORMALS[sticker_face]
    for _ in range(3 if inverse else 1):
        normal = _rotate_normal_once(face, normal)
    return NORMAL_FACES[normal]


def _build_move(n: int, name: str) -> Move:
    inverse = name.endswith("'")
    face = name[:-1] if inverse else name
    if face not in BASE_MOVE_NAMES:
        raise ValueError(f"未知动作: {name!r}")
    geometry = get_geometry(n)
    axis = {FACE_R: 0, FACE_L: 0, FACE_U: 1, FACE_D: 1, FACE_F: 2, FACE_B: 2}[face]
    layer = n - 1 if face in (FACE_R, FACE_U, FACE_F) else 0
    groups: dict[str, tuple[PieceMove, ...]] = {}

    for kind in PIECE_KINDS:
        slots = geometry.slots(kind)
        entries: list[PieceMove] = []
        for src, src_slot in enumerate(slots):
            if src_slot.coords[axis] != layer:
                continue
            dest_coords = rotate_coords(face, src_slot.coords, n, inverse)
            dest = geometry.slot_index(kind, dest_coords)
            dest_slot = slots[dest]
            orient_map: tuple[int, ...] = ()
            if kind != "center":
                mapped = []
                for old_orient, src_face in enumerate(src_slot.faces):
                    dest_face = rotate_face(face, src_face, inverse)
                    mapped.append(dest_slot.faces.index(dest_face))
                orient_map = tuple(mapped)
            entries.append(PieceMove(src, dest, orient_map))
        groups[kind] = tuple(sorted(entries, key=lambda entry: entry.src))
    return Move(name, groups["corner"], groups["edge"], groups["center"])


@lru_cache(maxsize=None)
def get_move(n: int, name: str) -> Move:
    validate_cube_n(n)
    return _build_move(n, name)


@lru_cache(maxsize=None)
def get_moves(n: int) -> dict[str, Move]:
    validate_cube_n(n)
    return {name: get_move(n, name) for name in ALL_MOVES}


# 二阶兼容导出；新代码通过 get_move(state.n, name) 获取当前阶数动作。
MOVES = get_moves(2)
BASE_MOVES = {name: MOVES[name] for name in BASE_MOVE_NAMES}
