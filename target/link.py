"""
串口：发 "P,dx,dy,state\\n"
    dx,dy 整形后的像素误差；state=1 有靶有参考点，0 丢靶
"""
from machine import UART, FPIOA

import target.config as cfg
import target.state as state


def init_uart():
    try:
        fpioa = FPIOA()
        fpioa.set_function(cfg.UART_TX_PIN, FPIOA.UART2_TXD)
        fpioa.set_function(cfg.UART_RX_PIN, FPIOA.UART2_RXD)
        try:
            uid = UART.UART2
        except Exception:
            uid = cfg.UART_ID
        u = UART(uid, baudrate=cfg.UART_BAUD,
                 bits=UART.EIGHTBITS,
                 parity=UART.PARITY_NONE,
                 stop=UART.STOPBITS_ONE)
        print("[uart] GPIO%d=TX  GPIO%d=RX  %d bps"
              % (cfg.UART_TX_PIN, cfg.UART_RX_PIN, cfg.UART_BAUD))
        return u
    except Exception as e:
        print("[uart] 初始化失败:", e)
        return None


def uart_send(text):
    if state.uart is None:
        return
    try:
        state.uart.write(text)
        state.tx_frames += 1
    except Exception as e:
        print("[uart] 写失败:", e)


def uart_drain():
    """读掉主控回显，否则接收缓冲会满"""
    if state.uart is None:
        return
    try:
        n = state.uart.any()
        if n:
            state.uart.read(n)
            state.rx_bytes += n
    except Exception:
        pass
