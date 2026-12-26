"""移动方块场景：验证主循环、输入与 Entity 的组合（文档 10_03、10_04）。

用途与边界：
- 消费 Intent.move，把方向转换为 Entity.velocity；
- Entity 按固定 dt 更新位置并限制在逻辑画布内；
- 通过 L2 Renderer 组织清屏与矩形绘制；
- 玩家速度、尺寸与颜色属于本场景的玩法常量。

可改默认变量：PLAYER_SPEED、PLAYER_SIZE、PLAYER_START、BACKGROUND_COLOR、PLAYER_COLOR。
踩坑记录：暂无。
"""

from __future__ import annotations

from game.config import LOGICAL_H, LOGICAL_W
from game.core.entity import Entity
from game.core.input import Intent
from game.core.renderer import Renderer
from game.core.scene import Scene

PLAYER_SPEED = 90
PLAYER_SIZE = 16
PLAYER_START = (150, 80)
BACKGROUND_COLOR = (30, 40, 60)
PLAYER_COLOR = (240, 200, 60)


class PlayScene(Scene):
    """可用 WASD 或方向键移动的最小场景。"""

    def __init__(self, app) -> None:
        super().__init__(app)
        self.player = Entity(PLAYER_START, (PLAYER_SIZE, PLAYER_SIZE))

    @property
    def x(self) -> float:
        return self.player.position.x

    @property
    def y(self) -> float:
        return self.player.position.y

    def handle_intent(self, intent: Intent) -> None:
        self.player.velocity = intent.move * PLAYER_SPEED

    def update(self, dt: float) -> None:
        self.player.move_and_collide(dt, bounds=(0, 0, LOGICAL_W, LOGICAL_H))

    def draw(self, renderer: Renderer) -> None:
        renderer.clear(BACKGROUND_COLOR)
        renderer.draw_rect(PLAYER_COLOR, self.player.rect)
