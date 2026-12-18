"""Battery voltage measurement."""
from machine import Pin, ADC
from config import BAT_ADC_PIN, BAT_DIV
class Sensors:
    def __init__(self): self.adc=ADC(Pin(BAT_ADC_PIN))
    def battery(self):
        volts=self.adc.read_u16()*3.3/65535*BAT_DIV
        pct=int((volts-3.3)/0.9*100)
        pct=max(0,min(100,pct))
        return pct,volts
