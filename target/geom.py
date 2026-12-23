"""坐标变换：传感器坐标 <-> 逻辑坐标（不转图，只转坐标）"""
import target.config as cfg


def to_logical(x, y):
    if cfg.ROT_DEG == 90:
        return y, (cfg.CAM_W - 1) - x
    if cfg.ROT_DEG == 270:
        return (cfg.CAM_H - 1) - y, x
    return x, y


def pt_draw(u, v):
    """逻辑 -> 传感器（画图用）"""
    if cfg.ROT_DEG == 90:
        return (cfg.CAM_W - 1) - v, u
    if cfg.ROT_DEG == 270:
        return v, (cfg.CAM_H - 1) - u
    return u, v
