"""二阶魔方状态与转换公式：当前状态 + 动作 → 新状态（文档 95_04）。

用途与边界：
- CubeState 为不可变状态；apply_move 为纯函数，不改输入；
- CubeModel 在上层封装历史栈与步数，撤销 = 应用逆动作，不保存完整快照；
- 不含 pygame、画面与交互；3 阶棱块与 N 阶扩展见 95_04 第 8 节，不在本模块实现。

可改默认变量：
- SCRAMBLE_STEPS：打乱步数，当前值来自 cube.config（本模块不重复定义）。

踩坑记录：
- 现象：原地写入 perm/orient 后同一动作后续条目读到被覆盖的值。
  根因：src 必须取自旧状态。规避：先复制新数组，源值一律从旧数组读。
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Iterable

from cube.config import CORNER_COUNT, SCRAMBLE_STEPS
from cube.moves import ALL_MOVES, MOVES


@dataclass(frozen=True)
class CubeState:
    """二阶魔方角块状态：perm 为角块身份，orient 为主贴纸朝向 0/1/2。"""

    perm: tuple[int, ...]
    orient: tuple[int, ...]

    def __post_init__(self) -> None:
        if len(self.perm) != CORNER_COUNT or len(self.orient) != CORNER_COUNT:
            raise ValueError("perm / orient 必须为长度 CORNER_COUNT 的序列")
        if sorted(self.perm) != list(range(CORNER_COUNT)):
            raise ValueError("perm 必须是 0..CORNER_COUNT-1 的排列")
        if any(not 0 <= o < 3 for o in self.orient):
            raise ValueError("orient 取值必须为 0 / 1 / 2")

    @classmethod
    def solved(cls) -> CubeState:
        """还原态：perm 为恒等排列，orient 全 0。"""
        return cls(tuple(range(CORNER_COUNT)), (0,) * CORNER_COUNT)

    def is_solved(self) -> bool:
        """全部角块回到家位且朝向为 0。"""
        return all(p == i and o == 0 for i, (p, o) in enumerate(zip(self.perm, self.orient)))

    def sticker_colors(self) -> dict[int, tuple[str, str, str]]:
        """把状态展开为每槽位 F0/F1/F2 三面的颜色（供渲染与守恒校验用）。

        返回：{pos: (F0 色, F1 色, F2 色)}。
        """
        from cube.config import FACE_COLORS, SLOT_FACES

        result: dict[int, tuple[str, str, str]] = {}
        for pos, (corner, orient) in enumerate(zip(self.perm, self.orient)):
            home_faces = SLOT_FACES[corner]
            result[pos] = tuple(
                FACE_COLORS[home_faces[(j - orient) % 3]] for j in range(3)
            )
        return result


def apply_move(state: CubeState, move: str) -> CubeState:
    """按 95_04 公式计算新状态：new_orient[dest] = (old_orient[src] + delta) % 3。

    输入必须是 CubeState；move 必须是 MOVES 的键（含反向动作）。
    不修改输入状态。
    """
    if move not in MOVES:
        raise ValueError(f"未知动作: {move!r}")
    perm = list(state.perm)
    orient = list(state.orient)
    for src, dest, delta in MOVES[move]:
        perm[dest] = state.perm[src]
        orient[dest] = (state.orient[src] + delta) % 3
    return CubeState(tuple(perm), tuple(orient))


class CubeModel:
    """有历史的魔方模型：封装 apply_move，维护步数与撤销。"""

    def __init__(self, state: CubeState | None = None) -> None:
        self.state = state if state is not None else CubeState.solved()
        self.history: list[str] = []
        self.move_count = 0

    def apply_move(self, move: str) -> None:
        """应用一次动作：状态替换 + 压入历史 + 步数 +1（打乱不计入）。"""
        self.state = apply_move(self.state, move)
        self.history.append(move)
        self.move_count += 1

    def scramble(self, count: int = SCRAMBLE_STEPS, rng: random.Random | None = None) -> list[str]:
        """随机打乱，避免连续两次转同一面；不计步数、不写入历史。"""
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
        """弹出最近一次玩家动作并应用其逆动作；无历史时返回 False。"""
        if not self.history:
            return False
        last = self.history.pop()
        inverse = last[:-1] if last.endswith("'") else last + "'"
        self.state = apply_move(self.state, inverse)
        self.move_count -= 1
        return True

    def snapshot(self) -> dict:
        """状态序列化（预留二期存档接口）。"""
        return {
            "version": 1,
            "perm": list(self.state.perm),
            "orient": list(self.state.orient),
            "move_count": self.move_count,
            "history": list(self.history),
        }

    def restore(self, data: dict) -> None:
        """从 snapshot 恢复状态与历史。"""
        self.state = CubeState(tuple(data["perm"]), tuple(data["orient"]))
        self.move_count = int(data.get("move_count", 0))
        self.history = list(data.get("history", []))

    def is_solved(self) -> bool:
        return self.state.is_solved()
