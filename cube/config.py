"""N 阶魔方公共常量（N=2～5 已通过无窗口回归，文档 95_05）。

用途与边界：
- 定义阶数范围、面记号、颜色和打乱步数；
- 几何槽位由 cube.geometry 生成，转动由 cube.moves 生成；
- 本模块不含 pygame、状态或转动逻辑。

可改默认变量：MIN_CUBE_N、MAX_CUBE_N、DEFAULT_CUBE_N、SCRAMBLE_STEPS_BY_N。
踩坑记录：暂无。
"""

MIN_CUBE_N = 2
MAX_CUBE_N = 5
DEFAULT_CUBE_N = 2
GRID_SIZE = DEFAULT_CUBE_N  # 二阶兼容别名

CORNER_COUNT = 8
ORIENT_COUNT = 3
EDGE_ORIENT_COUNT = 2
SCRAMBLE_STEPS_BY_N = {2: 20, 3: 30, 4: 50, 5: 80}
SCRAMBLE_STEPS = SCRAMBLE_STEPS_BY_N[DEFAULT_CUBE_N]

FACE_U, FACE_D, FACE_F, FACE_B, FACE_R, FACE_L = "U", "D", "F", "B", "R", "L"
FACE_NAMES = (FACE_U, FACE_D, FACE_L, FACE_R, FACE_F, FACE_B)

FACE_COLORS = {
    FACE_U: "white",
    FACE_D: "yellow",
    FACE_F: "green",
    FACE_B: "blue",
    FACE_R: "red",
    FACE_L: "orange",
}


def validate_cube_n(n: int) -> None:
    """校验当前方案允许的魔方阶数。"""
    if not isinstance(n, int) or isinstance(n, bool) or not MIN_CUBE_N <= n <= MAX_CUBE_N:
        raise ValueError(f"N 必须是 {MIN_CUBE_N}..{MAX_CUBE_N} 的整数")
