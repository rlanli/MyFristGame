"""二阶魔方转动表：每个动作 4 条 (src, dest, delta)（文档 95_04 第 3 节）。

用途与边界：
- 只放数据与反向表生成，不持有状态；
- delta 一律按 ORIENT_COUNT（mod 3）累加，取值范围 0..ORIENT_COUNT-1；
- 反向动作由正转表逆循环 + delta 取负生成，不手工维护第二套。

可改默认变量：无（数据表；如需修改转动规则，按 95_04 文档公式推导后整体替换）。
踩坑记录：暂无。
"""

from cube.config import ORIENT_COUNT

# 正转表：动作 → 4 条 (src, dest, delta)，每个动作的 4 循环见 95_04
BASE_MOVES = {
    "U": ((0, 1, 0), (1, 2, 0), (2, 3, 0), (3, 0, 0)),
    "D": ((4, 7, 0), (7, 6, 0), (6, 5, 0), (5, 4, 0)),
    "R": ((0, 3, 1), (3, 7, 2), (7, 4, 1), (4, 0, 2)),
    "L": ((1, 2, 1), (2, 6, 2), (6, 5, 1), (5, 1, 2)),
    "F": ((0, 4, 1), (4, 5, 2), (5, 1, 1), (1, 0, 2)),
    "B": ((2, 3, 1), (3, 7, 2), (7, 6, 1), (6, 2, 2)),
}


def inverse_moves(entries):
    """把正转表的 4 条 (src, dest, delta) 转成逆动作的 4 条。"""
    return tuple((dest, src, (-delta) % ORIENT_COUNT) for src, dest, delta in entries)


MOVES = dict(BASE_MOVES)
for _name, _entries in BASE_MOVES.items():
    MOVES[_name + "'"] = inverse_moves(_entries)

# 合法动作名集合，CubeModel.apply_move 据此校验输入
ALL_MOVES = tuple(MOVES.keys())
