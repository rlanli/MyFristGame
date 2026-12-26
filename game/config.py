"""L1 通用配置：窗口、主循环与目录常量（文档 10_02）。

用途与边界：
- 只放与具体玩法无关的默认值；本模块不 import pygame；
- 当前 main.py 起步示例尚未接入，这些常量供后续 L2 App 使用；
- 玩家速度、魔方阶数等玩法数值不放在这里。

可改默认变量：LOGICAL_W / LOGICAL_H、SCALE、FPS_CAP、MAX_FRAME_DT、
SPLIT_LINE_HINT。路径常量由工程位置推导，通常无需手改。
踩坑记录：暂无。
"""

from pathlib import Path

# 窗口与主循环
LOGICAL_W, LOGICAL_H = 320, 180
SCALE = 4
FPS_CAP = 60
FIXED_DT = 1 / FPS_CAP
MAX_FRAME_DT = 0.25
SPLIT_LINE_HINT = 300

# 目录：game/config.py 的上一级即工程根目录
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = PROJECT_ROOT / "assets"
SAVE_DIR = PROJECT_ROOT / "saves"
