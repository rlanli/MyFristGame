"""L1 同步事件总线：按名称订阅、退订与通知（文档 10_02）。

用途与边界：
- 只处理进程内的即时通知，不是 pygame 事件队列，也不跨帧保存事件；
- emit 按注册顺序同步调用，监听器异常直接向上抛出；
- 不依赖 pygame、L2 或具体玩法。

可改默认变量：无。
踩坑记录：
- 现象：监听器在回调中退订可能影响本次后续分发。
  根因：直接遍历正在修改的列表。规避：emit 遍历注册列表的快照。
"""

from __future__ import annotations

from collections.abc import Callable

Listener = Callable[..., None]


class EventBus:
    """同名事件的同步发布订阅器。"""

    def __init__(self) -> None:
        self._listeners: dict[str, list[Listener]] = {}

    def on(self, name: str, fn: Listener) -> None:
        """注册监听器；同名重复注册同一函数不会重复触发。"""
        self._validate_name(name)
        if not callable(fn):
            raise TypeError("fn 必须可调用")
        listeners = self._listeners.setdefault(name, [])
        if fn not in listeners:
            listeners.append(fn)

    def off(self, name: str, fn: Listener) -> None:
        """退订监听器；名称或函数未注册时静默返回。"""
        self._validate_name(name)
        listeners = self._listeners.get(name)
        if not listeners:
            return
        if fn in listeners:
            listeners.remove(fn)
        if not listeners:
            del self._listeners[name]

    def emit(self, name: str, **kw: object) -> None:
        """同步通知监听器；使用快照，允许回调内安全 on / off。"""
        self._validate_name(name)
        for fn in tuple(self._listeners.get(name, ())):
            fn(**kw)

    @staticmethod
    def _validate_name(name: str) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("事件名必须是非空字符串")
