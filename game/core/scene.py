"""L2 场景与场景栈：生命周期、意图分发和绘制顺序（文档 10_03）。

用途与边界：
- Scene 定义进入、退出、意图、更新和绘制的统一接口；
- SceneManager 只把意图与更新分发给栈顶，绘制则自底向上遍历；
- 本模块只定义协作规则，具体玩法由各场景实现。

可改默认变量：无。
踩坑记录：暂无。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from game.app import App
    from game.core.input import Intent
    from game.core.renderer import Renderer


class Scene:
    """场景基类；生命周期方法默认空实现，子类按需覆盖。"""

    def __init__(self, app: App) -> None:
        self.app = app

    def on_enter(self) -> None:
        """进入场景或从叠加层恢复时调用。"""

    def on_exit(self) -> None:
        """离开场景时调用，用于清理订阅与场景资源。"""

    def handle_intent(self, intent: Intent) -> None:
        """消费当前逻辑步的输入意图。"""

    def update(self, dt: float) -> None:
        """按固定时间步推进场景状态。"""

    def draw(self, renderer: Renderer) -> None:
        """通过渲染器组织场景画面。"""


class SceneManager:
    """栈式场景管理器：change 切换、push 叠加、pop 恢复。"""

    def __init__(self, app: App) -> None:
        self.app = app
        self.stack: list[Scene] = []

    @property
    def current(self) -> Scene | None:
        return self.stack[-1] if self.stack else None

    def change(self, scene: Scene) -> None:
        """退出并清空全部旧场景，然后进入新场景。"""
        while self.stack:
            self.stack.pop().on_exit()
        self.stack.append(scene)
        scene.on_enter()

    def push(self, scene: Scene) -> None:
        """压入叠加场景；下层场景保留在栈中。"""
        self.stack.append(scene)
        scene.on_enter()

    def pop(self) -> None:
        """退出栈顶；若仍有场景，调用新栈顶的恢复入口。"""
        if self.stack:
            self.stack.pop().on_exit()
        if self.stack:
            self.stack[-1].on_enter()

    def handle_intent(self, intent: Intent) -> None:
        if self.stack:
            self.stack[-1].handle_intent(intent)

    def update(self, dt: float) -> None:
        if self.stack:
            self.stack[-1].update(dt)

    def draw(self, renderer: Renderer) -> None:
        for scene in self.stack:
            scene.draw(renderer)
