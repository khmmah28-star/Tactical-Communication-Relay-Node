"""Project G4 Node firmware entry point. Copy all module files to Pico W."""
import time, sys, uselect, gc
from machine import Pin
from config import *
from radio import Radio
from protocol import (node_name, short_name, clean_text, encode_text,
                      decode_text, encode_voice_header, is_voice_chunk)
from display import Display, WHITE, GREEN, RED, YELLOW, CYAN, ORANGE
from sensors import Sensors
from audio import Audio, adpcm_encode, adpcm_decode
from routing import RoutingManager
from qlearning import QLearningAgent

radio=None; display=None; sensors=None; audio=None
vrx=None; rx_clip=0
ptt=Pin(PTT_PIN,Pin.IN,Pin.PULL_UP)
replay=Pin(REPLAY_PIN,Pin.IN,Pin.PULL_UP)
routing=RoutingManager(NODE_ID)       # scaffold only; not enabled in this working test firmware
q_agent=QLearningAgent()              # scaffold only; no live Q-learning route decisions yet

def status(text,color):
    if display: display.set_status(text,color)

def log_event(text):
    if display: display.event(text)

def update_battery():
    pct,volts=sensors.battery()
    text="BAT %d%%  %.2fV"%(pct,volts)
    if display: display.set_battery(text)

def send_text(dest,msg):
    try: pkt=encode_text(NODE_ID,dest,msg)
    except ValueError as e: print(e); return
    print("[NODE %d] TRANSMITTING -> %s : %s"%(NODE_ID,node_name(dest),msg))
    status("TX TEXT",YELLOW)
    ok=radio.send(pkt)
    if display:
        display.sent(clean_text("TO %s: %s"%(node_name(dest),msg)))
        display.event("TX %s TXT%s"%(short_name(dest),"" if ok else " FAIL"))
    status("IDLE",GREEN)
    if display: display.draw()

def send_voice(fixed=False):
    global rx_clip
    if not audio or not audio.enabled:
        print("Audio disabled"); return
    status("RECORDING",RED)
    try: total=audio.record(RATE*2 if fixed else 0)
    except Exception as e: print("Record error:",e); status("IDLE",GREEN); return
    if total<=0: status("IDLE",GREEN); return
    rx_clip=0; chunks=(total+CH-1)//CH
    print("[NODE %d] VOICE TX -> %s : %.1f s, %d chunks"%(NODE_ID,node_name(VOICE_DEST),total/RATE,chunks))
    status("TX VOICE",ORANGE)
    radio.send(encode_voice_header(NODE_ID,VOICE_DEST,chunks))
    time.sleep_ms(300); radio.modem(True)
    state=[0,0]
    def build(i):
        start=i*CH; count=min(CH,total-start); pred=state[0]
        header=bytes([MAGIC,NODE_ID,i,chunks,pred&255,(pred>>8)&255,state[1]])
        encoded,state[0],state[1]=adpcm_encode(audio.pcm,start,count,state[0],state[1])
        return header+bytes(encoded)
    packet=build(0)
    for i in range(chunks):
        radio.tx_start(packet)
        next_packet=build(i+1) if i+1<chunks else None
        radio.tx_wait(3000); packet=next_packet
    radio.modem(False)
    if display:
        display.sent(clean_text("VOICE TO %s %.1fs"%(node_name(VOICE_DEST),total/RATE)))
        display.event("TX %s VOICE %dch"%(short_name(VOICE_DEST),chunks))
    status("IDLE",GREEN)
    if display: display.draw()

def begin_voice_rx(src,chunks,rssi):
    global vrx
    radio.modem(True)
    vrx={'src':src,'n':chunks,'ch':{},'rssi':rssi,
         'dl':time.ticks_add(time.ticks_ms(),chunks*170+2500)}
    status("RX VOICE N%d"%src,ORANGE)

def finish_voice_rx():
    global vrx,rx_clip
    v=vrx; vrx=None; radio.modem(False)
    chunks=v['n']; received=v['ch']; got=len(received); src=v['src']
    print("[NODE %d] VOICE RX from NODE %d | RSSI %d dBm : %d/%d chunks"%(NODE_ID,src,v['rssi'],got,chunks))
    if display:
        display.rx_from="FROM NODE %d VOICE %ddBm"%(src,v['rssi'])
        display.rx_msg="%d of %d chunks received"%(got,chunks)
        display.event("RX N%d VOICE %d/%d"%(src,got,chunks))
    if got==0: status("IDLE",GREEN); return
    last_len=CH
    for i in range(chunks):
        base=i*CH
        if i in received:
            count=adpcm_decode(received[i],audio.pcm,base)
            if i==chunks-1: last_len=count
        else:
            for k in range(base,base+CH): audio.pcm[k]=0
    rx_clip=(chunks-1)*CH+last_len
    status("PLAYING N%d"%src,GREEN)
    if display: display.draw()
    try: audio.play(rx_clip)
    except Exception as e: print("Play error:",e)
    status("IDLE",GREEN)

def on_packet(data,rssi):
    global vrx
    if vrx:
        if is_voice_chunk(data,vrx['src']):
            index=data[2]
            if index<vrx['n'] and index not in vrx['ch']: vrx['ch'][index]=data
            if len(vrx['ch'])==vrx['n']: finish_voice_rx()
        return
    decoded=decode_text(data)
    if decoded is None: return
    sender,dest,msg=decoded
    if sender==NODE_ID or (dest!=NODE_ID and dest!=0): return
    if msg.startswith("@V|"):
        try: chunks=int(msg[3:])
        except Exception: return
        if audio and audio.enabled and 0<chunks<=PCM_N//CH-1: begin_voice_rx(sender,chunks,rssi)
        else: print("[NODE %d] VOICE from NODE %d ignored (audio off)"%(NODE_ID,sender))
        return
    print("[NODE %d] RECEIVING from NODE %d | RSSI %d dBm : %s"%(NODE_ID,sender,rssi,msg))
    status("RX TEXT N%d"%sender,CYAN)
    if display:
        display.received(sender,rssi,clean_text(msg))
        display.draw()
    if audio: audio.beep(sender)
    status("IDLE",GREEN)

def handle_line(line):
    if line=="/beep":
        if audio: audio.beep(2)
        return
    if line=="/voice": send_voice(True); return
    dest=0; msg=line
    if len(line)>2 and line[0] in "123" and line[1]==":":
        dest=int(line[0]); msg=line[2:].strip()
    if dest==NODE_ID: print("Cannot send to yourself"); return
    if msg: send_text(dest,msg)

# ---------------- STARTUP ----------------
def main():
    global radio,display,sensors,audio
    gc.collect()
    radio=Radio()
    print("NODE %d RADIO READY"%NODE_ID)
    if ENABLE_TFT:
        try:
            display=Display()
            print("TFT READY")
        except Exception as e:
            print("TFT init failed:",e); display=None
    sensors=Sensors()
    if ENABLE_AUDIO:
        try:
            gc.collect(); audio=Audio(ptt)
            print("AUDIO READY")
        except Exception as e:
            print("Audio init failed:",e); audio=None
    update_battery(); status("IDLE",GREEN)
    if display: display.draw()
    print("Type 'text' = broadcast | 'N:text' = send to node N | /beep | /voice")
    print("PTT (GP20) hold = voice | GP22 = replay\n")
    poller=uselect.poll(); poller.register(sys.stdin,uselect.POLLIN)
    last_bat=time.ticks_ms()
    while True:
        packet=radio.poll()
        if packet: on_packet(packet[0],packet[1])
        if vrx and time.ticks_diff(time.ticks_ms(),vrx['dl'])>0: finish_voice_rx()
        if not vrx:
            if poller.poll(0):
                line=sys.stdin.readline().strip()
                if line: handle_line(line)
            if ptt.value()==0:
                time.sleep_ms(30)
                if ptt.value()==0:
                    send_voice()
                    while ptt.value()==0: time.sleep_ms(20)
            if replay.value()==0:
                time.sleep_ms(30)
                if replay.value()==0 and audio and rx_clip:
                    status("REPLAY",GREEN)
                    try: audio.play(rx_clip)
                    except Exception as e: print("Play error:",e)
                    status("IDLE",GREEN)
                while replay.value()==0: time.sleep_ms(20)
            if time.ticks_diff(time.ticks_ms(),last_bat)>5000:
                update_battery(); last_bat=time.ticks_ms()
        time.sleep_ms(2)

main()
