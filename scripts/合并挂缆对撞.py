#!/usr/bin/env python3
"""合并挂缆对撞：合并线程与挂缆线程并发对撞，跑完后父桥摘要不得漂。

合并提交与挂缆交错必须失败闭 —— 对拍证与父桥摘要同一事务落库，
挂缆侧要么看到整份合并结果、要么吃「合并对拍空」，绝不留半截绿。
"""
import os
import sys
import tempfile
import threading
from pathlib import Path

根 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(根 / "backend"))
os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="桥纽对撞-"))
os.environ.setdefault("预置目录", str(根 / "fixtures"))

from app import seed  # noqa: E402
from app.db import 连接  # noqa: E402
from app.modules import 桥哈希对拍, 桥纽栈  # noqa: E402

轮次 = 40
父桥 = 桥哈希对拍.预置父桥号


def 并线程(标: int, 错袋: list) -> None:
    for _ in range(轮次):
        c = 连接()
        try:
            桥哈希对拍.差分并桥(c, 父桥)
        except 桥纽栈.桥纽异常:
            pass  # 合并对拍空（差分已被别线程并走）：失败闭，正常
        except Exception as e:  # noqa: BLE001
            错袋.append(f"并{标}: {type(e).__name__} {e}")
        finally:
            c.close()


def 挂线程(标: int, 错袋: list) -> None:
    for _ in range(轮次):
        c = 连接()
        try:
            桥哈希对拍.挂子缆(c, 父桥)
        except 桥纽栈.桥纽异常:
            pass  # 合并对拍空 / 无对端可挂：失败闭，正常
        except Exception as e:  # noqa: BLE001
            错袋.append(f"挂{标}: {type(e).__name__} {e}")
        finally:
            c.close()


def 主() -> int:
    seed.初始化库()
    c = 连接()
    for _ in range(12):
        桥纽栈.演示成对(c)
    c.close()

    错袋: list = []
    线程 = []
    for i in range(3):
        线程.append(threading.Thread(target=并线程, args=(i, 错袋)))
        线程.append(threading.Thread(target=挂线程, args=(i, 错袋)))
    for t in 线程:
        t.start()
    for t in 线程:
        t.join()

    c = 连接()
    try:
        桥 = c.execute("SELECT * FROM 桥盘台 WHERE 桥号=?", (父桥,)).fetchone()
        期望 = (根 / "fixtures" / "br_hash_ok" / "期望摘要.txt").read_text(encoding="utf-8").strip()
        _, 问题 = 桥哈希对拍.核桥(c)
        子挂 = 桥哈希对拍.子挂读(c)
        ok = True
        if 桥["摘要"] != 期望:
            print(f"✗ 父桥摘要漂移: {桥['摘要']} != {期望}")
            ok = False
        if 问题:
            print(f"✗ 桥纽核问题: {问题}")
            ok = False
        if any(g["灯"] != "绿" for g in 子挂):
            print(f"✗ 红子挂: {[g['缆号'] for g in 子挂 if g['灯'] != '绿']}")
            ok = False
        if 错袋:
            print(f"✗ 线程异常: {错袋[:5]}")
            ok = False
        if ok:
            print(f"✓ 对撞收口：父桥摘要={桥['摘要'][:16]}… 子挂数={len(子挂)} 全绿，核对通过")
        return 0 if ok else 1
    finally:
        c.close()


if __name__ == "__main__":
    sys.exit(主())
