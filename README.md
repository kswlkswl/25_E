# K230 单目视觉 —— 方框 + 激光 + 误差


2025 电赛 E 题（简易自行瞄准装置）视觉部分，庐山派 K230 / CanMV MicroPython。

- 输入：摄像头 800×480 灰度
- 输出：串口 `P,dx,dy,state` 给主控（STM32）
- 画面：靶框、激光点、锁定圈、误差文字

---

## 目录结构

```
D:\k230\
├── main.py            入口：sys.path + 调用 target.run()
├── README.md          本文件
└── target\
    ├── __init__.py    包入口，暴露 run()
    ├── config.py      全部参数 ← 唯一调参处
    ├── state.py       运行时状态（原版的模块级全局变量）
    ├── geom.py        传感器 <-> 逻辑坐标
    ├── util.py        时钟 / Otsu / 中位数 / 误差整形
    ├── view.py        显示：初始化 / 写字 / 画框
    ├── link.py        串口：发 P 帧
    ├── camera.py      相机与媒体管道初始化
    ├── box.py         靶框：灰度分割 -> 几何筛选 -> 空心校验
    ├── laser.py       激光点：亮块筛选 + 锚点锁定
    └── app.py         主循环 run()
```

## 模块职责

| 文件 | 干什么 | 依赖 |
|---|---|---|
| `config.py` | 所有可调常量（相机 / 方框 / 空心 / 激光 / 角度 / 整形 / 串口） | — |
| `state.py` | 集中存放运行时状态，提供 `reset()` | — |
| `geom.py` | `to_logical()` / `pt_draw()`，相机竖装只转坐标不转图 | config |
| `util.py` | `now_ms` / `otsu_level` / `median` / `shape_err_px` / `slew_px` | config |
| `view.py` | `init_display` / `draw_text` / `draw_box_visible` | state |
| `link.py` | `init_uart` / `uart_send` / `uart_drain` | config |
| `camera.py` | `open_camera()`：Sensor + Display + MediaManager + 串口就绪 | config, view, link, state |
| `box.py` | `find_hole()` / `find_black_box()` | config, geom, state |
| `laser.py` | `find_laser()`，含严格阈值回退和搜索圆 | config, geom |
| `app.py` | `run()`：把上面全部串起来 | 全部 |

依赖是单向的：`geom / util / state` 是叶子，`box`/`laser` 只往上要 config，`app` 是唯一的组装者，没有交叉依赖。

## 主循环

```
app.run()
 ├─ state.reset()
 ├─ camera.open_camera()      reset -> framesize -> GRAYSCALE -> Display.init
 │                            -> MediaManager.init -> sensor.run -> snapshot
 └─ while True:
     img = snapshot()
     ├─ otsu_level(img)                 # 可选，AUTO_LEVEL / 回退用
     ├─ box.find_black_box(img, level)  # 分割 -> 五道筛选 -> 空心校验
     ├─ laser.find_laser(img, ...)      # 冷启动全画面 / 锁定后只在锚点圈内
     ├─ dx,dy = 靶框(u,v) - 激光(u,v)   # 像素
     ├─ 角度 -> 反号 -> ±30° 限幅 -> 死区
     ├─ shape_err_px -> EMA -> slew_px  # 整形四件套
     ├─ link.uart_send("P,...")
     └─ view.draw_text / Display.show_image
```

## 上板

```
/sdcard/main.py
/sdcard/target/*.py      ← 整个文件夹拷进去
```

- 跑之前确认 TF 卡里没有第二个 `main.py`，重跑按板上的 RESET
- 串口：排针 11 = GPIO5 = TX，排针 13 = GPIO6 = RX，115200
- 屏幕和文字是侧着的（固件没有 `rotate`），数值是摆正后的

## 调参速查（只改 `target/config.py`）

| 现象 | 改什么 |
|---|---|
| 靶框认不到，日志里是 `nohole` | `LEVEL` 往大调（画面偏亮时）；或开 `AUTO_LEVEL_FALLBACK` |
| 认到了但不是靶纸（门框、窗框） | `ASPECT_MAX` 收紧、`FILL_MIN` 抬高 |
| 四条边断开、框被拆成细条 | `MERGE_MARGIN` 调大 |
| 激光点锁不住 / 追到高光 | `LASER_MIN_STRICT` 调高；`LASER_LOCK_RADIUS` 调小 |
| 参考点被慢慢拖走 | 别把选点规则改回"离靶框最近" |
| 云台抖 / 一脚油门 | `SERIAL_SOFT_KNEE_PX` 调小、`SERIAL_SOFT_GAIN` 调小、`SERIAL_MAX_PX` 调小 |
| 跟手太慢 | `SERIAL_ERR_ALPHA` 调大、`SERIAL_SLEW_PX_S` 调大 |
| 希望主控收原始误差 | `DEADZONE_PX=0`、`SOFT_KNEE_PX` 设很大、`SOFT_GAIN=1.0`、`MAX_PX=320`、`SLEW` 设很大 |

## 串口协议

```
P,dx,dy,state\n

dx,dy   整形后的像素误差（不是角度）
        正 dx = 目标在激光右边；正 dy = 目标在激光上边
state   1 = 有靶且有参考点；0 = 丢靶（主控靠它区分"丢靶"和"断线"）
```

主控按 115200 解析即可，行尾 `\n`。



## 已知限制

- 固件无 `rotate/transpose`：只转坐标，不转图像，所以预览是侧着的
- `find_blobs` 只吃灰度或 LAB，没有 HSV 接口（阈值用灰度 + 相对量补偿曝光）
- 没有形态学滤波：靠 `find_blobs(merge=True)` 的连通域合并替代，省帧率

