"""L1 资源管理：图片、字体、音效加载与缓存（文档 10_02）。

用途与边界：
- 根目录下固定使用 images / fonts / sounds 三类子目录；
- 图片统一 convert_alpha，因此 image() 前必须创建显示窗口；
- 相同资源键返回同一个对象，调用方不要原地修改共享图片；
- 不负责动画切帧或资源文件生成。

可改默认变量：默认根目录来自 game.config.ASSETS_DIR，可用 root 参数覆盖。
踩坑记录：
- 现象：无显示窗口时图片 convert_alpha 失败。
  根因：像素格式依赖显示表面。规避：明确要求先 set_mode，无窗口测试用 dummy 驱动。
"""

from __future__ import annotations

from pathlib import Path

import pygame

from game.config import ASSETS_DIR


class AssetManager:
    """按相对路径加载并缓存图片、字体与音效。"""

    def __init__(self, root: Path | str = ASSETS_DIR) -> None:
        self.root = Path(root)
        self._images: dict[Path, pygame.Surface] = {}
        self._fonts: dict[tuple[Path | None, int], pygame.font.Font] = {}
        self._sounds: dict[Path, pygame.mixer.Sound] = {}

    def image(self, name: str) -> pygame.Surface:
        """加载 images/name 并 convert_alpha；重复调用返回同一 Surface。"""
        path = self._resolve("images", name)
        if path not in self._images:
            if pygame.display.get_surface() is None:
                raise RuntimeError("image() 前必须先调用 pygame.display.set_mode(...)")
            self._images[path] = pygame.image.load(str(path)).convert_alpha()
        return self._images[path]

    def font(self, size: int, name: str | None = None) -> pygame.font.Font:
        """加载 fonts/name；name 为 None 时使用 pygame 默认字体。"""
        if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
            raise ValueError("size 必须是正整数")
        path = self._resolve("fonts", name) if name is not None else None
        key = (path, size)
        if key not in self._fonts:
            if not pygame.font.get_init():
                raise RuntimeError("font() 前必须先初始化 pygame.font")
            self._fonts[key] = pygame.font.Font(str(path) if path else None, size)
        return self._fonts[key]

    def sound(self, name: str) -> pygame.mixer.Sound:
        """加载 sounds/name；调用前必须初始化 pygame.mixer。"""
        path = self._resolve("sounds", name)
        if path not in self._sounds:
            if pygame.mixer.get_init() is None:
                raise RuntimeError("sound() 前必须先初始化 pygame.mixer")
            self._sounds[path] = pygame.mixer.Sound(str(path))
        return self._sounds[path]

    def _resolve(self, category: str, name: str) -> Path:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("资源名必须是非空相对路径")
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("资源名禁止绝对路径或 .. 越界")
        category_root = (self.root / category).resolve()
        path = (category_root / relative).resolve()
        if path != category_root and category_root not in path.parents:
            raise ValueError("资源路径不能离开对应资源目录")
        if not path.is_file():
            raise FileNotFoundError(path)
        return path
