"""L2 计时器：一次性与周期计时（文档 10_04）。

用途与边界：
- 使用累计时间 elapsed；tick(dt) 返回本次完成的次数；
- 一次性计时完成后 ready() 保持为真，reset() 后重新计时；
- 周期计时保留余量，ready() 表示最近一次 tick 是否完成过周期。

可改默认变量：duration、repeat 由构造参数传入。
踩坑记录：暂无。
"""

from __future__ import annotations

import math


class Timer:
    """以秒为单位的可重置计时器。"""

    def __init__(self, duration: float, repeat: bool = False) -> None:
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("duration 必须是大于 0 的有限数值")
        self.duration = float(duration)
        self.repeat = repeat
        self.elapsed = 0.0
        self._ready = False

    @property
    def remaining(self) -> float:
        """距下一次完成的秒数。"""
        return max(self.duration - self.elapsed, 0.0)

    def ready(self) -> bool:
        return self._ready

    def reset(self) -> None:
        self.elapsed = 0.0
        self._ready = False

    def tick(self, dt: float) -> int:
        """推进 dt 秒并返回完成次数；一次性计时最多完成一次。"""
        if not math.isfinite(dt) or dt < 0:
            raise ValueError("dt 必须是 >= 0 的有限数值")
        self._ready = False

        if not self.repeat and self.elapsed >= self.duration:
            self._ready = True
            return 0

        self.elapsed += dt
        if self.repeat:
            completed = int(self.elapsed / self.duration)
            if completed:
                self.elapsed -= completed * self.duration
                self._ready = True
            return completed

        if self.elapsed >= self.duration:
            self.elapsed = self.duration
            self._ready = True
            return 1
        return 0
