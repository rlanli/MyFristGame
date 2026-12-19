"""像素风起步示例：MyFristGame 当前唯一已实现的入口。

用途与边界：
- 只验证「小画布绘制 → 整数倍放大 → 按 dt 移动」这条最小链路；
- 不含场景管理、实体组件、资源与数据表，这些属于规划，见 doc/00_总览/00_01_软件架构与分层.md。

可改默认变量（集中在本文件顶部，改这里即可）：
- LOGICAL_W / LOGICAL_H：逻辑画布宽高（像素），当前 320 / 180
- SCALE：窗口相对逻辑画布的整数放大倍数，当前 4
- FPS_CAP：主循环帧率上限，当前 60
- PLAYER_SPEED：玩家移动速度（像素/秒），当前 90
- PLAYER_SIZE：玩家方块边长（像素），当前 16

踩坑记录：暂无。
"""

import sys

import pygame

# ---- 可改默认变量 ----
LOGICAL_W, LOGICAL_H = 320, 180
SCALE = 4
FPS_CAP = 60
PLAYER_SPEED = 90  # 像素 / 秒
PLAYER_SIZE = 16

pygame.init()
window = pygame.display.set_mode((LOGICAL_W * SCALE, LOGICAL_H * SCALE))
canvas = pygame.Surface((LOGICAL_W, LOGICAL_H)).convert()
pygame.display.set_caption("Pixel Starter")
clock = pygame.time.Clock()

player = pygame.Rect(150, 80, PLAYER_SIZE, PLAYER_SIZE)


def main() -> None:
    while True:
        dt = clock.tick(FPS_CAP) / 1000  # 秒
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        keys = pygame.key.get_pressed()
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            player.x -= PLAYER_SPEED * dt
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            player.x += PLAYER_SPEED * dt
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            player.y -= PLAYER_SPEED * dt
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            player.y += PLAYER_SPEED * dt
        player.clamp_ip(canvas.get_rect())  # 限制在画布内

        canvas.fill((30, 40, 60))
        pygame.draw.rect(canvas, (240, 200, 60), player)

        pygame.transform.scale(canvas, window.get_size(), window)
        pygame.display.flip()


if __name__ == "__main__":
    main()