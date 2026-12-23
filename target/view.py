"""显示：初始化 / 写字 / 画框"""
from media.display import *

import target.state as state


def init_display(w, h):
    Display.init(Display.ST7701, width=w, height=h, fps=30)
    print("[disp] Display.init(%dx%d) 成功" % (w, h))
    return Display


def draw_text(img, x, y, s, size=16):
    """文字算子各固件名字不同，第一次全部失败就永久关掉，不再每帧重试"""
    if not state.can_text:
        return
    try:
        img.draw_string_advanced(x, y, size, s, color=255, scale=1)
        return
    except Exception:
        pass
    try:
        img.draw_string(x, y, s, color=255, scale=1)
        return
    except Exception as e:
        state.can_text = False
        print("[disp] 文字不可用:", e)


def draw_box_visible(img, rect):
    """黑白夹心：亮背景暗背景都看得见"""
    x, y, w, h = rect
    try:
        img.draw_rectangle((x - 2, y - 2, w + 4, h + 4), color=0, thickness=2)
        img.draw_rectangle(rect, color=255, thickness=2)
    except Exception:
        pass
