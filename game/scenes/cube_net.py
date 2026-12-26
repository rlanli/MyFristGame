"""N 阶魔方 2D 展开图场景：阶数选择、键鼠动作与 CubeModel 的组合（文档 20_01、95_05）。

用途与边界：
- 键盘动作、转动按钮、Scramble/Undo/Reset 与阶数按钮都进入 perform_action；
- net_mapping 提供 6N² 格颜色，Renderer 负责贴纸、按钮与文字；
- 场景持有 CubeModel、指针和按钮数据，规则状态仍由 CubeModel 管理；
- 阶数选择调用公共 reset(n)，并同步重算贴纸尺寸、面级原点与面名尺寸。

可改默认变量：展开图原点、贴纸尺寸、按钮与阶数选择布局、颜色常量。
踩坑记录：暂无。
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from cube.config import FACE_NAMES, MAX_CUBE_N, MIN_CUBE_N
from cube.model import CubeModel
from cube.moves import ALL_MOVES
from cube.net_mapping import build_net_stickers, face_grid_origin
from game.core.input import Intent
from game.core.renderer import Renderer
from game.core.scene import Scene

CUBE_ACTION_KEYS = {face.lower(): face for face in "UDLRFB"}
CUBE_SHIFT_ACTION_KEYS = {face.lower(): face + "'" for face in "UDLRFB"}

NET_ORIGIN = (8, 32)
STICKER_SIZE = 16
STICKER_BORDER = 1
FACE_LABEL_SIZE = 8
UI_FONT_SIZE = 10
HELP_FONT_SIZE = 8

ORDER_LABEL = "N:"
ORDER_LABEL_POS = (50, 10)
ORDER_BUTTON_START = (62, 7)
ORDER_BUTTON_W, ORDER_BUTTON_H = 16, 16
ORDER_BUTTON_GAP = 2
ORDER_ACTION_PREFIX = "order:"
SELECTABLE_ORDERS = tuple(range(MIN_CUBE_N, MAX_CUBE_N + 1))

BUTTON_START = (156, 34)
BUTTON_W, BUTTON_H = 76, 18
BUTTON_GAP_X, BUTTON_GAP_Y = 4, 2
BUTTON_ROWS = (
    ("U", "U'"),
    ("D", "D'"),
    ("L", "L'"),
    ("R", "R'"),
    ("F", "F'"),
    ("B", "B'"),
    ("Scramble", "Undo", "Reset"),
)

BACKGROUND_COLOR = (24, 28, 38)
BUTTON_COLOR = (55, 65, 82)
BUTTON_HOVER_COLOR = (80, 96, 120)
ORDER_ACTIVE_COLOR = (68, 112, 164)
BUTTON_BORDER_COLOR = (150, 165, 185)
TEXT_COLOR = (230, 235, 240)


@dataclass(frozen=True)
class CubeButton:
    label: str
    action: str
    rect: tuple[int, int, int, int]


def point_in_rect(point: Sequence[float], rect: Sequence[int]) -> bool:
    x, y, width, height = rect
    return x <= point[0] < x + width and y <= point[1] < y + height


def build_buttons() -> tuple[CubeButton, ...]:
    """按 BUTTON_ROWS 生成动作按钮；末行三列均分右侧按钮区宽度。"""
    buttons = []
    for row, actions in enumerate(BUTTON_ROWS):
        if len(actions) == 2:
            width = BUTTON_W
        else:
            total_width = 2 * BUTTON_W + BUTTON_GAP_X
            width = (total_width - BUTTON_GAP_X * (len(actions) - 1)) // len(actions)
        for col, label in enumerate(actions):
            x = BUTTON_START[0] + col * (width + BUTTON_GAP_X)
            y = BUTTON_START[1] + row * (BUTTON_H + BUTTON_GAP_Y)
            action = label.lower() if label in ("Scramble", "Undo", "Reset") else label
            buttons.append(CubeButton(label, action, (x, y, width, BUTTON_H)))
    return tuple(buttons)


def build_order_buttons() -> tuple[CubeButton, ...]:
    """按 SELECTABLE_ORDERS 生成顶部 N 阶选择按钮。"""
    buttons = []
    for index, n in enumerate(SELECTABLE_ORDERS):
        x = ORDER_BUTTON_START[0] + index * (ORDER_BUTTON_W + ORDER_BUTTON_GAP)
        buttons.append(
            CubeButton(
                str(n),
                f"{ORDER_ACTION_PREFIX}{n}",
                (x, ORDER_BUTTON_START[1], ORDER_BUTTON_W, ORDER_BUTTON_H),
            )
        )
    return tuple(buttons)


def sticker_size_for(n: int) -> int:
    """按展开图可用区域计算贴纸尺寸。"""
    return max(4, min(STICKER_SIZE, 140 // (4 * n), 105 // (3 * n)))


class CubeNetScene(Scene):
    """N 阶魔方 2D 展开图的可玩场景，默认二阶。"""

    def __init__(self, app, model: CubeModel | None = None) -> None:
        super().__init__(app)
        self.model = model if model is not None else CubeModel()
        self.buttons = build_buttons()
        self.order_buttons = build_order_buttons()
        self.pointer = None
        self._refresh_layout()

    def _refresh_layout(self) -> None:
        """按当前 model.n 重算贴纸尺寸、面级原点与展开图范围。"""
        n = self.model.n
        self.sticker_size = sticker_size_for(n)
        self.face_label_size = max(5, min(FACE_LABEL_SIZE, self.sticker_size - 2))
        self.face_origins = {}
        for face in FACE_NAMES:
            grid_x, grid_y = face_grid_origin(face, n)
            self.face_origins[face] = (
                NET_ORIGIN[0] + grid_x * self.sticker_size,
                NET_ORIGIN[1] + grid_y * self.sticker_size,
            )
        self.net_rect = (
            NET_ORIGIN[0],
            NET_ORIGIN[1],
            4 * n * self.sticker_size,
            3 * n * self.sticker_size,
        )

    def handle_intent(self, intent: Intent) -> None:
        self.pointer = intent.pointer
        for action in intent.actions:
            self.perform_action(action)
        for point in intent.clicks:
            for button in self.buttons + self.order_buttons:
                if point_in_rect(point, button.rect):
                    self.perform_action(button.action)
                    break

    def perform_action(self, action: str) -> bool:
        """执行转动、打乱、撤销、复原或阶数切换；返回动作是否被接受。"""
        if action.startswith(ORDER_ACTION_PREFIX):
            raw = action[len(ORDER_ACTION_PREFIX):]
            if not raw.isdigit():
                return False
            return self.change_order(int(raw))
        if action in ALL_MOVES:
            self.model.apply_move(action)
            return True
        if action == "scramble":
            self.model.scramble()
            return True
        if action == "undo":
            return self.model.undo()
        if action == "reset":
            self.model.reset(self.model.n)
            return True
        return False

    def change_order(self, n: int) -> bool:
        """切换阶数：调用公共 reset(n)，重算布局并清除旧悬停状态。"""
        if not isinstance(n, int) or isinstance(n, bool) or n not in SELECTABLE_ORDERS:
            return False
        self.model.reset(n)
        self._refresh_layout()
        self.pointer = None
        return True

    def draw(self, renderer: Renderer) -> None:
        renderer.clear(BACKGROUND_COLOR)
        self._draw_net(renderer)
        self._draw_order_selector(renderer)
        self._draw_buttons(renderer)
        renderer.draw_text(f"{self.model.n}x{self.model.n} Cube", (8, 8), TEXT_COLOR, UI_FONT_SIZE)
        renderer.draw_text(f"Moves: {self.model.move_count}", (156, 8), TEXT_COLOR, UI_FONT_SIZE)
        status = "SOLVED" if self.model.is_solved() else "PLAYING"
        renderer.draw_text(status, (156, 18), TEXT_COLOR, UI_FONT_SIZE)
        renderer.draw_text("Keys: U D L R F B (+Shift)", (8, 140), TEXT_COLOR, HELP_FONT_SIZE)
        renderer.draw_text("Click: turn / scramble / undo / reset", (8, 152), TEXT_COLOR, HELP_FONT_SIZE)

    def _draw_net(self, renderer: Renderer) -> None:
        cells = build_net_stickers(self.model.state)
        for (face, row, col), color in cells.items():
            face_x, face_y = self.face_origins[face]
            rect = (
                face_x + col * self.sticker_size,
                face_y + row * self.sticker_size,
                self.sticker_size,
                self.sticker_size,
            )
            renderer.draw_rect(color, rect)
            renderer.draw_rect(BUTTON_BORDER_COLOR, rect, STICKER_BORDER)
        for face in "UDLRFB":
            x, y = self.face_origins[face]
            renderer.draw_text(
                face,
                (x + 2, y + 2),
                TEXT_COLOR,
                self.face_label_size,
                background=BACKGROUND_COLOR,
            )

    def _draw_order_selector(self, renderer: Renderer) -> None:
        renderer.draw_text(ORDER_LABEL, ORDER_LABEL_POS, TEXT_COLOR, UI_FONT_SIZE)
        for button in self.order_buttons:
            hovered = self.pointer is not None and point_in_rect(self.pointer, button.rect)
            selected = button.action == f"{ORDER_ACTION_PREFIX}{self.model.n}"
            if hovered:
                color = BUTTON_HOVER_COLOR
            elif selected:
                color = ORDER_ACTIVE_COLOR
            else:
                color = BUTTON_COLOR
            renderer.draw_rect(color, button.rect)
            renderer.draw_rect(BUTTON_BORDER_COLOR, button.rect, 1)
            x, y, width, height = button.rect
            renderer.draw_text(
                button.label,
                (x + width / 2, y + height / 2),
                TEXT_COLOR,
                UI_FONT_SIZE,
                anchor="center",
            )

    def _draw_buttons(self, renderer: Renderer) -> None:
        for button in self.buttons:
            hovered = self.pointer is not None and point_in_rect(self.pointer, button.rect)
            renderer.draw_rect(BUTTON_HOVER_COLOR if hovered else BUTTON_COLOR, button.rect)
            renderer.draw_rect(BUTTON_BORDER_COLOR, button.rect, 1)
            x, y, width, height = button.rect
            renderer.draw_text(
                button.label,
                (x + width / 2, y + height / 2),
                TEXT_COLOR,
                UI_FONT_SIZE,
                anchor="center",
            )

    def _face_origin(self, face: str) -> tuple[int, int]:
        return self.face_origins[face]
