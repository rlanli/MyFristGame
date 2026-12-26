"""MyFristGame 入口：注入魔方键位并启动 N 阶魔方 2D 展开图（默认二阶）。

运行流程见 doc/20_玩法/20_01_二阶魔方展开图设计说明.md。
"""

from game.app import App
from game.core.input import Input
from game.scenes.cube_net import CUBE_ACTION_KEYS, CUBE_SHIFT_ACTION_KEYS, CubeNetScene


def main() -> None:
    app = App()
    app.input = Input(
        action_keys=CUBE_ACTION_KEYS,
        shift_action_keys=CUBE_SHIFT_ACTION_KEYS,
    )
    app.scenes.change(CubeNetScene(app))
    app.run()


if __name__ == "__main__":
    main()
