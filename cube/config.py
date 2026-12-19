"""二阶魔方常量：槽位坐标、槽位面顺序与角块家朝向（文档 95_04）。

用途与边界：
- 只定义静态数据，不含任何转动逻辑与 pygame 依赖；
- 本版固定为 2 阶角块模型；N 阶扩展见 95_04 第 8 节，不在本模块处理。

可改默认变量：无（本模块全是静态常量）。
踩坑记录：暂无。
"""

# 槽位（位置编号）常量
CORNER_COUNT = 8
ORIENT_COUNT = 3  # 朝向值域 0/1/2
GRID_SIZE = 2  # 每边格数（阶数 N），槽位坐标取 0..GRID_SIZE-1
SCRAMBLE_STEPS = 20

# 六个面的记号；主面 F0 固定为 U / D
FACE_U, FACE_D, FACE_F, FACE_B, FACE_R, FACE_L = "U", "D", "F", "B", "R", "L"

# 角块家三色按 F0/F1/F2 排列，主贴纸为家颜色的第 0 项（白 / 黄）
SLOT_NAMES = ("URF", "UFL", "ULB", "UBR", "DFR", "DLF", "DBL", "DRB")
SLOT_COORDS = (
    (1, 1, 1),  # 0 URF
    (0, 1, 1),  # 1 UFL
    (0, 1, 0),  # 2 ULB
    (1, 1, 0),  # 3 UBR
    (1, 0, 1),  # 4 DFR
    (0, 0, 1),  # 5 DLF
    (0, 0, 0),  # 6 DBL
    (1, 0, 0),  # 7 DRB
)
# 槽位三个外露面（F0 / F1 / F2），朝向 0 表示主贴纸落在 F0 面
SLOT_FACES = (
    (FACE_U, FACE_R, FACE_F),
    (FACE_U, FACE_F, FACE_L),
    (FACE_U, FACE_L, FACE_B),
    (FACE_U, FACE_B, FACE_R),
    (FACE_D, FACE_F, FACE_R),
    (FACE_D, FACE_L, FACE_F),
    (FACE_D, FACE_B, FACE_L),
    (FACE_D, FACE_R, FACE_B),
)

# 面记号 → 颜色名，渲染层据此查色值
FACE_COLORS = {
    FACE_U: "white",
    FACE_D: "yellow",
    FACE_F: "green",
    FACE_B: "blue",
    FACE_R: "red",
    FACE_L: "orange",
}
