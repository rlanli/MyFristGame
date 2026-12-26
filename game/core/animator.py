"""L2 帧动画：动画注册、切换、循环与结束保持（文档 10_04）。

用途与边界：
- Animation 保存帧序列、单帧时长和循环标记；
- Animator 按帧内累计时间推进，可一次跨越多帧；
- 非循环动画在末帧结束后保持，并设置 finished。

可改默认变量：各动画的 frames、frame_duration、loop 由注册参数传入。
踩坑记录：暂无。
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import pygame


@dataclass(frozen=True)
class Animation:
    frames: tuple[pygame.Surface, ...]
    frame_duration: float
    loop: bool = True

    def __post_init__(self) -> None:
        if not self.frames:
            raise ValueError("动画至少需要一帧")
        if not math.isfinite(self.frame_duration) or self.frame_duration <= 0:
            raise ValueError("frame_duration 必须是大于 0 的有限数值")


class Animator:
    """按名称管理动画并选择当前帧。"""

    def __init__(self) -> None:
        self._animations: dict[str, Animation] = {}
        self.current_name: str | None = None
        self._frame_index = 0
        self._elapsed = 0.0
        self.finished = False

    @property
    def frame_index(self) -> int:
        return self._frame_index

    @property
    def image(self) -> pygame.Surface | None:
        if self.current_name is None:
            return None
        return self._animations[self.current_name].frames[self._frame_index]

    def add_animation(
        self,
        name: str,
        frames: Sequence[pygame.Surface],
        frame_duration: float,
        loop: bool = True,
    ) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("动画名必须是非空字符串")
        self._animations[name] = Animation(tuple(frames), frame_duration, loop)

    def play(self, name: str, restart: bool = False) -> None:
        if name not in self._animations:
            raise KeyError(f"未注册动画: {name!r}")
        if self.current_name != name or restart:
            self.current_name = name
            self._frame_index = 0
            self._elapsed = 0.0
            self.finished = False

    def update(self, dt: float) -> None:
        if not math.isfinite(dt) or dt < 0:
            raise ValueError("dt 必须是 >= 0 的有限数值")
        if self.current_name is None or self.finished:
            return
        animation = self._animations[self.current_name]
        self._elapsed += dt

        while self._elapsed >= animation.frame_duration and not self.finished:
            self._elapsed -= animation.frame_duration
            if self._frame_index + 1 < len(animation.frames):
                self._frame_index += 1
            elif animation.loop:
                self._frame_index = 0
            else:
                self.finished = True
                self._elapsed = 0.0
