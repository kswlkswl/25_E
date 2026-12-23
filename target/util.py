"""小工具：时钟 / Otsu / 中位数 / 误差整形（纯函数，无状态）"""
import time

import target.config as cfg


def now_ms():
    try:
        return time.ticks_ms()
    except AttributeError:
        pass
    try:
        return int(time.time() * 1000)
    except Exception:
        return 0


def otsu_level(img):
    """整幅 Otsu 阈值；固件不支持就返回 None"""
    try:
        return img.get_histogram().get_threshold().value()
    except Exception:
        return None


def median(vals):
    if not vals:
        return None
    s = sorted(vals)
    n = len(s)
    if n % 2:
        return s[n // 2]
    return (s[n // 2 - 1] + s[n // 2]) / 2.0


def shape_err_px(v):
    """死区 -> 软限幅 -> 硬限幅（死区处减去门限，输出连续无台阶）"""
    a = abs(v)
    if a <= cfg.SERIAL_DEADZONE_PX:
        return 0.0
    a -= cfg.SERIAL_DEADZONE_PX
    if a > cfg.SERIAL_SOFT_KNEE_PX:
        a = cfg.SERIAL_SOFT_KNEE_PX + (a - cfg.SERIAL_SOFT_KNEE_PX) * cfg.SERIAL_SOFT_GAIN
    if a > cfg.SERIAL_MAX_PX:
        a = cfg.SERIAL_MAX_PX
    return a if v > 0 else -a


def slew_px(prev, target, dt_s):
    """限速：一帧内最多动 SLEW*dt 像素"""
    step = cfg.SERIAL_SLEW_PX_S * dt_s
    if target > prev + step:
        return prev + step
    if target < prev - step:
        return prev - step
    return target
