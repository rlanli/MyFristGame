"""N 阶展开图映射：全部表面贴纸 → 6N² 格颜色（文档 20_01、95_05）。

用途与边界：
- face_cell 按各面的观察方向，把槽位坐标转成面内行列；
- build_net_stickers 遍历角块、棱块和中心块，不修改状态；
- 输出纯数据 {(face, row, col): color}，不依赖 pygame。
"""

from __future__ import annotations

from cube.config import DEFAULT_CUBE_N, FACE_B, FACE_D, FACE_F, FACE_L, FACE_R, FACE_U
from cube.model import CubeState

NetCell = tuple[str, int, int]
NetStickers = dict[NetCell, str]


def face_grid_origin(face: str, n: int = DEFAULT_CUBE_N) -> tuple[int, int]:
    origins = {
        FACE_U: (n, 0),
        FACE_L: (0, n),
        FACE_F: (n, n),
        FACE_R: (2 * n, n),
        FACE_B: (3 * n, n),
        FACE_D: (n, 2 * n),
    }
    try:
        return origins[face]
    except KeyError as exc:
        raise ValueError(f"未知面: {face!r}") from exc


FACE_GRID_ORIGINS = {face: face_grid_origin(face) for face in (FACE_U, FACE_L, FACE_F, FACE_R, FACE_B, FACE_D)}


def face_cell(face: str, coords: tuple[int, int, int], n: int = DEFAULT_CUBE_N) -> tuple[int, int]:
    """把槽位坐标转换为该面的 ``(row, col)``。"""
    x, y, z = coords
    last = n - 1
    if face in (FACE_U, FACE_D):
        return last - z, x
    if face == FACE_F:
        return last - y, x
    if face == FACE_B:
        return last - y, last - x
    if face == FACE_R:
        return last - y, last - z
    if face == FACE_L:
        return last - y, z
    raise ValueError(f"未知面: {face!r}")


def build_net_stickers(state: CubeState) -> NetStickers:
    """把当前状态的全部表面块展开为 ``6N²`` 个颜色条目。"""
    result: NetStickers = {}
    for coords, face, color in state.iter_stickers():
        row, col = face_cell(face, coords, state.n)
        cell = (face, row, col)
        if cell in result:
            raise ValueError(f"展开图格子重复: {cell!r}")
        result[cell] = color

    expected = 6 * state.n * state.n
    if len(result) != expected:
        raise ValueError(f"展开图应有 {expected} 格，实际为 {len(result)}")
    return result
