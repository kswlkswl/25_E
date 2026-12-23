"""
相机与媒体管道初始化

顺序不能改：set_pixformat -> Display.init -> MediaManager.init -> sensor.run
显示是缓冲区的消费者，不先建好 snapshot 会永久阻塞。

别在这里 deinit：这个固件 deinit 再 init 会重建失败，重跑请按 RESET。
"""
from media.sensor import *
from media.media import *

import target.config as cfg
import target.link as link
import target.state as state
import target.view as view


def open_camera():
    """返回 sensor 对象（已 run），并把 Display 挂到 state.disp"""
    try:
        sensor = Sensor()
    except Exception as _e:
        print("[cam] Sensor() 失败:", _e)
        print("[cam] 上次的传感器没释放：按 RESET 键，并确认 TF 卡里没有 main.py")
        raise

    print("[cam] 1/7 reset")
    sensor.reset()
    print("[cam] 2/7 set_framesize %dx%d" % (cfg.CAM_W, cfg.CAM_H))
    sensor.set_framesize(width=cfg.CAM_W, height=cfg.CAM_H)
    print("[cam] 3/7 set_pixformat GRAYSCALE")
    sensor.set_pixformat(Sensor.GRAYSCALE)
    print("[cam] 4/7 Display.init %dx%d" % (cfg.CAM_W, cfg.CAM_H))
    state.disp = view.init_display(cfg.CAM_W, cfg.CAM_H)
    print("[cam] 5/7 MediaManager.init")
    MediaManager.init()
    print("[cam] 6/7 sensor.run")
    sensor.run()
    print("[cam] 7/7 snapshot")
    probe = sensor.snapshot()
    print("[cam] 完成，原始帧 %dx%d" % (probe.width(), probe.height()))

    _names = []
    for _n in ("rotate", "transpose", "replace",
               "draw_string_advanced", "draw_string"):
        if hasattr(probe, _n):
            _names.append(_n)
    print("[cam] image 对象支持:", _names)
    print("[cam] 逻辑画面 %dx%d（坐标变换，图像不转）" % (cfg.LOG_W, cfg.LOG_H))

    if cfg.SERIAL_ENABLE:
        state.uart = link.init_uart()

    if cfg.LASER_MODE == "live":
        print("[cam] 参考点：实时锁定(平滑%.2f 圈%dp 重捕%df)"
              % (cfg.LASER_SMOOTH, cfg.LASER_LOCK_RADIUS, cfg.LASER_REACQ_FRAMES))
    else:
        print("[cam] 参考点：标定常数 %.0f,%.0f" % (cfg.LASER_U, cfg.LASER_V))
    print("[cam] 屏幕文字和预览是侧着的（固件无 rotate），数值是摆正后的")
    return sensor
