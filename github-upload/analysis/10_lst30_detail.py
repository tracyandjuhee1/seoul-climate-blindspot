# 10_lst30_detail.py
# 교수님 피드백(11.23): "250m는 엄청 큰 거다" → 250m 칸 안을 30m 지표면온도로 들여다본다.
#   1) 격자별 30m 화소 통계(중앙값·하위10%·상위10%·최고) → 칸 안 온도 차이가 얼마나 큰가
#   2) 지도용 30m 지표면온도 이미지(경위도 PNG) → 찾아보기 화면에서 확대해 볼 수 있게
#   사용: python 10_lst30_detail.py <github-upload 폴더> <Seoul_LST_Summer2026.tif>
#   출력: analysis/lst30_cells.csv, site/data/lst30.png, site/data/lst30.js(이미지 범위·범례), heat_pop.js에 lst_lo·lst_hi 추가
import json, math, os, sys
import numpy as np, pandas as pd
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tiffread import read_geotiff

ROOT, TIF = sys.argv[1], sys.argv[2]; S = f'{ROOT}/site/data'; A = f'{ROOT}/analysis'
lst, X0, Y0, PX = read_geotiff(TIF); H, W = lst.shape
t = open(f'{S}/heat_pop.js', encoding='utf-8').read(); k = 'D["heat_pop"]='
fc = json.JSONDecoder().raw_decode(t[t.index(k)+len(k):])[0]
rest = t[t.index(k)+len(k):]; rest = rest[json.JSONDecoder().raw_decode(rest)[1]:]   # 뒤에 붙은 D["heat_stats"] 보존

# ---------- 1) 격자별 30m 화소 통계 ----------
LET = '가나다라마바사아자차카타파하'; OX, OY = 700000, 1300000
def cell_xy(cid): return (OX + LET.index(cid[0])*100000 + int(cid[2:6])*10, OY + LET.index(cid[1])*100000 + int(cid[6:10])*10)
rows = []
for f in fc['features']:
    p = f['properties']; x, y = cell_xy(p['CELL_ID'])                     # 칸의 왼쪽 아래 모서리
    c0 = (x - X0)/PX; c1 = (x + 250 - X0)/PX; r0 = (Y0 - (y + 250))/PX; r1 = (Y0 - y)/PX
    cs, ce, rs, re = int(math.floor(c0)), int(math.ceil(c1)), int(math.floor(r0)), int(math.ceil(r1))
    # 화소 중심이 칸 안에 드는 화소만 (02번의 rasterize와 같은 규칙)
    cc = np.arange(max(cs, 0), min(ce, W)); rr = np.arange(max(rs, 0), min(re, H))
    cc = cc[(X0 + (cc+.5)*PX >= x) & (X0 + (cc+.5)*PX < x+250)]; rr = rr[(Y0 - (rr+.5)*PX > y) & (Y0 - (rr+.5)*PX <= y+250)]
    v = lst[np.ix_(rr, cc)].ravel(); v = v[np.isfinite(v)]
    if len(v) < 10: rows.append(dict(CELL_ID=p['CELL_ID'], n=len(v))); continue
    rows.append(dict(CELL_ID=p['CELL_ID'], n=len(v), med=np.median(v), lo=np.percentile(v, 10), hi=np.percentile(v, 90), mx=v.max(),
                     hot45=(v >= 45).mean()))
d = pd.DataFrame(rows).set_index('CELL_ID')
cells = pd.DataFrame([f['properties'] for f in fc['features']]).set_index('CELL_ID').join(d)
print('02번 중앙값과 차이(℃): 평균', round((cells.med - cells.lst).abs().mean(), 2), '최대', round((cells.med - cells.lst).abs().max(), 2))
cells['rng'] = cells.hi - cells.lo
def desc(m, name):
    s = cells[m]
    return dict(구분=name, 격자=int(m.sum()), 칸안_온도차_중앙값=round(s.rng.median(), 1), 칸안_온도차_상위10=round(s.rng.quantile(.9), 1),
                칸안_최고온도_중앙값=round(s.mx.median(), 1), 칸안_45도이상_비율_중앙값=round(s.hot45.median()*100, 1))
both = cells.both; gap = both & (cells.sh33o == 0)
summ = [desc(cells.med.notna(), '서울 전체'), desc(cells.hot, '고온 상위 20%'), desc(both, '고온+고령 비율 상위 20%'), desc(gap, '그중 누구나 쓰는 쉼터 없음')]
for s_ in summ: print(s_)
# 고온이 아닌 칸인데 칸 안에 45℃ 이상 30m 화소가 꽤 있는 곳 = 250m 평균에 묻힌 뜨거운 거리
hidden = cells.med.notna() & ~cells.hot & (cells.hot45 >= 0.2) & cells.top20
print('고온 칸이 아니지만 칸 안 20% 이상이 45℃ 이상 + 고령 비율 상위 20%:', int(hidden.sum()), '칸 · 그중 누구나 쓰는 쉼터 없음', int((hidden & (cells.sh33o == 0)).sum()))
summ.append(dict(구분='고온 칸 아님 + 칸 안 20% 이상이 45℃ 이상 + 고령 비율 상위 20%', 격자=int(hidden.sum()),
                 칸안_온도차_중앙값=round(cells[hidden].rng.median(), 1), 칸안_온도차_상위10=round(cells[hidden].rng.quantile(.9), 1),
                 칸안_최고온도_중앙값=round(cells[hidden].mx.median(), 1), 칸안_45도이상_비율_중앙값=round(cells[hidden].hot45.median()*100, 1)))
pd.DataFrame(summ).to_csv(f'{A}/lst30_summary.csv', index=False, encoding='utf-8-sig')
cells[['n', 'med', 'lo', 'hi', 'mx', 'hot45']].round(2).to_csv(f'{A}/lst30_cells.csv', encoding='utf-8-sig')
for f in fc['features']:
    p = f['properties']; r = cells.loc[p['CELL_ID']]
    p['lst_lo'] = None if pd.isna(r.lo) else round(float(r.lo), 1); p['lst_hi'] = None if pd.isna(r.hi) else round(float(r.hi), 1)
    p['hot45'] = None if pd.isna(r.hot45) else round(float(r.hot45), 2); p['hid'] = bool(hidden.get(p['CELL_ID'], False))
open(f'{S}/heat_pop.js', 'w', encoding='utf-8').write('window.D=window.D||{};D["heat_pop"]=' + json.dumps(fc, ensure_ascii=False, separators=(',', ':')) + rest)

# ---------- 2) 지도용 이미지: 5179 → 경위도 격자로 다시 표본추출 ----------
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
W0, S0, E0, N0 = 126.76, 37.41, 127.19, 37.72                       # GEE 내보내기 범위
nx, ny = 1500, 1300                                                  # 약 25m 화소
lon = np.linspace(W0, E0, nx); lat = np.linspace(N0, S0, ny); LON, LAT = np.meshgrid(lon, lat)
x, y = fwd(LON, LAT); ci = np.floor((x - X0)/PX).astype(int); ri = np.floor((Y0 - y)/PX).astype(int)
ok = (ci >= 0) & (ci < W) & (ri >= 0) & (ri < H); v = np.full(LON.shape, np.nan); v[ok] = lst[ri[ok], ci[ok]]
# 서울 행정동 안쪽만 남김 (동 경계 래스터화)
dong = json.loads(open(f'{S}/dong.js', encoding='utf-8').read().split('D["dong"]=', 1)[1].split(';D["dong_stats"]', 1)[0])
from PIL import ImageDraw
mask = Image.new('L', (nx, ny), 0); dr = ImageDraw.Draw(mask)
tx = lambda X: (X - W0)/(E0 - W0)*(nx-1); ty = lambda Y: (N0 - Y)/(N0 - S0)*(ny-1)
for f in dong['features']:
    for poly in f['geometry']['coordinates']:
        for i, ring in enumerate(poly): dr.polygon([(tx(X), ty(Y)) for X, Y in ring], fill=255 if i == 0 else 0)
v[np.array(mask) == 0] = np.nan
BR = [33, 37, 40, 42, 43.6, 45, 47]                                   # 1단계 범례와 같은 구간(+45·47℃)
COL = ['#8fb8cc', '#d9e6ea', '#f8d0a8', '#ef9a6d', '#d4553a', '#b8321f', '#8c1a0c', '#5e0b05']
idx = np.digitize(v, BR); idx[~np.isfinite(v)] = len(COL)
pal = []; [pal.extend(int(c[i:i+2], 16) for i in (1, 3, 5)) for c in COL]; pal += [0, 0, 0]
img = Image.fromarray(idx.astype('uint8'), 'P'); img.putpalette(pal + [0]*(768-len(pal)))
img.save(f'{S}/lst30.png', optimize=True, transparency=len(COL))
legend = [[COL[0], f'{BR[0]}℃ 미만']] + [[COL[i+1], f'{BR[i]}~{BR[i+1]}℃'] for i in range(len(BR)-1)] + [[COL[-1], f'{BR[-1]}℃ 이상']]
summary = pd.DataFrame(summ).to_dict('records')
open(f'{S}/lst30.js', 'w', encoding='utf-8').write('window.D=window.D||{};D["lst30"]=' + json.dumps(dict(bounds=[[S0, W0], [N0, E0]], legend=legend, summary=summary), ensure_ascii=False) + ';')
print('lst30.png', os.path.getsize(f'{S}/lst30.png')//1024, 'KB')
