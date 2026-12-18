"""I2S microphone/speaker and IMA-ADPCM voice functions."""
from machine import Pin, I2S
from array import array
import struct, time
from config import *

STEP=(7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767)
ADJ=(-1,-1,-1,-1,2,4,6,8)

def adpcm_encode(pcm,start,count,pred,idx):
    out=bytearray((count+1)>>1); o=0; hi=False; cur=0
    for k in range(start,start+count):
        diff=pcm[k]-pred; step=STEP[idx]; code=0
        if diff<0: code=8; diff=-diff
        vp=step>>3
        if diff>=step: code|=4; diff-=step; vp+=step
        step>>=1
        if diff>=step: code|=2; diff-=step; vp+=step
        step>>=1
        if diff>=step: code|=1; vp+=step
        pred += -vp if code&8 else vp; pred=max(-32768,min(32767,pred))
        idx=max(0,min(88,idx+ADJ[code&7]))
        if hi: out[o]=cur|(code<<4); o+=1; hi=False
        else: cur=code; hi=True
    if hi: out[o]=cur
    return out,pred,idx

def adpcm_decode(data,pcm,dst):
    pred=data[4]|(data[5]<<8)
    if pred>32767: pred-=65536
    idx=min(88,data[6]); n=0
    for k in range(7,min(len(data),7+CH//2)):
        b=data[k]
        for sh in (0,4):
            code=(b>>sh)&15; step=STEP[idx]; vp=step>>3
            if code&4: vp+=step
            if code&2: vp+=step>>1
            if code&1: vp+=step>>2
            pred += -vp if code&8 else vp; pred=max(-32768,min(32767,pred))
            idx=max(0,min(88,idx+ADJ[code&7])); pcm[dst+n]=pred; n+=1
    return n

class Audio:
    def __init__(self,ptt_pin):
        self.ptt=ptt_pin; self.pcm=array('h',bytes(PCM_N * 2)); self.enabled=True
        self.beep_amp=8000*SPK_VOL//100
        self.tone=struct.pack("<8h",*([self.beep_amp]*4+[-self.beep_amp]*4))*120
        self.gap=bytes(2*RATE*100//1000)
    def speaker(self):
        return I2S(1,sck=Pin(SPK_SCK),ws=Pin(SPK_WS),sd=Pin(SPK_SD),mode=I2S.TX,bits=16,format=I2S.MONO,rate=RATE,ibuf=4096)
    def beep(self,n):
        if not self.enabled: return
        try:
            spk=self.speaker()
            for _ in range(n): spk.write(self.tone); spk.write(self.gap)
            time.sleep_ms(350); spk.deinit()
        except Exception as e: print("Beep error:",e)
    def play(self,total):
        spk=self.speaker(); tmp=array('h',bytes(512)); pos=0
        try:
            while pos<total:
                m=min(512,total-pos)
                for k in range(m): tmp[k]=self.pcm[pos+k]*SPK_VOL//100
                for k in range(m,512): tmp[k]=0
                spk.write(tmp); pos+=m
            time.sleep_ms(350)
        finally: spk.deinit()
    def record(self,fixed_n=0):
        mic=I2S(0,sck=Pin(MIC_SCK),ws=Pin(MIC_WS),sd=Pin(MIC_SD),mode=I2S.RX,bits=32,format=I2S.MONO,rate=RATE,ibuf=8192)
        raw=array('i',bytes(4096)); n=0
        try:
            mic.readinto(raw)
            while n<MAX_SAMPLES:
                if fixed_n and n>=fixed_n: break
                if not fixed_n and n>=MIN_SAMPLES and self.ptt.value(): break
                mic.readinto(raw); m=min(1024,MAX_SAMPLES-n)
                for k in range(m): self.pcm[n+k]=max(-32768,min(32767,(raw[k]>>16)*MIC_GAIN))
                n+=m
        finally: mic.deinit()
        return n
