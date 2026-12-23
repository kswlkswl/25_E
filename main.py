"""
K230 视觉工程入口
=========================================================================
项目结构
-------------------------------------------------------------------------
D:\\k230\\
├── main.py              入口：只负责 sys.path + 调用 run()
└── target\\
    ├── __init__.py      包入口，暴露 run()
    ├── config.py        全部可调参数（唯一调参处）
    ├── state.py         运行时状态（原版那些模块级全局变量）
    ├── geom.py          坐标变换：传感器 <-> 逻辑（不转图）
    ├── util.py          时钟 / Otsu / 中位数 / 误差整形
    ├── view.py          显示：初始化 / 写字 / 画框
    ├── link.py          串口：发 "P,dx,dy,state"
    ├── camera.py        相机与媒体管道初始化（顺序很讲究）
    ├── box.py           靶框：灰度分割 -> 几何筛选 -> 空心校验
    ├── laser.py         激光点：亮块筛选 + 锚点锁定
    └── app.py           主循环 run()

调用关系
-------------------------------------------------------------------------
    main.py
      └─ target.run()
           └─ app.run()
                ├─ camera.open_camera()          相机 / 屏幕 / 串口就绪
                └─ while True:
                     snapshot
                     ├─ box.find_black_box(img)    -> box(u,v,w,h,rect)
                     ├─ laser.find_laser(img)      -> lz(u,v)
                     ├─ 误差 dx,dy -> 角度 -> 限幅 -> 死区
                     ├─ util.shape_err_px / slew_px   整形
                     ├─ link.uart_send("P,...")       下发
                     └─ view.draw_text / Display.show_image   显示

只依赖 config，不反向依赖：geom / util / state 是叶子模块
box 依赖 config + geom + state；laser 依赖 config + geom
app 把所有人串起来，其他模块之间没有交叉依赖

板子上怎么放
-------------------------------------------------------------------------
    /sdcard/main.py
    /sdcard/target/*.py      （整个 target 文件夹拷进去）
    跑之前确认 TF 卡里没有第二个 main.py，重跑按 RESET

要调参：只改 target/config.py
=========================================================================
"""
import sys

# main.py 与 target 同目录时通常能直接 import，这里兜一层常见挂载点
for _p in ("/sdcard", "/flash"):
    try:
        if _p not in sys.path:
            sys.path.append(_p)
    except Exception:
        pass

from target import run

try:
    run()
except Exception as _e:
    # 打完整回溯（含行号），比只打一句 e 好定位
    try:
        sys.print_exception(_e)
    except Exception:
        print("[main] 异常:", _e)
    raise
