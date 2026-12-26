"""L2 基础渲染器：逻辑画布图形与窗口分辨率文字（文档 10_03）。

用途与边界：
- 矩形和边框绘制在逻辑画布上，保持原有像素网格；
- 文字在独立的高分辨率透明层绘制，由 App 在画布放大后合成；
- 字体通过 AssetManager 缓存，字号和坐标按 scale 放大。

可改默认变量：TEXT_ANTIALIAS、文字颜色、字号、锚点与底框由调用参数传入。
踩坑记录：
- 现象：小字号文字随逻辑画布最近邻放大后仍有锯齿。
  根因：文字先在低分辨率画布栅格化。规避：文字直接在窗口分辨率层绘制。
"""

from __future__ import annotations

from collections.abc import Sequence

import pygame

from game.core.assets import AssetManager

Color = str | tuple[int, int, int] | tuple[int, int, int, int]
RectLike = pygame.Rect | Sequence[int]
TEXT_ANTIALIAS = True
TEXT_ANCHORS = {
    "topleft",
    "topright",
    "bottomleft",
    "bottomright",
    "center",
    "midtop",
    "midbottom",
    "midleft",
    "midright",
}


class Renderer:
    """分离逻辑图形与高分辨率文字的基础绘制器。"""

    def __init__(self, canvas: pygame.Surface, assets: AssetManager | None = None, scale: int = 1) -> None:
        if not isinstance(scale, int) or isinstance(scale, bool) or scale < 1:
            raise ValueError("scale 必须是 >= 1 的整数")
        self.canvas = canvas
        self.assets = assets
        self.scale = scale
        self.text_layer = pygame.Surface(
            (canvas.get_width() * scale, canvas.get_height() * scale),
            pygame.SRCALPHA,
        )

    def begin_frame(self) -> None:
        """清空本帧文字层，由 App 在场景绘制前调用。"""
        self.text_layer.fill((0, 0, 0, 0))

    def clear(self, color: Color) -> None:
        self.canvas.fill(color)

    def draw_rect(self, color: Color, rect: RectLike, width: int = 0) -> None:
        """绘制矩形；width=0 为实心，正数为边框宽度。"""
        if not isinstance(width, int) or isinstance(width, bool) or width < 0:
            raise ValueError("width 必须是 >= 0 的整数")
        pygame.draw.rect(self.canvas, color, rect, width)

    def draw_text(
        self,
        text: str,
        position: Sequence[float],
        color: Color = "white",
        font_size: int = 8,
        anchor: str = "topleft",
        background: Color | None = None,
    ) -> pygame.Rect:
        """在文字层绘制抗锯齿文字，返回窗口像素坐标下的文字矩形。"""
        if self.assets is None:
            raise RuntimeError("draw_text() 需要构造 Renderer 时提供 AssetManager")
        if anchor not in TEXT_ANCHORS:
            raise ValueError(f"未知文字锚点: {anchor!r}")
        image = self.assets.font(font_size * self.scale).render(str(text), TEXT_ANTIALIAS, color)
        rect = image.get_rect()
        setattr(
            rect,
            anchor,
            (round(position[0] * self.scale), round(position[1] * self.scale)),
        )
        if background is not None:
            pygame.draw.rect(
                self.text_layer,
                background,
                rect.inflate(4 * self.scale, 2 * self.scale),
            )
        self.text_layer.blit(image, rect)
        return rect
