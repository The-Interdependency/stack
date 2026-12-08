"""Fixed-size gzip framing lets the x86 guest rebuild the bzImage boot envelope."""
import gzip
import struct
import zlib

def stored_gzip(data):
    out=bytearray(b'\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\x03')
    for off in range(0,max(1,len(data)),32768):
        block=data[off:off+32768]
        out.extend(struct.pack('<BHH',int(off+len(block)==len(data)),len(block),len(block)^65535))
        out.extend(block)
    out.extend(struct.pack('<II',zlib.crc32(data),len(data)))
    return bytes(out)

def inner(image,meta):
    if 'gzip_start' not in meta: return image
    pos=meta['gzip_start']; size=meta['gzip_length']
    return gzip.decompress(image[pos:pos+size])

def wrapped(image,meta,payload):
    if 'gzip_start' not in meta: return payload
    pos=meta['gzip_start']; size=meta['gzip_length']
    compressed=stored_gzip(payload)
    if len(compressed)!=size: raise ValueError('bzImage member size changed')
    out=image[:pos]+compressed+image[pos+size:-4]
    return out+struct.pack('<I',zlib.crc32(out)^0xffffffff)
