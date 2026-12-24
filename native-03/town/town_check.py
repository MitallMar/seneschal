"""Independent first-million reference for the Windows x64 town test."""
from array import array
from hashlib import sha256
from pathlib import Path
import sys

def reference(count):
    money = array('I', [1000])*10**6
    state = 42
    ok = volume = 0
    for _ in range(count):
        state = (state + 0x9e3779b97f4a7c15) % 2**64
        z = ((state ^ (state >> 30))*0xbf58476d1ce4e5b9) % 2**64
        z = ((z ^ (z >> 27))*0x94d049bb133111eb) % 2**64
        z ^= z >> 31
        hi, low = divmod(z, 2**24)
        top, mid = divmod(hi, 2**24)
        a = low*1000000//2**24
        b = mid*999999//2**24
        b += b >= a
        n = 1 + top*200//65536
        if money[a] - n >= 0 and money[b]+n < 2**32:
            money[a] -= n
            money[b] += n
            ok += 1
            volume += n
    assert sum(money)==10**9
    if sys.byteorder != "little":
        money.byteswap()
    return ok,volume,money.tobytes()

if __name__ == "__main__":
    ok,vol,data=reference(10**6)
    print(ok,vol,sha256(data).hexdigest())
    for file in sys.argv[1:]:
        assert data==Path(file).read_bytes()
