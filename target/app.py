"""
主循环 run()：取图 -> 找靶框 -> 找激光 -> 算误差 -> 整形 -> 下发 -> 显示

误差链：dx = 靶框u - 激光u，dy = 激光v - 靶框v（像素）
        -> 角度 -> 反号 -> 限幅 -> 死区 -> 回像素 -> 整形四件套 -> P 帧
"""
import target.box as box_mod
import target.camera as camera
import target.config as cfg
import target.geom as geom
import target.laser as laser_mod
import target.link as link
import target.state as state
import target.util as util
import target.view as view


def run():
    print("=== K230 纯视觉：方框 + 激光 + 误差 ===")
    state.reset()
    sensor = camera.open_camera()
    state.last_ms = util.now_ms()

    while True:
        img = sensor.snapshot()

        auto = util.otsu_level(img)
        if (cfg.AUTO_LEVEL or state.lv_use_otsu) and (auto is not None):
            level = auto
        else:
            level = cfg.LEVEL

        box = box_mod.find_black_box(img, level)
        # 阈值回退：LEVEL 找不到就再用 Otsu 试一遍（找得到时零开销）
        if box is None and cfg.AUTO_LEVEL_FALLBACK and (auto is not None) \
           and (not state.lv_use_otsu):
            _lv2 = int(auto)
            if _lv2 != int(level):
                _keep_dbg = state.box_debug
                _keep_cands = state.box_cands
                box = box_mod.find_black_box(img, _lv2)
                if box is not None:
                    state.lv_use_otsu = True
                    level = _lv2
                    print("[box] LEVEL=%d 找不到，改用 Otsu=%d" % (cfg.LEVEL, _lv2))
                else:
                    state.box_debug = _keep_dbg
                    state.box_cands = _keep_cands
        state.frame_no += 1

        tu = box["u"] if box is not None else None
        tv = box["v"] if box is not None else None

        # ========== 激光参考点：锁定 / 平滑 / 重捕 ==========
        lz = None
        if cfg.LASER_MODE == "live":
            if (not cfg.LASER_FIXED_DOT) or (state.lz_anchor is None):
                # 冷启动 / 重捕：全画面找
                lz = laser_mod.find_laser(img, state.lx, state.ly, tu, tv)
                if lz is not None:
                    _nx = float(lz["u"])
                    _ny = float(lz["v"])
                    if state.lx is None:
                        state.lx, state.ly = _nx, _ny
                    else:
                        state.lx += cfg.LASER_SMOOTH * (_nx - state.lx)
                        state.ly += cfg.LASER_SMOOTH * (_ny - state.ly)
                    state.lost = 0

                    # 攒稳定样本，够了建锚点；散得太开就作废重攒
                    if cfg.LASER_FIXED_DOT:
                        state.acq_buf.append((state.lx, state.ly))
                        if len(state.acq_buf) > cfg.LASER_ANCHOR_N:
                            state.acq_buf.pop(0)
                        if len(state.acq_buf) >= cfg.LASER_ANCHOR_N:
                            mu = util.median([p[0] for p in state.acq_buf])
                            mv = util.median([p[1] for p in state.acq_buf])
                            spread = 0.0
                            for _p in state.acq_buf:
                                _d = abs(_p[0] - mu) + abs(_p[1] - mv)
                                if _d > spread:
                                    spread = _d
                            if spread <= cfg.LASER_ANCHOR_SPREAD:
                                state.lz_anchor = (mu, mv)
                                state.lx, state.ly = mu, mv
                                state.acq_buf = []
                                print("[lz] 锁定锚点 %d,%d (spread=%.1f)"
                                      % (int(mu), int(mv), spread))
                            else:
                                state.acq_buf = []
                else:
                    state.lost += 1
            else:
                # 已锁定：只在锚点附近找，选离锚点最近的
                lz = laser_mod.find_laser(img, state.lz_anchor[0], state.lz_anchor[1],
                                          None, None,
                                          state.lz_anchor[0], state.lz_anchor[1],
                                          cfg.LASER_LOCK_RADIUS)
                _ok = False
                if lz is not None:
                    _nx = float(lz["u"])
                    _ny = float(lz["v"])
                    _ax, _ay = state.lz_anchor
                    d_new = (_nx - _ax) ** 2 + (_ny - _ay) ** 2
                    d_old = (state.lx - _ax) ** 2 + (state.ly - _ay) ** 2
                    _jump = abs(_nx - state.lx) + abs(_ny - state.ly)
                    # 离锚点更近（纠偏），或帧间跳变不大（正常跟踪）
                    if (d_new <= d_old) or (_jump <= cfg.LASER_MAX_JUMP):
                        state.lx += cfg.LASER_SMOOTH * (_nx - state.lx)
                        state.ly += cfg.LASER_SMOOTH * (_ny - state.ly)
                        _ok = True

                if _ok:
                    state.lost = 0
                else:
                    state.lost += 1
                    if state.lost >= cfg.LASER_REACQ_FRAMES:
                        state.lz_relock += 1
                        print("[lz] 连续 %d 帧对不上，丢锚点(%d,%d)重新捕获"
                              % (state.lost, int(state.lz_anchor[0]),
                                 int(state.lz_anchor[1])))
                        state.lz_anchor = None
                        state.acq_buf = []
                        state.lost = 0
        else:
            # fixed 模式：参考点用常数，检测只留给 CAL 统计
            lz = laser_mod.find_laser(img)

        # 标定统计（只给屏幕 CAL 看）
        if lz is not None:
            state.cal_u.append(lz["u"])
            state.cal_v.append(lz["v"])
            if len(state.cal_u) > cfg.CALIB_N:
                state.cal_u.pop(0)
                state.cal_v.pop(0)

        if cfg.LASER_MODE == "live":
            if state.lx is not None:
                lu = int(state.lx)
                lv = int(state.ly)
                have_ref = True
            else:
                lu = lv = None
                have_ref = False
        else:
            lu, lv = cfg.LASER_U, cfg.LASER_V
            have_ref = True

        # ---- 画图 ----
        try:
            cx0, cy0 = geom.pt_draw(cfg.LOG_W // 2, cfg.LOG_H // 2)
            img.draw_cross(cx0, cy0, color=110, size=8)
        except Exception:
            pass

        if box is not None:
            view.draw_box_visible(img, box["rect"])
            try:
                if box.get("hrect") is not None:
                    img.draw_rectangle(box["hrect"], color=255, thickness=1)
            except Exception:
                pass
            try:
                img.draw_cross(box["px"], box["py"], color=200, size=6)
            except Exception:
                pass
        elif cfg.DEBUG_BOX:
            for (_cx, _cy, _cw, _ch, _cp) in state.box_cands:
                try:
                    img.draw_rectangle((_cx, _cy, _cw, _ch), color=110, thickness=1)
                except Exception:
                    pass

        if have_ref:
            rx, ry = geom.pt_draw(lu, lv)
            try:
                img.draw_circle(rx, ry, 8, color=255, thickness=2)
                img.draw_cross(rx, ry, color=255, size=6, thickness=1)
                if box is not None:
                    img.draw_line(rx, ry, box["px"], box["py"],
                                  color=255, thickness=2)
            except Exception:
                pass

        # 锚点 + 锁定圈
        if (cfg.LASER_MODE == "live") and (state.lz_anchor is not None):
            try:
                ax, ay = geom.pt_draw(state.lz_anchor[0], state.lz_anchor[1])
                img.draw_circle(ax, ay, cfg.LASER_LOCK_RADIUS, color=80, thickness=1)
                img.draw_cross(ax, ay, color=80, size=4, thickness=1)
            except Exception:
                pass

        # ---- 误差（像素）----
        dx = dy = None
        yaw_deg = pitch_deg = None

        if box is not None and have_ref:
            dx = box["u"] - lu
            dy = lv - box["v"]

            yaw_deg = dx * cfg.DEG_PER_PX_U
            pitch_deg = dy * cfg.DEG_PER_PX_V

            if cfg.SERIAL_INVERT_YAW:
                yaw_deg = -yaw_deg
            if cfg.SERIAL_INVERT_PITCH:
                pitch_deg = -pitch_deg

            if yaw_deg > cfg.SERIAL_MAX_DEG:
                yaw_deg = cfg.SERIAL_MAX_DEG
            if yaw_deg < -cfg.SERIAL_MAX_DEG:
                yaw_deg = -cfg.SERIAL_MAX_DEG
            if pitch_deg > cfg.SERIAL_MAX_DEG:
                pitch_deg = cfg.SERIAL_MAX_DEG
            if pitch_deg < -cfg.SERIAL_MAX_DEG:
                pitch_deg = -cfg.SERIAL_MAX_DEG

            if abs(yaw_deg) < cfg.SERIAL_DEADZONE_DEG:
                yaw_deg = 0.0
            if abs(pitch_deg) < cfg.SERIAL_DEADZONE_DEG:
                pitch_deg = 0.0

        # ---- 发 P 帧 ----
        tx = ty = 0
        if cfg.SERIAL_ENABLE:
            now_send = util.now_ms()
            if state.last_send_ms:
                dt_s = (now_send - state.last_send_ms) / 1000.0
                if (dt_s <= 0.0) or (dt_s > 0.2):
                    dt_s = 0.045
            else:
                dt_s = 0.045
            state.last_send_ms = now_send

            if dx is not None:
                raw_x = yaw_deg / cfg.DEG_PER_PX_U
                raw_y = pitch_deg / cfg.DEG_PER_PX_V
                sx_f = util.shape_err_px(raw_x)
                sy_f = util.shape_err_px(raw_y)

                if state.ex is None:
                    state.ex, state.ey = sx_f, sy_f
                else:
                    state.ex += cfg.SERIAL_ERR_ALPHA * (sx_f - state.ex)
                    state.ey += cfg.SERIAL_ERR_ALPHA * (sy_f - state.ey)

                state.ox = util.slew_px(state.ox, state.ex, dt_s)
                state.oy = util.slew_px(state.oy, state.ey, dt_s)

                tx = int(round(state.ox))
                ty = int(round(state.oy))
                link.uart_send("P,%d,%d,1" % (tx, ty) + chr(10))
            else:
                # 丢靶也要发，否则主控分不清"丢靶"和"断线"
                state.ex = state.ey = None
                state.ox = state.oy = 0.0
                link.uart_send("P,0,0,0" + chr(10))
            link.uart_drain()

        # ---- 文字 ----
        view.draw_text(img, 4, 4, "L=%d fps=%d" % (level, state.fps), 16)

        if box is not None:
            view.draw_text(img, 4, 24, "%s %dx%d h=%.2f"
                           % ("BOX?" if box.get("weak") else "BOX",
                              box["w"], box["h"], box.get("hratio", 0.0)), 16)
        else:
            _s = "BOX none"
            if cfg.DEBUG_BOX and state.box_debug:
                _t = sorted(state.box_debug, key=lambda q: -q[2])[0]
                _s += " %dx%d %s" % (_t[0], _t[1], _t[3])
            view.draw_text(img, 4, 24, _s, 16)

        if have_ref:
            view.draw_text(img, 4, 44, "LZ %d,%d" % (lu, lv), 16)
        else:
            view.draw_text(img, 4, 44, "LZ none", 16)

        if cfg.LASER_MODE == "live":
            if not cfg.LASER_FIXED_DOT:
                view.draw_text(img, 4, 164, "LK cont", 16)
            elif state.lz_anchor is None:
                view.draw_text(img, 4, 164, "LK ACQ %d/%d"
                               % (len(state.acq_buf), cfg.LASER_ANCHOR_N), 16)
            else:
                view.draw_text(img, 4, 164, "LK %d,%d"
                               % (int(state.lz_anchor[0]),
                                  int(state.lz_anchor[1])), 16)

        if dx is not None:
            view.draw_text(img, 4, 64, "dX=%+d dY=%+d" % (dx, dy), 16)
            view.draw_text(img, 4, 84, "Y%+.1f P%+.1f" % (yaw_deg, pitch_deg), 16)
            if cfg.SERIAL_ENABLE:
                view.draw_text(img, 4, 144, "OUT %+d,%+d" % (tx, ty), 16)
        else:
            view.draw_text(img, 4, 64, "dX=-- dY=--", 16)

        if len(state.cal_u) >= 5:
            view.draw_text(img, 4, 104, "CAL %.0f,%.0f"
                           % (util.median(state.cal_u), util.median(state.cal_v)), 16)

        if cfg.SERIAL_ENABLE:
            view.draw_text(img, 4, 124, "TX%d RX%d"
                           % (state.tx_frames, state.rx_bytes), 16)

        if state.disp is not None:
            try:
                state.disp.show_image(img)
            except Exception as e:
                print("[disp] show_image 失败:", e)
                state.disp = None

        # ---- 控制台 ----
        if (state.frame_no % 15) == 0:
            s = "fps=%d" % state.fps
            if box is not None:
                s += " | %s u=%d v=%d %dx%d h=%.2f" % (
                    "BOX?" if box.get("weak") else "BOX",
                    box["u"], box["v"], box["w"], box["h"],
                    box.get("hratio", 0.0))
            else:
                s += " | BOX none"
                if cfg.DEBUG_BOX and state.box_debug:
                    _d = sorted(state.box_debug, key=lambda t: -t[2])[:6]
                    s += " | cand:" + " ".join(
                        "%dx%d/p%d/%s" % (t[0], t[1], t[2], t[3]) for t in _d)
            if dx is not None:
                s += " | dX=%+d dY=%+d | Y%+.2f P%+.2f" % (dx, dy, yaw_deg, pitch_deg)
            else:
                s += " | no ref"
            if cfg.LASER_MODE == "live":
                if not cfg.LASER_FIXED_DOT:
                    s += " | LZ cont"
                elif state.lz_anchor is None:
                    s += " | LZ acq%d/%d" % (len(state.acq_buf), cfg.LASER_ANCHOR_N)
                else:
                    s += " | LZ lock(%d,%d) miss%d" % (
                        int(state.lz_anchor[0]), int(state.lz_anchor[1]), state.lost)
                if state.lz_relock:
                    s += " rl%d" % state.lz_relock
            if len(state.cal_u) >= 5:
                s += " | CAL=%.1f,%.1f n=%d" % (
                    util.median(state.cal_u), util.median(state.cal_v),
                    len(state.cal_u))
            if cfg.SERIAL_ENABLE:
                s += " | TX=%d RX=%d" % (state.tx_frames, state.rx_bytes)
                if dx is not None:
                    s += " | OUT=%+d,%+d (raw %+.0f,%+.0f)" % (
                        tx, ty,
                        yaw_deg / cfg.DEG_PER_PX_U, pitch_deg / cfg.DEG_PER_PX_V)
            print(s)

        now = util.now_ms()
        dt = now - state.last_ms
        if dt > 0:
            state.fps = int(1000 / dt)
        state.last_ms = now
