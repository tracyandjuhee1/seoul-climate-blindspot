# 11_ndvi_detail.py
# 교수님 피드백(11.23): 위성으로 그림자·수목을 더 보라 → 2026 여름 NDVI(30m)를 격자에 붙인다.
#   NDVI = 식생지수(−1~1, 클수록 초록이 많음). 대응역량(그늘·녹지)의 대리 지표로 쓴다.
#   1) 격자별 평균 NDVI, 칸 안 녹지(NDVI≥0.4) 비율 → heat_pop.js에 ndvi·green 추가
#   2) 고온·고령·사각지대 칸의 녹지 상태 요약 → analysis/ndvi_summary.csv
#   3) 지도용 30m NDVI 이미지 → site/data/ndvi30.png, site/data/ndvi30.js
#   사용: python 11_ndvi_detail.py <github-upload 폴더> <Seoul_NDVI_Summer2026.tif>
import json, math, os, sys
import numpy as np, pandas as pd
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tiffread import read_geotiff

ROOT, TIF = sys.argv[1], sys.argv[2]; S = f'{ROOT}/site/data'; A = f'{ROOT}/analysis'
nd, X0, Y0, PX = read_geotiff(TIF); H, W = nd.shape
GREEN = 0.4                                                            # 나무·풀이 덮인 화소로 볼 NDVI 기준
t = open(f'{S}/heat_pop.js', encoding='utf-8').read(); k = 'D["heat_pop"]='
body = t[t.index(k)+len(k):]; fc, end = json.JSONDecoder().raw_decode(body); rest = body[end:]

LET = '가나다라마바사아자차카타파하'; OX, OY = 700000, 1300000
def cell_xy(cid): return (OX + LET.index(cid[0])*100000 + int(cid[2:6])*10, OY + LET.index(cid[1])*100000 + int(cid[6:10])*10)
rows = []
for f in fc['features']:
    p = f['properties']; x, y = cell_xy(p['CELL_ID'])
    cc = np.arange(max(int((x-X0)//PX)-1, 0), min(int((x+250-X0)//PX)+2, W)); rr = np.arange(max(int((Y0-y-250)//PX)-1, 0), min(int((Y0-y)//PX)+2, H))
    cc = cc[(X0+(cc+.5)*PX >= x) & (X0+(cc+.5)*PX < x+250)]; rr = rr[(Y0-(rr+.5)*PX > y) & (Y0-(rr+.5)*PX <= y+250)]
    v = nd[np.ix_(rr, cc)].ravel(); v = v[np.isfinite(v)]
    rows.append(dict(CELL_ID=p['CELL_ID'], ndvi=v.mean() if len(v) >= 10 else np.nan, green=(v >= GREEN).mean() if len(v) >= 10 else np.nan))
d = pd.DataFrame(rows).set_index('CELL_ID')
cells = pd.DataFrame([f['properties'] for f in fc['features']]).set_index('CELL_ID').join(d)
ok = cells.ndvi.notna() & cells.lst.notna()
r = np.corrcoef(cells.ndvi[ok], cells.lst[ok])[0, 1]
lowq = cells.ndvi.quantile(0.2); cells['bare'] = cells.ndvi <= lowq    # 녹지 하위 20% = 그늘·나무가 가장 적은 칸
print('NDVI–지표면온도 상관계수', round(r, 2), '| 녹지 하위 20% 경계 NDVI', round(lowq, 3))
both = cells.both; gap = both & (cells.sh33o == 0)
def row(m, name):
    s = cells[m]
    return dict(구분=name, 격자=int(m.sum()), 평균NDVI=round(s.ndvi.mean(), 3), 녹지화소비율_중앙값=round(s.green.median()*100, 1),
                녹지하위20_칸=int(s.bare.sum()), 녹지하위20_비율=round(s.bare.mean()*100, 1))
summ = [row(ok, '서울 전체'), row(cells.hot, '고온 상위 20%'), row(both, '고온+고령 비율 상위 20%'), row(gap, '그중 누구나 쓰는 쉼터 없음')]
for s_ in summ: print(s_)
triple = gap & cells.bare
print('사각지대이면서 녹지도 하위 20%:', int(triple.sum()), '칸')
pd.DataFrame(summ).to_csv(f'{A}/ndvi_summary.csv', index=False, encoding='utf-8-sig')
cells[['ndvi', 'green', 'bare']].round(3).to_csv(f'{A}/ndvi_cells.csv', encoding='utf-8-sig')
for f in fc['features']:
    p = f['properties']; q = cells.loc[p['CELL_ID']]
    p['ndvi'] = None if pd.isna(q.ndvi) else round(float(q.ndvi), 2); p['green'] = None if pd.isna(q.green) else round(float(q.green), 2)
    p['bare'] = bool(q.bare) if not pd.isna(q.ndvi) else False
open(f'{S}/heat_pop.js', 'w', encoding='utf-8').write('window.D=window.D||{};D["heat_pop"]=' + json.dumps(fc, ensure_ascii=False, separators=(',', ':')) + rest)

# ---------- 지도용 이미지 (10번과 같은 방식) ----------
a = 6378137.0; fl = 1/298.257222101; e2 = fl*(2-fl); ep2 = e2/(1-e2); k0 = 0.9996
lat0 = math.radians(38); lon0 = math.radians(127.5); FE, FN = 1e6, 2e6
def Mf(phi):
    return a*((1-e2/4-3*e2**2/64-5*e2**3/256)*phi - (3*e2/8+3*e2**2/32+45*e2**3/1024)*np.sin(2*phi)
              + (15*e2**2/256+45*e2**3/1024)*np.sin(4*phi) - (35*e2**3/3072)*np.sin(6*phi))
def fwd(lon, lat):
    p, l = np.radians(lat), np.radians(lon); s, c, t_ = np.sin(p), np.cos(p), np.tan(p)
    N = a/np.sqrt(1-e2*s*s); T = t_*t_; C = ep2*c*c; A_ = (l-lon0)*c
    x = FE + k0*N*(A_ + (1-T+C)*A_**3/6 + (5-18*T+T*T+72*C-58*ep2)*A_**5/120)
    y = FN + k0*(Mf(p) - Mf(lat0) + N*t_*(A_*A_/2 + (5-T+9*C+4*C*C)*A_**4/24 + (61-58*T+T*T+600*C-330*ep2)*A_**6/720))
    return x, y
W0, S0, E0, N0 = 126.76, 37.41, 127.19, 37.72; nx, ny = 1500, 1300
LON, LAT = np.meshgrid(np.linspace(W0, E0, nx), np.linspace(N0, S0, ny))
x, y = fwd(LON, LAT); ci = np.floor((x-X0)/PX).astype(int); ri = np.floor((Y0-y)/PX).astype(int)
okp = (ci >= 0) & (ci < W) & (ri >= 0) & (ri < H); v = np.full(LON.shape, np.nan); v[okp] = nd[ri[okp], ci[okp]]
dong = json.loads(open(f'{S}/dong.js', encoding='utf-8').read().split('D["dong"]=', 1)[1].split(';D["dong_stats"]', 1)[0])
mask = Image.new('L', (nx, ny), 0); dr = ImageDraw.Draw(mask)
tx = lambda X: (X-W0)/(E0-W0)*(nx-1); ty = lambda Y: (N0-Y)/(N0-S0)*(ny-1)
for f in dong['features']:
    for poly in f['geometry']['coordinates']:
        for i, ring in enumerate(poly): dr.polygon([(tx(X), ty(Y)) for X, Y in ring], fill=255 if i == 0 else 0)
v[np.array(mask) == 0] = np.nan
BR = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
COL = ['#8c6d31', '#c9a96a', '#efe3c2', '#d7ecc6', '#9ccf8a', '#4f9e4a', '#1f6b2a']
idx = np.digitize(v, BR); idx[~np.isfinite(v)] = len(COL)
pal = []; [pal.extend(int(c[i:i+2], 16) for i in (1, 3, 5)) for c in COL]; pal += [0, 0, 0]
img = Image.fromarray(idx.astype('uint8'), 'P'); img.putpalette(pal + [0]*(768-len(pal)))
img.save(f'{S}/ndvi30.png', optimize=True, transparency=len(COL))
legend = [[COL[0], f'{BR[0]} 미만 (건물·도로)']] + [[COL[i+1], f'{BR[i]}~{BR[i+1]}'] for i in range(len(BR)-1)] + [[COL[-1], f'{BR[-1]} 이상 (숲)']]
open(f'{S}/ndvi30.js', 'w', encoding='utf-8').write('window.D=window.D||{};D["ndvi30"]=' + json.dumps(dict(
    bounds=[[S0, W0], [N0, E0]], legend=legend, summary=summ, r=round(float(r), 2), lowq=round(float(lowq), 3), triple=int(triple.sum())), ensure_ascii=False) + ';')
print('ndvi30.png', os.path.getsize(f'{S}/ndvi30.png')//1024, 'KB')
