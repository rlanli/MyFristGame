"""L1 输入翻译：键盘与鼠标 → Intent（文档 10_02）。

用途与边界：
- 持续移动由 pygame.key.get_pressed 读取；离散键盘与鼠标事件由 handle_event 收集；
- read_intent 返回后清空动作和点击队列，持续移动与指针位置继续保留；
- 动作名由调用方配置，本模块不认识魔方或任何具体玩法；
- point_mapper 由上层提供，用于把窗口坐标转换成逻辑画布坐标。

可改默认变量：action_keys / shift_action_keys 为键名到动作名的映射。
踩坑记录：
- 现象：长按 KEYDOWN 的系统重复事件导致动作一按执行多次。
  根因：把 auto-repeat 当成新按键。规避：忽略 event.repeat 为真的事件。
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

import pygame

DEFAULT_ACTION_KEYS = {"space": "attack"}
PointMapper = Callable[[Sequence[float]], Sequence[float]]


@dataclass(frozen=True)
class Intent:
    """一个逻辑步的输入意图；新增字段带默认值，保持既有构造方式。"""

    move: pygame.Vector2
    attack: bool
    actions: tuple[str, ...]
    pointer: pygame.Vector2 | None = None
    clicks: tuple[pygame.Vector2, ...] = ()


class Input:
    """把持续移动键、离散按键和鼠标输入翻译成统一意图。"""

    def __init__(
        self,
        action_keys: Mapping[str, str] | None = None,
        shift_action_keys: Mapping[str, str] | None = None,
        pressed_keys: Callable[[], Sequence[bool]] | None = None,
    ) -> None:
        self._action_keys = self._compile(DEFAULT_ACTION_KEYS if action_keys is None else action_keys)
        self._shift_action_keys = self._compile({} if shift_action_keys is None else shift_action_keys)
        self._pressed_keys = pressed_keys or pygame.key.get_pressed
        self._actions: list[str] = []
        self._pointer: pygame.Vector2 | None = None
        self._clicks: list[pygame.Vector2] = []

    def handle_event(self, event: pygame.event.Event, point_mapper: PointMapper | None = None) -> None:
        """收集键盘动作、指针移动和鼠标左键点击。"""
        if event.type == pygame.MOUSEMOTION:
            self._pointer = self._map_point(event.pos, point_mapper)
            return
        if event.type == pygame.MOUSEBUTTONDOWN:
            point = self._map_point(event.pos, point_mapper)
            self._pointer = point
            if event.button == 1:
                self._clicks.append(point)
            return
        if event.type != pygame.KEYDOWN or getattr(event, "repeat", False):
            return
        use_shift = bool(getattr(event, "mod", 0) & pygame.KMOD_SHIFT)
        if use_shift and event.key in self._shift_action_keys:
            action = self._shift_action_keys[event.key]
        else:
            action = self._action_keys.get(event.key)
        if action is not None:
            self._actions.append(action)

    def read_intent(self) -> Intent:
        """读取当前输入，然后清空离散动作和点击队列。"""
        keys = self._pressed_keys()
        left = keys[pygame.K_a] or keys[pygame.K_LEFT]
        right = keys[pygame.K_d] or keys[pygame.K_RIGHT]
        up = keys[pygame.K_w] or keys[pygame.K_UP]
        down = keys[pygame.K_s] or keys[pygame.K_DOWN]
        move = pygame.Vector2(int(bool(right)) - int(bool(left)), int(bool(down)) - int(bool(up)))
        actions = tuple(self._actions)
        clicks = tuple(self._clicks)
        self._actions.clear()
        self._clicks.clear()
        pointer = pygame.Vector2(self._pointer) if self._pointer is not None else None
        return Intent(
            move=move,
            attack="attack" in actions,
            actions=actions,
            pointer=pointer,
            clicks=clicks,
        )

    @staticmethod
    def _map_point(position: Sequence[float], mapper: PointMapper | None) -> pygame.Vector2:
        return pygame.Vector2(mapper(position) if mapper is not None else position)

    @staticmethod
    def _compile(bindings: Mapping[str, str]) -> dict[int, str]:
        compiled: dict[int, str] = {}
        for key_name, action in bindings.items():
            if not isinstance(action, str) or not action:
                raise ValueError("动作名必须是非空字符串")
            compiled[pygame.key.key_code(key_name)] = action
        return compiled
