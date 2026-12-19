"""二阶魔方内核无头测试（文档 95_04 第 7 节验证标准）。

用途与边界：只测转换公式与 CubeModel 行为，不 import pygame，可在无窗口环境运行。
运行：在工程根目录执行 `.\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v`

可改默认变量：无。
踩坑记录：暂无。
"""

import random
import sys
import unittest
from pathlib import Path

# 允许从任意工作目录执行：把工程根目录加入 import 路径
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from collections import Counter

from cube.config import CORNER_COUNT, ORIENT_COUNT, SCRAMBLE_STEPS
from cube.model import CubeModel, CubeState, apply_move
from cube.moves import ALL_MOVES, MOVES


class TestCubeModel(unittest.TestCase):
    def test_solved_state(self):
        state = CubeState.solved()
        self.assertTrue(state.is_solved())
        self.assertEqual(state.perm, (0, 1, 2, 3, 4, 5, 6, 7))
        self.assertEqual(state.orient, (0,) * CORNER_COUNT)

    def test_doc_example_r_from_solved(self):
        """95_04 5.1：R 从还原态。"""
        state = apply_move(CubeState.solved(), "R")
        self.assertEqual(state.perm, (4, 1, 2, 0, 7, 5, 6, 3))
        self.assertEqual(state.orient, (2, 0, 0, 1, 1, 0, 0, 2))

    def test_doc_example_u_then_r(self):
        """95_04 5.3：U 后接 R 从还原态。"""
        state = apply_move(CubeState.solved(), "U")
        self.assertEqual(state.perm, (3, 0, 1, 2, 4, 5, 6, 7))
        self.assertEqual(state.orient, (0,) * CORNER_COUNT)
        state = apply_move(state, "R")
        self.assertEqual(state.perm, (4, 0, 1, 3, 7, 5, 6, 2))
        self.assertEqual(state.orient, (2, 0, 0, 1, 1, 0, 0, 2))

    def test_corner0_four_r(self):
        """95_04 5.2：角块 0 连转 4 次 R 回到起始状态。"""
        state = CubeState.solved()
        expected_positions = [0, 3, 7, 4, 0]
        expected_orients = [0, 1, 0, 1, 0]
        for i in range(4):
            state = apply_move(state, "R")
            self.assertEqual(state.perm.index(0), expected_positions[i + 1])
            self.assertEqual(state.orient[expected_positions[i + 1]], expected_orients[i + 1])
        self.assertTrue(state.is_solved())

    def test_four_turns_identity(self):
        """每种动作连转 4 次复原。"""
        for move in ALL_MOVES:
            with self.subTest(move=move):
                state = CubeState.solved()
                for _ in range(4):
                    state = apply_move(state, move)
                self.assertTrue(state.is_solved())

    def test_inverse_cancel(self):
        """X 后接 X' 与 X' 后接 X 均回原状态。"""
        for move in ("U", "D", "R", "L", "F", "B"):
            inv = move + "'"
            for first, second in ((move, inv), (inv, move)):
                with self.subTest(first=first, second=second):
                    state = apply_move(CubeState.solved(), first)
                    state = apply_move(state, second)
                    self.assertTrue(state.is_solved())

    def test_state_invariants(self):
        """任意动作后 perm 仍为排列、orient 在值域内、每色恒 4 张。"""
        for move in ALL_MOVES:
            with self.subTest(move=move):
                state = apply_move(CubeState.solved(), move)
                self.assertEqual(sorted(state.perm), list(range(CORNER_COUNT)))
                self.assertTrue(all(0 <= o < ORIENT_COUNT for o in state.orient))
                counts = Counter(
                    color for colors in state.sticker_colors().values() for color in colors
                )
                self.assertEqual(len(counts), 6)
                for color, count in counts.items():
                    self.assertEqual(count, 4, f"{color} 应恒为 4 张")

    def test_scramble_no_consecutive_same_face(self):
        """打乱返回 SCRAMBLE_STEPS 步，且不连续转同一面，不计步数、不写历史。"""
        model = CubeModel()
        seq = model.scramble(rng=random.Random(42))
        self.assertEqual(len(seq), SCRAMBLE_STEPS)
        self.assertEqual(model.move_count, 0)
        self.assertEqual(model.history, [])
        for i in range(1, len(seq)):
            self.assertNotEqual(seq[i][0], seq[i - 1][0])
        self.assertFalse(model.is_solved())

    def test_undo_returns_to_solved(self):
        """打乱后逐次撤销可回到还原态。"""
        model = CubeModel()
        seq = ["R", "U", "F'", "L", "B", "D'"]
        for move in seq:
            model.apply_move(move)
        self.assertEqual(model.move_count, len(seq))
        self.assertFalse(model.is_solved())
        for _ in range(len(seq)):
            self.assertTrue(model.undo())
        self.assertFalse(model.undo())  # 空历史返回 False
        self.assertEqual(model.move_count, 0)
        self.assertTrue(model.is_solved())

    def test_invalid_move(self):
        with self.assertRaises(ValueError):
            apply_move(CubeState.solved(), "X")

    def test_state_validation(self):
        with self.assertRaises(ValueError):
            CubeState((0,) * CORNER_COUNT, (0,) * CORNER_COUNT)  # 非排列
        with self.assertRaises(ValueError):
            CubeState(tuple(range(CORNER_COUNT)), (3,) * CORNER_COUNT)  # 朝向越界
        with self.assertRaises(ValueError):
            CubeState((0, 1, 2), (0, 0, 0))  # 长度不符

    def test_snapshot_restore(self):
        model = CubeModel()
        model.apply_move("R")
        model.apply_move("U'")
        snap = model.snapshot()
        other = CubeModel()
        other.restore(snap)
        self.assertEqual(other.state, model.state)
        self.assertEqual(other.move_count, model.move_count)
        self.assertEqual(other.history, model.history)


if __name__ == "__main__":
    unittest.main()