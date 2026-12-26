"""L1 JSON 存档：运行态 dict 与槽位文件互转（文档 10_02）。

用途与边界：
- 只负责 JSON 读写、槽位校验和顶层 version 校验；
- 不决定玩法字段，也不负责版本间的字段迁移；
- 不使用 pickle；保存时先写临时文件，再原子替换正式文件。

可改默认变量：默认目录来自 game.config.SAVE_DIR，可用 root 参数覆盖。
踩坑记录：暂无。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from game.config import SAVE_DIR

_SLOT_PATTERN = re.compile(r"[A-Za-z0-9_-]+")


def save(state: dict[str, Any], slot: str, *, root: Path | str = SAVE_DIR) -> Path:
    """把可 JSON 序列化的运行态写入 ``<root>/<slot>.json``。"""
    _validate_state(state)
    path = _slot_path(slot, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(path.name + ".tmp")
    try:
        with temp_path.open("w", encoding="utf-8", newline="\n") as file:
            json.dump(state, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.write("\n")
        temp_path.replace(path)
    finally:
        if temp_path.exists():
            temp_path.unlink()
    return path


def load(slot: str, *, root: Path | str = SAVE_DIR) -> dict[str, Any]:
    """读取槽位 JSON；缺文件、坏 JSON 或结构非法时抛出对应异常。"""
    path = _slot_path(slot, root)
    with path.open("r", encoding="utf-8") as file:
        state = json.load(file)
    _validate_state(state)
    return state


def _slot_path(slot: str, root: Path | str) -> Path:
    if not isinstance(slot, str) or _SLOT_PATTERN.fullmatch(slot) is None:
        raise ValueError("slot 只允许英文字母、数字、下划线和连字符")
    return Path(root) / f"{slot}.json"


def _validate_state(state: object) -> None:
    if not isinstance(state, dict):
        raise ValueError("存档顶层必须是 dict")
    version = state.get("version")
    if not isinstance(version, int) or isinstance(version, bool):
        raise ValueError("存档顶层必须含整数 version")
