"""可调参数：全工程唯一的调参入口（数值与原版一致）"""
import math

# ---- 相机 ----
CAM_W = 800
CAM_H = 480
ROT_DEG = 90          # 90=逆时针 270=顺时针 0=不转
LOG_W = CAM_H         # 逻辑画面：只转坐标，不转图
LOG_H = CAM_W

# ---- 方框：灰度阈值分割 ----
LEVEL = 80            # 低于它算黑
AUTO_LEVEL = False
AUTO_LEVEL_FALLBACK = False    # 找不到时用 Otsu 再试一次
MIN_AREA = 1500
MAX_AREA_FRAC = 0.40
MAX_AREA = int(CAM_W * CAM_H * MAX_AREA_FRAC)
MIN_SIDE = 30
EDGE_MARGIN = 3       # 贴边的不认
MIN_PIXELS = 300      # 黑像素下限（空心框像素很少）
ASPECT_MAX = 2.5
FILL_MIN = 0.02
FILL_MAX = 0.90
MERGE_MARGIN = 25     # 边断成几段时靠它并回整体
X_STRIDE = 1
Y_STRIDE = 1
DEBUG_BOX = True      # 控制台打印候选淘汰原因

# ---- 空心校验 ----
HOLE_MIN_OFFSET = 15  # 内框阈值 = 黑阈值 + 它
HOLE_MIN_FLOOR = 82
HOLE_MIN_CAP = 200
HOLE_AREA_MIN = 0.20
HOLE_AREA_MAX = 0.95
HOLE_CENTER_TOL = 0.28
HOLE_INSET = 2
BOX_ALLOW_NO_HOLE = True       # 没洞也认，屏幕打 BOX?
BOX_WEAK_FILL_MIN = 0.08
BOX_WEAK_FILL_MAX = 0.55

# ---- 激光 ----
LASER_MIN = 210
LASER_MIN_AREA = 3
LASER_MAX_AREA = 500
LASER_ASPECT_MIN = 0.35
LASER_ASPECT_MAX = 3.0
LASER_MODE = "live"   # live 每帧检测 / fixed 用标定常数
LASER_U = 197         # fixed 模式标定值
LASER_V = 291
LASER_SMOOTH = 0.35   # 低通：小=平滑但滞后
LASER_MAX_JUMP = 40
LASER_FIXED_DOT = True        # 相机与激光同轴 -> 点在画面里不动
LASER_LOCK_RADIUS = 60
LASER_ANCHOR_N = 15           # 攒够多少帧才建锚点
LASER_ANCHOR_SPREAD = 8
LASER_REACQ_FRAMES = 30       # 连续对不上多少帧丢锚点重捕
LASER_MIN_STRICT = 240
CALIB_N = 90

# ---- 角度换算 ----
FOV_H_DEG = 70.0
FOV_V_DEG = 2.0 * math.degrees(
    math.atan(math.tan(math.radians(FOV_H_DEG / 2.0)) * (float(CAM_H) / float(CAM_W)))
)
DEG_PER_PX_U = FOV_V_DEG / float(CAM_H)
DEG_PER_PX_V = FOV_H_DEG / float(CAM_W)
SERIAL_MAX_DEG = 30.0
SERIAL_DEADZONE_DEG = 0.0
SERIAL_INVERT_YAW = False
SERIAL_INVERT_PITCH = False

# ---- 误差整形：死区 -> 软拐点 -> 硬上限 -> EMA -> 限速 ----
SERIAL_DEADZONE_PX = 2
SERIAL_SOFT_KNEE_PX = 20
SERIAL_SOFT_GAIN = 0.5
SERIAL_MAX_PX = 80
SERIAL_ERR_ALPHA = 0.5
SERIAL_SLEW_PX_S = 400.0

# ---- 串口：排针 11 = GPIO5 = TX，排针 13 = GPIO6 = RX ----
SERIAL_ENABLE = True
UART_ID = 2
UART_TX_PIN = 5
UART_RX_PIN = 6
UART_BAUD = 115200
