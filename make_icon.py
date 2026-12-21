# -*- coding: utf-8 -*-
"""Генерация иконки CastScreen.ico без внешних библиотек."""
import os
import struct

S = 64
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dist", "CastScreen", "castscreen.ico")

px = [[(0, 0, 0, 0)] * S for _ in range(S)]


def put(x, y, c):
    if 0 <= x < S and 0 <= y < S:
        px[y][x] = c


def rounded_rect(x0, y0, x1, y1, r, c, border=0, bc=(255, 255, 255, 255)):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            dx = max(x0 + r - x, 0, x - (x1 - r))
            dy = max(y0 + r - y, 0, y - (y1 - r))
            if dx * dx + dy * dy <= r * r:
                is_border = border and (x < x0 + border or x > x1 - border or
                                        y < y0 + border or y > y1 - border)
                put(x, y, bc if is_border else c)


# Фон — скруглённый квадрат с градиентом
for y in range(S):
    for x in range(S):
        dx = max(4 + 12 - x, 0, x - (S - 5 - 12))
        dy = max(4 + 12 - y, 0, y - (S - 5 - 12))
        if dx * dx + dy * dy <= 12 * 12:
            t = (x + y) / (2 * S)
            r = int(45 + (20 - 45) * t)
            g = int(212 + (157 - 212) * t)
            b = int(191 + (140 - 191) * t)
            put(x, y, (r, g, b, 255))

# Монитор
rounded_rect(12, 16, 52, 44, 5, (13, 27, 35, 255), border=3, bc=(255, 255, 255, 255))
# Подставка
for y in range(45, 50):
    for x in range(29, 35):
        put(x, y, (255, 255, 255, 255))
for x in range(23, 41):
    for y in range(50, 53):
        put(x, y, (255, 255, 255, 255))

# Зелёный «плей» в центре экрана
for y in range(23, 38):
    for x in range(24, 41):
        if x >= 26 and abs(y - 30) <= (x - 26) * 0.55 and (x - 26) <= 12:
            put(x, y, (45, 212, 191, 255))

# ---------- Сборка ICO ----------
xor = bytearray()
and_mask = bytearray()
for y in range(S - 1, -1, -1):
    for x in range(S):
        r, g, b, a = px[y][x]
        xor += bytes((b, g, r, a))
    row = bytearray()
    for i in range(0, S, 8):
        bits = 0
        for k in range(8):
            if i + k < S and px[y][i + k][3] < 128:
                bits |= 1 << (7 - k)
        row.append(bits)
    while len(row) % 4:
        row.append(0)
    and_mask += row

dib = struct.pack(
    "<IiiHHIIiiII", 40, S, S * 2, 1, 32, 0, len(xor) + len(and_mask), 0, 0, 0, 0
) + bytes(xor) + bytes(and_mask)

ico = struct.pack("<HHH", 0, 1, 1)
ico += struct.pack("<BBBBHHII", S, S, 0, 0, 1, 32, len(dib), 22)
ico += dib

with open(out, "wb") as f:
    f.write(ico)

print("OK", out, len(ico))
