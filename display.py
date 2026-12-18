"""ILI9341 TFT driver and G4 status screen."""
from machine import Pin, SoftSPI
import framebuf, struct, time
from config import *

BLACK=0x0000; WHITE=0xFFFF; RED=0xF800; GREEN=0x07E0; BLUE=0x001F
YELLOW=0xFFE0; CYAN=0x07FF; GREY=0x8410; ORANGE=0xFD20

def swap16(c): return ((c & 0xFF) << 8) | (c >> 8)

ILI_INIT = (
    (0xEF, b'\x03\x80\x02'), (0xCF, b'\x00\xC1\x30'), (0xED, b'\x64\x03\x12\x81'),
    (0xE8, b'\x85\x00\x78'), (0xCB, b'\x39\x2C\x00\x34\x02'), (0xF7, b'\x20'),
    (0xEA, b'\x00\x00'), (0xC0, b'\x23'), (0xC1, b'\x10'), (0xC5, b'\x3E\x28'),
    (0xC7, b'\x86'), (0x36, b'\x28'), (0x3A, b'\x55'), (0xB1, b'\x00\x18'),
    (0xB6, b'\x08\x82\x27'), (0xF2, b'\x00'), (0x26, b'\x01'),
    (0xE0, b'\x0F\x31\x2B\x0C\x0E\x08\x4E\xF1\x37\x07\x10\x03\x0E\x09\x00'),
    (0xE1, b'\x00\x0E\x14\x03\x11\x07\x31\xC1\x48\x08\x0F\x0C\x31\x36\x0F'))

class TFT:
    W=TFT_WIDTH; H=TFT_HEIGHT
    def __init__(self, ctrl=TFT_CONTROLLER):
        self.spi = SoftSPI(baudrate=TFT_SPI_BAUD, polarity=0, phase=0,
                           sck=Pin(TFT_SCK), mosi=Pin(TFT_MOSI), miso=Pin(TFT_MISO))
        self.cs=Pin(TFT_CS,Pin.OUT,value=1); self.dc=Pin(TFT_DC,Pin.OUT,value=1)
        self.rst=Pin(TFT_RST,Pin.OUT,value=1); self.cache={}
        self.rst(1); time.sleep_ms(50); self.rst(0); time.sleep_ms(50); self.rst(1); time.sleep_ms(150)
        if ctrl == "ST7789":
            self.cmd(0x01); time.sleep_ms(150); self.cmd(0x11); time.sleep_ms(120)
            self.cmd(0x3A,b'\x55'); self.cmd(0x36,b'\x00'); self.cmd(0x21); self.cmd(0x13)
        else:
            for c,d in ILI_INIT: self.cmd(c,d)
            self.cmd(0x11); time.sleep_ms(120)
        self.cmd(0x29); time.sleep_ms(50); self.clear(BLACK)

    def cmd(self,c,data=None):
        self.cs(0); self.dc(0); self.spi.write(bytes([c]))
        if data is not None and len(data): self.dc(1); self.spi.write(data)
        self.cs(1)

    def window(self,x0,y0,x1,y1):
        self.cmd(0x2A,struct.pack(">HH",x0,x1)); self.cmd(0x2B,struct.pack(">HH",y0,y1)); self.cmd(0x2C)

    def clear(self,color):
        self.window(0,0,self.W-1,self.H-1)
        row=bytes([color>>8,color&255])*self.W
        self.cs(0); self.dc(1)
        for _ in range(self.H): self.spi.write(row)
        self.cs(1); self.cache={}

    def put(self,y,text,fg=WHITE,bg=BLACK,scale=1):
        cpl=self.W//(8*scale); text=(str(text)+" "*cpl)[:cpl]
        key=(text,fg,bg,scale)
        if self.cache.get(y)==key: return
        self.cache[y]=key
        fbw=cpl*8; buf=bytearray(fbw*8*2)
        fb=framebuf.FrameBuffer(buf,fbw,8,framebuf.RGB565)
        fb.fill(swap16(bg)); fb.text(text,0,0,swap16(fg))
        self.window(0,y,self.W-1,y+8*scale-1)
        rowbytes=fbw*2; self.cs(0); self.dc(1)
        for r in range(8):
            row=buf[r*rowbytes:(r+1)*rowbytes]
            if scale==2:
                expanded=bytearray(rowbytes*2)
                for p in range(0,rowbytes,2):
                    o=p*2; expanded[o:o+4]=bytes((row[p],row[p+1],row[p],row[p+1]))
                row=expanded
            for _ in range(scale): self.spi.write(row)
        self.cs(1)

class Display:
    def __init__(self):
        self.tft=TFT(); self.status="BOOT"; self.status_color=YELLOW
        self.battery="BAT --"; self.rx_from="NONE YET"; self.rx_msg=""; self.tx_line=""; self.log=[]
        self.draw()
    def event(self,text):
        t=time.ticks_ms()//1000
        self.log.append("%02d:%02d %s"%((t//60)%100,t%60,text)); self.log=self.log[-6:]
        self.draw_log()
    def draw_log(self):
        for i in range(6): self.tft.put(160+12*i,self.log[i] if i<len(self.log) else "",GREY)
    def draw(self):
        t=self.tft
        t.put(0,"NODE %d G4 RELAY"%NODE_ID,WHITE,BLUE,2)
        t.put(22,self.status,self.status_color,BLACK,2)
        t.put(44,self.battery,GREY)
        t.put(58,"--- LAST RECEIVED ---",YELLOW); t.put(70,self.rx_from,CYAN)
        for i in range(3): t.put(82+12*i,self.rx_msg[30*i:30*i+30],WHITE)
        t.put(120,"--- LAST SENT ---",YELLOW); t.put(132,self.tx_line,GREEN)
        t.put(148,"--- EVENT LOG ---",YELLOW); self.draw_log()
    def set_status(self,text,color): self.status=text; self.status_color=color; self.tft.put(22,text,color,BLACK,2)
    def set_battery(self,text): self.battery=text; self.tft.put(44,text,GREY)
    def received(self,source,rssi,message): self.rx_from="FROM NODE %d %ddBm"%(source,rssi); self.rx_msg=message[:90]; self.event("RX N%d TXT %ddBm"%(source,rssi)); self.draw()
    def sent(self,line): self.tx_line=line[:30]; self.draw()
