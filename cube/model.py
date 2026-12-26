"""N 阶状态与转动应用（N=2～5 已通过无窗口回归，文档 10_01、95_05）。

用途与边界：
- CubeState 分别保存角块、棱块和中心块；二阶后两类数组为空；
- apply_move 为纯函数，源值始终从旧状态读取；
- CubeModel 管理当前 N、历史、步数、打乱、撤销和版本化快照；
- perm/orient 属性保留为二阶角块兼容别名。
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Iterator

from cube.config import DEFAULT_CUBE_N, FACE_COLORS, SCRAMBLE_STEPS_BY_N
from cube.geometry import ORIENT_COUNTS, PIECE_KINDS, get_geometry
from cube.moves import ALL_MOVES, Move, get_move


@dataclass(frozen=True)
class CubeState:
    corner_perm: tuple[int, ...]
    corner_orient: tuple[int, ...]
    edge_perm: tuple[int, ...] = ()
    edge_orient: tuple[int, ...] = ()
    center_perm: tuple[int, ...] = ()
    n: int = DEFAULT_CUBE_N

    def __post_init__(self) -> None:
        geometry = get_geometry(self.n)
        perms = {
            "corner": self.corner_perm,
            "edge": self.edge_perm,
            "center": self.center_perm,
        }
        orients = {"corner": self.corner_orient, "edge": self.edge_orient}
        for kind in PIECE_KINDS:
            perm = perms[kind]
            expected = len(geometry.slots(kind))
            if len(perm) != expected or sorted(perm) != list(range(expected)):
                raise ValueError(f"{kind}_perm 必须是 0..{expected - 1} 的排列")
            if kind != "center":
                orient = orients[kind]
                if len(orient) != expected:
                    raise ValueError(f"{kind}_orient 长度必须为 {expected}")
                if any(not 0 <= value < ORIENT_COUNTS[kind] for value in orient):
                    raise ValueError(f"{kind}_orient 朝向越界")

    @property
    def perm(self) -> tuple[int, ...]:
        """二阶兼容：角块排列。"""
        return self.corner_perm

    @property
    def orient(self) -> tuple[int, ...]:
        """二阶兼容：角块朝向。"""
        return self.corner_orient

    @classmethod
    def solved(cls, n: int = DEFAULT_CUBE_N) -> CubeState:
        geometry = get_geometry(n)
        return cls(
            corner_perm=tuple(range(len(geometry.corner_slots))),
            corner_orient=(0,) * len(geometry.corner_slots),
            edge_perm=tuple(range(len(geometry.edge_slots))),
            edge_orient=(0,) * len(geometry.edge_slots),
            center_perm=tuple(range(len(geometry.center_slots))),
            n=n,
        )

    def is_solved(self) -> bool:
        return all(
            perm == tuple(range(len(perm)))
            for perm in (self.corner_perm, self.edge_perm, self.center_perm)
        ) and all(value == 0 for value in self.corner_orient + self.edge_orient)

    def piece_colors(self, kind: str) -> dict[int, tuple[str, ...]]:
        """返回指定类型每个槽位的外露面颜色。"""
        geometry = get_geometry(self.n)
        perm = {"corner": self.corner_perm, "edge": self.edge_perm, "center": self.center_perm}[kind]
        orient = None
        if kind == "corner":
            orient = self.corner_orient
        elif kind == "edge":
            orient = self.edge_orient
        result: dict[int, tuple[str, ...]] = {}
        for pos, piece in enumerate(perm):
            home_faces = geometry.slots(kind)[piece].faces
            current_orient = 0 if orient is None else orient[pos]
            result[pos] = tuple(
                FACE_COLORS[home_faces[(index - current_orient) % len(home_faces)]]
                for index in range(len(home_faces))
            )
        return result

    def sticker_colors(self) -> dict[int, tuple[str, ...]]:
        """二阶兼容接口：返回角块每槽位 F0/F1/F2 的颜色。"""
        return self.piece_colors("corner")

    def iter_stickers(self) -> Iterator[tuple[tuple[int, int, int], str, str]]:
        """遍历全部表面贴纸，输出 (槽位坐标, 当前面, 颜色)。"""
        geometry = get_geometry(self.n)
        for kind in PIECE_KINDS:
            colors = self.piece_colors(kind)
            for pos, slot in enumerate(geometry.slots(kind)):
                for face, color in zip(slot.faces, colors[pos]):
                    yield slot.coords, face, color


def _apply_perm(perm: tuple[int, ...], move: Move, kind: str) -> tuple[int, ...]:
    result = list(perm)
    for entry in move.entries(kind):
        result[entry.dest] = perm[entry.src]
    return tuple(result)


def _apply_orient(orient: tuple[int, ...], move: Move, kind: str) -> tuple[int, ...]:
    result = list(orient)
    for entry in move.entries(kind):
        result[entry.dest] = entry.orient_map[orient[entry.src]]
    return tuple(result)


def apply_move(state: CubeState, move: str) -> CubeState:
    """应用当前 N 的动作，返回新状态而不修改输入。"""
    move_spec = get_move(state.n, move)
    return CubeState(
        corner_perm=_apply_perm(state.corner_perm, move_spec, "corner"),
        corner_orient=_apply_orient(state.corner_orient, move_spec, "corner"),
        edge_perm=_apply_perm(state.edge_perm, move_spec, "edge"),
        edge_orient=_apply_orient(state.edge_orient, move_spec, "edge"),
        center_perm=_apply_perm(state.center_perm, move_spec, "center"),
        n=state.n,
    )


class CubeModel:
    """有历史的 N 阶模型；当前默认创建并完成二阶回归。"""

    def __init__(self, state: CubeState | None = None, n: int | None = None) -> None:
        if state is not None and n is not None and state.n != n:
            raise ValueError("state.n 与 n 不一致")
        resolved_n = state.n if state is not None else DEFAULT_CUBE_N if n is None else n
        resolved_state = state if state is not None else CubeState.solved(resolved_n)
        self.n = resolved_n
        self.state = resolved_state
        self.history: list[str] = []
        self.move_count = 0

    def reset(self, n: int) -> None:
        """切换阶数并恢复还原态，清空历史与步数；非法阶数不改变当前模型。"""
        state = CubeState.solved(n)
        self.n = state.n
        self.state = state
        self.history.clear()
        self.move_count = 0

    def apply_move(self, move: str) -> None:
        self.state = apply_move(self.state, move)
        self.history.append(move)
        self.move_count += 1

    def scramble(self, count: int | None = None, rng: random.Random | None = None) -> list[str]:
        """随机打乱；随机动作本身不增加步数、不写入历史。"""
        count = SCRAMBLE_STEPS_BY_N[self.n] if count is None else count
        if count < 0:
            raise ValueError("count 必须 >= 0")
        rng = rng or random.Random()
        seq: list[str] = []
        last_face = None
        for _ in range(count):
            move = rng.choice(ALL_MOVES)
            while move[0] == last_face:
                move = rng.choice(ALL_MOVES)
            seq.append(move)
            last_face = move[0]
            self.state = apply_move(self.state, move)
        return seq

    def undo(self) -> bool:
        if not self.history:
            return False
        last = self.history.pop()
        inverse = last[:-1] if last.endswith("'") else last + "'"
        self.state = apply_move(self.state, inverse)
        self.move_count -= 1
        return True

    def snapshot(self) -> dict:
        return {
            "version": 2,
            "n": self.n,
            "corner_perm": list(self.state.corner_perm),
            "corner_orient": list(self.state.corner_orient),
            "edge_perm": list(self.state.edge_perm),
            "edge_orient": list(self.state.edge_orient),
            "center_perm": list(self.state.center_perm),
            "move_count": self.move_count,
            "history": list(self.history),
        }

    def restore(self, data: dict) -> None:
        version = int(data.get("version", 1))
        if version == 1:
            self.state = CubeState(tuple(data["perm"]), tuple(data["orient"]))
        elif version == 2:
            self.state = CubeState(
                corner_perm=tuple(data["corner_perm"]),
                corner_orient=tuple(data["corner_orient"]),
                edge_perm=tuple(data["edge_perm"]),
                edge_orient=tuple(data["edge_orient"]),
                center_perm=tuple(data["center_perm"]),
                n=int(data["n"]),
            )
        else:
            raise ValueError(f"不支持的快照版本: {version}")
        self.n = self.state.n
        self.move_count = int(data.get("move_count", 0))
        self.history = list(data.get("history", []))

    def is_solved(self) -> bool:
        return self.state.is_solved()
