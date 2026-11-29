# tiffread.py — GEE가 내보낸 GeoTIFF(LZW 압축, 타일)를 외부 라이브러리(rasterio·imagecodecs) 없이 읽는다.
#   read_geotiff(path) -> (array, x0, y0, pixel)   x0·y0 = 왼쪽 위 모서리 좌표(EPSG:5179), pixel = 화소 크기(m)
import numpy as np
import tifffile

def lzw_decode(data):
    """TIFF LZW (MSB-first, early change) 해제"""
    out = bytearray(); table = [bytes([i]) for i in range(256)] + [b'', b'']
    bits = 9; buf = 0; nbuf = 0; prev = None; pos = 0; n = len(data)
    while True:
        while nbuf < bits and pos < n:
            buf = (buf << 8) | data[pos]; pos += 1; nbuf += 8
        if nbuf < bits: break
        nbuf -= bits; code = (buf >> nbuf) & ((1 << bits) - 1); buf &= (1 << nbuf) - 1
        if code == 256:
            table = table[:258]; bits = 9; prev = None; continue
        if code == 257: break
        if prev is None:
            entry = table[code]; out += entry; prev = entry; continue
        if code < len(table): entry = table[code]; table.append(prev + entry[:1])
        else: entry = prev + prev[:1]; table.append(entry)
        out += entry; prev = entry
        if len(table) + 1 >= (1 << bits) and bits < 12: bits += 1
    return bytes(out)

def read_geotiff(path):
    with tifffile.TiffFile(path) as t:
        p = t.pages[0]; fh = t.filehandle
        H, W = p.shape[:2]; dt = np.dtype(p.dtype).newbyteorder('<' if t.byteorder == '<' else '>')
        sx, sy = p.tags['ModelPixelScaleTag'].value[:2]; tp = p.tags['ModelTiepointTag'].value
        x0, y0 = tp[3] - tp[0]*sx, tp[4] + tp[1]*sy
        arr = np.full((H, W), np.nan, dtype='float64')
        tw, tl = p.tilewidth, p.tilelength; nx = -(-W // tw)
        assert p.compression == 5 and p.predictor in (1, None) and p.is_tiled, '이 형식은 지원하지 않음'
        for i, (off, cnt) in enumerate(zip(p.dataoffsets, p.databytecounts)):
            fh.seek(off); raw = lzw_decode(fh.read(cnt))
            tile = np.frombuffer(raw[:tw*tl*dt.itemsize], dtype=dt).reshape(tl, tw)
            r, c = divmod(i, nx); ys, xs = r*tl, c*tw
            h, w = min(tl, H-ys), min(tw, W-xs); arr[ys:ys+h, xs:xs+w] = tile[:h, :w]
        nod = p.tags.get(42113)
        if nod is not None:
            try: arr[arr == float(nod.value)] = np.nan
            except ValueError: pass
    return arr, x0, y0, sx
