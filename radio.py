"""SX1278 LoRa radio driver. Preserves the existing text/voice modem settings."""
from machine import Pin, SoftSPI
import time
from config import *

class Radio:
    def __init__(self):
        self.spi = SoftSPI(baudrate=LORA_SPI_BAUD, polarity=0, phase=0,
                           sck=Pin(LORA_SCK), mosi=Pin(LORA_MOSI), miso=Pin(LORA_MISO))
        self.cs = Pin(LORA_CS, Pin.OUT, value=1)
        self.rst = Pin(LORA_RST, Pin.OUT, value=1)
        self.start()

    def wr(self, a, v):
        self.cs(0); self.spi.write(bytes([a | 0x80, v & 0xFF])); self.cs(1)

    def rd(self, a):
        rx = bytearray(2)
        self.cs(0); self.spi.write_readinto(bytes([a & 0x7F, 0]), rx); self.cs(1)
        return rx[1]

    def burst_w(self, a, data):
        self.cs(0); self.spi.write(bytes([a | 0x80])); self.spi.write(data); self.cs(1)

    def burst_r(self, a, n):
        tx = bytearray(n + 1); tx[0] = a & 0x7F
        rx = bytearray(n + 1)
        self.cs(0); self.spi.write_readinto(tx, rx); self.cs(1)
        return bytes(rx[1:])

    def mode(self, m): self.wr(REG_OP_MODE, 0x80 | m)

    def start(self):
        self.rst(0); time.sleep_ms(10); self.rst(1); time.sleep_ms(100)
        v = self.rd(REG_VERSION)
        if v != 0x12:
            raise RuntimeError("SX1278 not found (version 0x%02X)" % v)
        self.mode(MODE_SLEEP); time.sleep_ms(10)
        self.mode(MODE_STANDBY); time.sleep_ms(10)
        self.wr(REG_FIFO_TX_BASE, 0); self.wr(REG_FIFO_RX_BASE, 0)
        self.wr(REG_PA_CONFIG, 0x8C); self.wr(REG_LNA, 0x23)
        self.wr(REG_MODEM_CONFIG3, 0x04)
        self.wr(REG_PREAMBLE_MSB, 0x00); self.wr(REG_PREAMBLE_LSB, 0x08)
        self.wr(REG_SYNC_WORD, 0x12)
        self.modem(False)

    def modem(self, voice):
        # Existing project settings: text 433.0 MHz SF9/BW125; voice 433.5 MHz SF7/BW500
        self.mode(MODE_STANDBY)
        if voice:
            f = (0x6C, 0x60, 0x00); c1 = 0x92; c2 = 0x74
        else:
            f = (0x6C, 0x40, 0x00); c1 = 0x72; c2 = 0x94
        self.wr(REG_FRF_MSB, f[0]); self.wr(REG_FRF_MID, f[1]); self.wr(REG_FRF_LSB, f[2])
        self.wr(REG_MODEM_CONFIG1, c1); self.wr(REG_MODEM_CONFIG2, c2)
        self.wr(REG_IRQ_FLAGS, 0xFF); self.mode(MODE_RX)

    def tx_start(self, pkt):
        self.mode(MODE_STANDBY); self.wr(REG_FIFO_ADDR_PTR, 0)
        self.burst_w(REG_FIFO, pkt); self.wr(REG_PAYLOAD_LENGTH, len(pkt))
        self.wr(REG_IRQ_FLAGS, 0xFF); self.mode(MODE_TX)

    def tx_wait(self, timeout=10000):
        t = time.ticks_ms()
        while not (self.rd(REG_IRQ_FLAGS) & 0x08):
            if time.ticks_diff(time.ticks_ms(), t) > timeout:
                self.wr(REG_IRQ_FLAGS, 0xFF); return False
            time.sleep_ms(1)
        self.wr(REG_IRQ_FLAGS, 0xFF); return True

    def send(self, pkt):
        self.tx_start(pkt); ok = self.tx_wait(); self.mode(MODE_RX); return ok

    def poll(self):
        f = self.rd(REG_IRQ_FLAGS)
        if f & 0x40:
            if f & 0x20:
                self.wr(REG_IRQ_FLAGS, 0xFF); return None
            n = self.rd(REG_RX_NB_BYTES); a = self.rd(REG_FIFO_RX_CURRENT)
            rssi = self.rd(REG_PKT_RSSI) - 164
            self.wr(REG_FIFO_ADDR_PTR, a); data = self.burst_r(REG_FIFO, n)
            self.wr(REG_IRQ_FLAGS, 0xFF); return data, rssi
        if f: self.wr(REG_IRQ_FLAGS, f)
        return None
