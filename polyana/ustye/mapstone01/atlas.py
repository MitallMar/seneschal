"""Small location diagram of the source layer for the offline viewer."""
import hashlib
from pathlib import Path
import struct
import sys
import zlib

packet = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(packet).hexdigest() != '542dc5f5425e6bb5b57344667722a9f27d93d3ec6959aa7a80d40a8a4f935881':
    raise ValueError('Wrong LYR2')
size = 960*640
tiles = packet[-3*size:-2*size]
colors = [bytes.fromhex(c) for c in ('101c22','aba28b','407b85','040a10','070e17','d8c486')]

def chunk(label, payload):
    return struct.pack('>I',len(payload))+label+payload+struct.pack('>I',zlib.crc32(label+payload))

rows = b''.join(b'\0'+b''.join(colors[t] for t in tiles[i:i+960]) for i in range(0,size,960))
out = (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',960,640,8,2,0,0,0))+
       chunk(b'IDAT',zlib.compress(rows,9))+chunk(b'IEND',b''))
Path(sys.argv[2]).write_bytes(out)
