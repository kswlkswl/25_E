"""
target —— K230 单目视觉工程（方框 + 激光 + 误差）

对外只有一个入口：
    from target import run
    run()
"""


def run():
    """惰性导入 app，避免包初始化期间循环 import"""
    from target.app import run as _run
    return _run()
