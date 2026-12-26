"""L2 实体：浮点位置、分轴移动与矩形碰撞（文档 10_04）。

用途与边界：
- Entity 保存 position / velocity / size，rect 提供整数碰撞与绘制矩形；
- move_and_collide 先 X 后 Y，碰撞轴贴边并清零该轴速度；
- bounds 把实体限制在给定活动矩形内。

可改默认变量：无；位置、尺寸、速度由构造参数传入。
踩坑记录：暂无。
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import pygame

RectLike = pygame.Rect | Sequence[int]


class Entity:
    """具有位置、速度和矩形尺寸的基础实体。"""

    def __init__(
        self,
        position: Sequence[float] = (0, 0),
        size: Sequence[float] = (1, 1),
        velocity: Sequence[float] = (0, 0),
    ) -> None:
        self.position = pygame.Vector2(position)
        self.size = pygame.Vector2(size)
        self.velocity = pygame.Vector2(velocity)
        if self.size.x < 1 or self.size.y < 1:
            raise ValueError("实体宽高必须 >= 1")

    @property
    def rect(self) -> pygame.Rect:
        """由当前浮点位置生成整数矩形。"""
        return pygame.Rect(
            round(self.position.x),
            round(self.position.y),
            round(self.size.x),
            round(self.size.y),
        )

    def move_and_collide(
        self,
        dt: float,
        colliders: Iterable[RectLike] = (),
        bounds: RectLike | None = None,
    ) -> None:
        """按固定步长移动，先处理 X 轴，再处理 Y 轴。"""
        if dt < 0:
            raise ValueError("dt 必须 >= 0")
        obstacles = tuple(item if isinstance(item, pygame.Rect) else pygame.Rect(item) for item in colliders)
        boundary = self._to_rect(bounds) if bounds is not None else None
        if boundary is not None:
            if boundary.width < self.rect.width or boundary.height < self.rect.height:
                raise ValueError("bounds 必须能容纳实体")

        self._move_axis("x", self.velocity.x * dt, obstacles)
        self._move_axis("y", self.velocity.y * dt, obstacles)

        if boundary is not None:
            self.position.x = min(max(self.position.x, boundary.left), boundary.right - self.rect.width)
            self.position.y = min(max(self.position.y, boundary.top), boundary.bottom - self.rect.height)

    def _move_axis(self, axis: str, delta: float, obstacles: tuple[pygame.Rect, ...]) -> None:
        if delta == 0:
            return
        setattr(self.position, axis, getattr(self.position, axis) + delta)
        current = self.rect
        for obstacle in obstacles:
            if not current.colliderect(obstacle):
                continue
            if axis == "x":
                self.position.x = obstacle.left - current.width if delta > 0 else obstacle.right
                self.velocity.x = 0
            else:
                self.position.y = obstacle.top - current.height if delta > 0 else obstacle.bottom
                self.velocity.y = 0
            current = self.rect

    @staticmethod
    def _to_rect(value: RectLike) -> pygame.Rect:
        return value if isinstance(value, pygame.Rect) else pygame.Rect(value)
