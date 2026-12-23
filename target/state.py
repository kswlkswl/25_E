"""
运行时状态：原版的模块级全局变量集中在这里

MicroPython 里 global 只管本模块，跨文件共享只能走模块属性：
    state.lx = 100
所以统一 state.xxx 读写，避免 global 落空导致 NameError。
"""

# ---- 显示 ----
disp = None            # 原 _DISP
can_text = True        # 原 _CAN_TEXT

# ---- 串口 ----
uart = None            # 原 _uart
tx_frames = 0          # 原 _tx_frames
rx_bytes = 0           # 原 _rx_bytes

# ---- 方框诊断 ----
box_debug = []         # 原 _box_debug
box_cands = []         # 原 _box_cands
lv_use_otsu = False    # 原 _lv_use_otsu

# ---- 激光参考点 ----
lx = None              # 原 _lx（平滑后的 u）
ly = None              # 原 _ly（平滑后的 v）
lost = 0               # 原 _lost
lz_anchor = None       # 原 _lz_anchor
acq_buf = []           # 原 _acq_buf
lz_relock = 0          # 原 _lz_relock

# ---- 误差整形 ----
ex = None              # 原 _ex
ey = None              # 原 _ey
ox = 0.0               # 原 _ox
oy = 0.0               # 原 _oy
last_send_ms = 0       # 原 _last_send_ms

# ---- 帧计数 ----
fps = 0
frame_no = 0
last_ms = 0
cal_u = []
cal_v = []


def reset():
    """恢复初值（重复调用 run() 时用）"""
    global disp, can_text, uart, tx_frames, rx_bytes
    global box_debug, box_cands, lv_use_otsu
    global lx, ly, lost, lz_anchor, acq_buf, lz_relock
    global ex, ey, ox, oy, last_send_ms
    global fps, frame_no, last_ms, cal_u, cal_v

    disp = None
    can_text = True
    uart = None
    tx_frames = 0
    rx_bytes = 0
    box_debug = []
    box_cands = []
    lv_use_otsu = False
    lx = None
    ly = None
    lost = 0
    lz_anchor = None
    acq_buf = []
    lz_relock = 0
    ex = None
    ey = None
    ox = 0.0
    oy = 0.0
    last_send_ms = 0
    fps = 0
    frame_no = 0
    last_ms = 0
    cal_u = []
    cal_v = []
