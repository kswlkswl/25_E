"""
靶框识别：灰度分割 -> 五道几何筛选 -> 空心校验 -> 中心

CanMV 没有 findContours / minAreaRect，用 find_blobs 等价实现。
"""
import target.config as cfg
import target.geom as geom
import target.state as state


def find_hole(img, bx, by, bw, bh, level):
    """
    在外框内找亮的内框（靶纸白底）。返回 (cx,cy,pixels,rect) 或 None。
    阈值取"黑阈值 + OFFSET"，曝光一变不会误判成"没洞"。
    """
    ix = bx + cfg.HOLE_INSET
    iy = by + cfg.HOLE_INSET
    iw = bw - 2 * cfg.HOLE_INSET
    ih = bh - 2 * cfg.HOLE_INSET

    if (iw < 6) or (ih < 6):
        return None

    area = float(bw * bh)

    ths = []
    for off in (cfg.HOLE_MIN_OFFSET, cfg.HOLE_MIN_OFFSET // 2, 0):
        th = int(level) + off
        if th < cfg.HOLE_MIN_FLOOR:
            th = cfg.HOLE_MIN_FLOOR
        if th > cfg.HOLE_MIN_CAP:
            th = cfg.HOLE_MIN_CAP
        if th not in ths:
            ths.append(th)

    for th in ths:
        try:
            blobs = img.find_blobs([(th, 255)],
                                   roi=(ix, iy, iw, ih),
                                   area_threshold=30,
                                   pixels_threshold=30,
                                   merge=True,
                                   margin=4)
        except Exception:
            return None
        if not blobs:
            continue

        best = None
        for hb in blobs:
            if best is None or hb.pixels() > best.pixels():
                best = hb

        # 只切出碎块：阈值还太高，降一档再试
        if (best.pixels() / area) < cfg.HOLE_AREA_MIN:
            continue

        return (best.cx(), best.cy(), best.pixels(), best.rect())

    return None


def find_black_box(img, level):
    """返回 dict 或 None；淘汰原因记在 state.box_debug"""
    blobs = img.find_blobs([(0, level)],
                           area_threshold=cfg.MIN_AREA,
                           pixels_threshold=cfg.MIN_PIXELS,
                           merge=True,
                           margin=cfg.MERGE_MARGIN,
                           x_stride=cfg.X_STRIDE,
                           y_stride=cfg.Y_STRIDE)
    if not blobs:
        return None

    state.box_debug = []

    cands = []
    for b in blobs:
        w = b.w()
        h = b.h()
        px = b.pixels()

        if w < cfg.MIN_SIDE or h < cfg.MIN_SIDE:
            state.box_debug.append((w, h, px, "side"))
            continue

        area = w * h
        if area < cfg.MIN_AREA or area > cfg.MAX_AREA:
            state.box_debug.append((w, h, px, "area"))
            continue

        bx = b.x()
        by = b.y()
        if (bx <= cfg.EDGE_MARGIN) or (by <= cfg.EDGE_MARGIN) or \
           ((bx + w) >= (cfg.CAM_W - cfg.EDGE_MARGIN)) or \
           ((by + h) >= (cfg.CAM_H - cfg.EDGE_MARGIN)):
            state.box_debug.append((w, h, px, "edge"))
            continue

        long_s = w if w > h else h
        short_s = h if w > h else w
        if short_s <= 0:
            state.box_debug.append((w, h, px, "zero"))
            continue
        if long_s / float(short_s) > cfg.ASPECT_MAX:
            state.box_debug.append((w, h, px,
                                    "aspect%.2f" % (long_s / float(short_s))))
            continue

        fill = px / float(area)
        if fill < cfg.FILL_MIN or fill > cfg.FILL_MAX:
            state.box_debug.append((w, h, px, "fill%.2f" % fill))
            continue

        cands.append((area, b, w, h, px, fill))

    if not cands:
        return None

    cands.sort(key=lambda t: -t[0])

    for (area, b, w, h, px, fill) in cands:
        bx = b.x()
        by = b.y()

        hole = find_hole(img, bx, by, w, h, level)
        if hole is None:
            state.box_debug.append((w, h, px, "nohole"))
            continue

        hcx, hcy, hpx, hrect = hole

        hratio = hpx / float(area)
        if (hratio < cfg.HOLE_AREA_MIN) or (hratio > cfg.HOLE_AREA_MAX):
            state.box_debug.append((w, h, px, "hr%.2f" % hratio))
            continue

        ox = bx + w * 0.5
        oy = by + h * 0.5
        if (abs(hcx - ox) / float(w) > cfg.HOLE_CENTER_TOL) or \
           (abs(hcy - oy) / float(h) > cfg.HOLE_CENTER_TOL):
            state.box_debug.append((w, h, px, "hoff"))
            continue

        u, v = geom.to_logical(b.cx(), b.cy())
        return {"u": u, "v": v,
                "px": b.cx(), "py": b.cy(),
                "w": w, "h": h, "area": area, "fill": fill,
                "hratio": hratio,
                "hrect": hrect,
                "rect": b.rect()}

    return None
