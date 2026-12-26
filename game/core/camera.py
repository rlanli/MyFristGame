"""L2 相机：目标跟随与世界 / 屏幕坐标转换（文档 10_04）。

用途与边界：
- offset 是世界坐标中位于屏幕左上角的点；
- follow 居中跟随实体、Rect 或点，并按 world_bounds 限制偏移；
- apply / apply_point 转到屏幕坐标，screen_to_world 做反向换算。

可改默认变量：view_size、world_bounds 由构造参数传入。
踩坑记录：暂无。
"""

from __future__ import annotations

from collections.abc import Sequence

import pygame

RectLike = pygame.Rect | Sequence[int]
PointLike = pygame.Vector2 | Sequence[float]


class Camera:
    """带可选世界边界的二维相机。"""

    def __init__(self, view_size: Sequence[float], world_bounds: RectLike | None = None) -> None:
        self.view_size = pygame.Vector2(view_size)
        if self.view_size.x <= 0 or self.view_size.y <= 0:
            raise ValueError("view_size 必须大于 0")
        self.world_bounds = self._to_rect(world_bounds) if world_bounds is not None else None
        if self.world_bounds is not None:
            if self.world_bounds.width < self.view_size.x or self.world_bounds.height < self.view_size.y:
                raise ValueError("world_bounds 必须能容纳相机视图")
        self.offset = pygame.Vector2()

    def follow(self, target: object) -> None:
        """把目标矩形或点的中心移到视图中心。"""
        center = self._target_center(target)
        self.offset = center - self.view_size / 2
        if self.world_bounds is not None:
            self.offset.x = min(
                max(self.offset.x, self.world_bounds.left),
                self.world_bounds.right - self.view_size.x,
            )
            self.offset.y = min(
                max(self.offset.y, self.world_bounds.top),
                self.world_bounds.bottom - self.view_size.y,
            )

    def apply(self, rect: RectLike) -> pygame.Rect:
        """把世界坐标矩形转换为屏幕坐标矩形。"""
        source = self._to_rect(rect)
        return pygame.Rect(
            round(source.x - self.offset.x),
            round(source.y - self.offset.y),
            source.width,
            source.height,
        )

    def apply_point(self, point: PointLike) -> pygame.Vector2:
        return pygame.Vector2(point) - self.offset

    def screen_to_world(self, point: PointLike) -> pygame.Vector2:
        return pygame.Vector2(point) + self.offset

    @staticmethod
    def _target_center(target: object) -> pygame.Vector2:
        if hasattr(target, "rect"):
            target = target.rect
        if isinstance(target, pygame.Rect):
            return pygame.Vector2(target.center)
        return pygame.Vector2(target)

    @staticmethod
    def _to_rect(value: RectLike) -> pygame.Rect:
        return value if isinstance(value, pygame.Rect) else pygame.Rect(value)
