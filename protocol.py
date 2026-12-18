"""Packet formatting and validation for the currently working G4 packet format."""
from config import MAGIC

def node_name(n): return "ALL" if n == 0 else "NODE %d" % n
def short_name(n): return "ALL" if n == 0 else "N%d" % n

def clean_text(value):
    return "".join(c if 32 <= ord(c) < 127 else "?" for c in str(value))

def encode_text(sender, dest, message):
    packet = ("%d|%d|%s" % (sender, dest, message)).encode()
    if len(packet) > 200: raise ValueError("Message too long (maximum 200 bytes)")
    return packet

def decode_text(data):
    try:
        parts = data.decode().split("|", 2)
        if len(parts) != 3: return None
        sender, dest = int(parts[0]), int(parts[1])
        if sender not in (1, 2, 3) or dest not in (0, 1, 2, 3): return None
        return sender, dest, parts[2]
    except Exception:
        return None

def encode_voice_header(sender, dest, chunks):
    return ("%d|%d|@V|%d" % (sender, dest, chunks)).encode()

def is_voice_chunk(data, source=None):
    return len(data) > 7 and data[0] == MAGIC and (source is None or data[1] == source)
