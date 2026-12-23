"""
激光点识别：亮、小、圆；锁定后只在锚点附近找

选点规则（别改回"离靶框最近"，那会把参考点拖走）：
    锁定中 -> 离锚点最近
    冷启动 -> 离靶框中心最近
    没靶   -> 离画面中心最近
"""
import target.config as cfg
import target.geom as geom


def _laser_blobs(img, th, roi):
    """roi 是传感器坐标，None = 全画面"""
    kw = {"area_threshold": cfg.LASER_MIN_AREA,
          "pixels_threshold": cfg.LASER_MIN_AREA,
          "merge": False,          # 激光点很小，merge 会把它并进旁边亮块
          "margin": 0}
    if roi is not None:
        kw["roi"] = roi
    try:
        return img.find_blobs([(th, 255)], **kw)
    except Exception:
        return []


def find_laser(img, ref_u=None, ref_v=None, fb_u=None, fb_v=None,
               cx=None, cy=None, radius=None):
    """
    返回 {"u","v","px","py","area","th"} 或 None。
    cx/cy/radius：逻辑坐标的搜索圆，给了就只在圈里找。
    """
    roi = None
    if (cx is not None) and (cy is not None) and (radius is not None) and (radius > 2):
        sx, sy = geom.pt_draw(cx, cy)
        x0 = int(round(sx - radius))
        y0 = int(round(sy - radius))
        x1 = int(round(sx + radius))
        y1 = int(round(sy + radius))
        if x0 < 0:
            x0 = 0
        if y0 < 0:
            y0 = 0
        if x1 > cfg.CAM_W:
            x1 = cfg.CAM_W
        if y1 > cfg.CAM_H:
            y1 = cfg.CAM_H
        if (x1 - x0) < 4 or (y1 - y0) < 4:
            return None
        roi = (x0, y0, x1 - x0, y1 - y0)

    # 先用严格阈值，挑不到再退回 LASER_MIN
    cands = []
    for th in (cfg.LASER_MIN_STRICT, cfg.LASER_MIN):
        cands = []
        for b in _laser_blobs(img, th, roi):
            px = b.pixels()
            if px < cfg.LASER_MIN_AREA or px > cfg.LASER_MAX_AREA:
                continue
            w = b.w()
            h = b.h()
            if w <= 0 or h <= 0:
                continue
            ar = float(w) / float(h)
            if ar < cfg.LASER_ASPECT_MIN or ar > cfg.LASER_ASPECT_MAX:
                continue

            u, v = geom.to_logical(b.cx(), b.cy())
            if (cx is not None) and (radius is not None):
                if ((u - cx) ** 2 + (v - cy) ** 2) > (radius * radius):
                    continue
            cands.append({"u": u, "v": v, "px": b.cx(), "py": b.cy(),
                          "area": px, "th": th})
        if cands:
            break
    if not cands:
        return None

    if ref_u is not None:
        cu, cv = ref_u, ref_v
    elif fb_u is not None:
        cu, cv = fb_u, fb_v
    else:
        cu, cv = cfg.LOG_W * 0.5, cfg.LOG_H * 0.5

    best = cands[0]
    bd = (best["u"] - cu) ** 2 + (best["v"] - cv) ** 2
    for c in cands[1:]:
        d = (c["u"] - cu) ** 2 + (c["v"] - cv) ** 2
        if d < bd:
            bd = d
            best = c
    return best
