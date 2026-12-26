"""L2 应用主循环：组合 L1 服务并驱动场景栈（文档 10_03）。

用途与边界：
- App 负责 pygame 初始化、窗口、逻辑画布、事件、固定时间步与每帧绘制；
- EventBus / AssetManager / Input 由 App 创建并共享给场景；
- run_frame 独立封装一帧的逻辑与绘制，便于无窗口循环测试。

可改默认变量：来自 game.config；窗口标题为 WINDOW_TITLE。
踩坑记录：暂无。
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import pygame

from game.config import FIXED_DT, FPS_CAP, LOGICAL_H, LOGICAL_W, MAX_FRAME_DT, SCALE
from game.core.assets import AssetManager
from game.core.events import EventBus
from game.core.input import Input
from game.core.renderer import Renderer
from game.core.scene import SceneManager

WINDOW_TITLE = "MyFristGame"


class App:
    """游戏应用：持有公共服务并驱动场景。"""

    def __init__(
        self,
        *,
        bus: EventBus | None = None,
        assets: AssetManager | None = None,
        input_: Input | None = None,
    ) -> None:
        pygame.init()
        self.window = pygame.display.set_mode((LOGICAL_W * SCALE, LOGICAL_H * SCALE))
        pygame.display.set_caption(WINDOW_TITLE)
        self.canvas = pygame.Surface((LOGICAL_W, LOGICAL_H)).convert()
        self.clock = pygame.time.Clock()

        self.bus = bus if bus is not None else EventBus()
        self.assets = assets if assets is not None else AssetManager()
        self.input = input_ if input_ is not None else Input()
        self.renderer = Renderer(self.canvas, self.assets, SCALE)
        self.scenes = SceneManager(self)

        self.running = True
        self._accumulator = 0.0

    def run(self) -> None:
        """运行主循环；无论正常或异常退出都清理 pygame。"""
        try:
            while self.running:
                frame_dt = self.clock.tick(FPS_CAP) / 1000
                self.process_events()
                if self.running:
                    self.run_frame(frame_dt)
        finally:
            pygame.quit()

    def stop(self) -> None:
        self.running = False

    def process_events(self, events: Iterable[pygame.event.Event] | None = None) -> None:
        """处理 QUIT，其余事件交给 L1 Input 翻译。"""
        for event in pygame.event.get() if events is None else events:
            if event.type == pygame.QUIT:
                self.stop()
            else:
                self.input.handle_event(event, point_mapper=self.window_to_logical)

    def window_to_logical(self, position: Sequence[float]) -> pygame.Vector2:
        """把窗口像素坐标换算为逻辑画布坐标。"""
        window_w, window_h = self.window.get_size()
        return pygame.Vector2(
            position[0] * LOGICAL_W / window_w,
            position[1] * LOGICAL_H / window_h,
        )

    def run_frame(self, frame_dt: float) -> None:
        """推进 0..N 个固定逻辑步，然后绘制一次。"""
        if frame_dt < 0:
            raise ValueError("frame_dt 必须 >= 0")
        self._accumulator += min(frame_dt, MAX_FRAME_DT)
        while self._accumulator >= FIXED_DT:
            intent = self.input.read_intent()
            self.scenes.handle_intent(intent)
            self.scenes.update(FIXED_DT)
            self._accumulator -= FIXED_DT
        self._draw()

    def _draw(self) -> None:
        self.renderer.begin_frame()
        self.scenes.draw(self.renderer)
        pygame.transform.scale(self.canvas, self.window.get_size(), self.window)
        self.window.blit(self.renderer.text_layer, (0, 0))
        pygame.display.flip()
