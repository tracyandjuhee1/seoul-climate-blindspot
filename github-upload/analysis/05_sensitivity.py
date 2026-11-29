# 05_sensitivity.py
# 민감도 분석: 기준(상위 10·20·30%)과 '주변' 범위(3×3·5×5)를 바꿔도 폭염 사각지대가 같은 곳에 남는가?
#   입력: site/data/heat_pop.js(격자별 지표면온도·00시 고령인구), site/data/shelter.js(쉼터 위치), site/data/dong.js(취약 동)
#   출력: analysis/sensitivity.csv, site/data/sens.js
# 외부 GIS 라이브러리 없이 동작한다(04와 같은 방식).
import csv, json, math, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
A = f'{ROOT}/analysis'; S = f'{ROOT}/site/data'

def load(name):
    t = open(f'{S}/{name}.js', encoding='utf-8').read(); k = f'D["{name}"]='; i = t.index(k) + len(k)
    return json.JSONDecoder().raw_decode(t[i:])[0]
cells = [f['properties'] for f in load('heat_pop')['features']]
shel = [(f['geometry']['coordinates'], f['properties']['open']) for f in load('shelter')['features']]
dong = load('dong')['features']

# 격자 ID(예: 다사54504050) → 250m 격자 번호. 앞 두 글자는 100km 구획, 숫자 4자리씩은 구획 안 10m 단위 좌표
LET = '가나다라마바사아자차카타파하'
def cell_xy(cid):
    return (LET.index(cid[0])*100000 + int(cid[2:6])*10, LET.index(cid[1])*100000 + int(cid[6:10])*10)

# 경위도 → EPSG:5179 (GRS80 TM) 정방향 변환. 국가 격자 원점: 가가 = (700,000, 1,300,000)
a = 6378137.0; fl = 1/298.257222101; e2 = fl*(2-fl); ep2 = e2/(1-e2); k0 = 0.9996
lat0 = math.radians(38); lon0 = math.radians(127.5); FE, FN = 1e6, 2e6
def M(phi):
    return a*((1-e2/4-3*e2**2/64-5*e2**3/256)*phi - (3*e2/8+3*e2**2/32+45*e2**3/1024)*math.sin(2*phi)
              + (15*e2**2/256+45*e2**3/1024)*math.sin(4*phi) - (35*e2**3/3072)*math.sin(6*phi))
def fwd(lon, lat):
    p, l = math.radians(lat), math.radians(lon); s, c, t = math.sin(p), math.cos(p), math.tan(p)
    N = a/math.sqrt(1-e2*s*s); T = t*t; C = ep2*c*c; A_ = (l-lon0)*c
    x = FE + k0*N*(A_ + (1-T+C)*A_**3/6 + (5-18*T+T*T+72*C-58*ep2)*A_**5/120)
    y = FN + k0*(M(p) - M(lat0) + N*t*(A_*A_/2 + (5-T+9*C+4*C*C)*A_**4/24 + (61-58*T+T*T+600*C-330*ep2)*A_**6/720))
    return x, y
OX, OY = 700000, 1300000   # '가가' 구획의 원점

# 격자 번호 계산이 맞는지 확인: 격자 ID 좌표와 격자 다각형 꼭짓점 변환 좌표가 같아야 한다
f0 = load('heat_pop')['features'][0]; x0, y0 = fwd(*f0['geometry']['coordinates'][0][0])
print('격자 원점 확인(오차 m):', round(x0 - OX - cell_xy(f0['properties']['CELL_ID'])[0], 1), round(y0 - OY - cell_xy(f0['properties']['CELL_ID'])[1], 1))

def grid_counts(only_open):
    g = {}
    for (lon, lat), op in shel:
        if only_open and not op: continue
        x, y = fwd(lon, lat); k = (int((x-OX)//250), int((y-OY)//250)); g[k] = g.get(k, 0) + 1
    return g
SH = {False: grid_counts(False), True: grid_counts(True)}
for c in cells: x, y = cell_xy(c['CELL_ID']); c['ix'], c['iy'] = x//250, y//250
def near(c, g, r): return sum(g.get((c['ix']+i, c['iy']+j), 0) for i in range(-r, r+1) for j in range(-r, r+1))
# 03번 결과(sh33)와 같게 세는지 확인
print('3×3 쉼터 수 일치:', sum(near(c, SH[False], 1) == c['sh33'] for c in cells), '/', len(cells))

def qv(vals, p): v = sorted(vals); return v[int(math.ceil((1-p)*len(v)))-1]   # 상위 p 경계값
# 공개 파일의 값은 반올림돼 있어(온도 0.1℃, 인구 1명) 경계에서 동점이 생긴다.
# 그래서 상위 20%는 02·03번이 원값으로 정한 hot·top20 표시를 그대로 쓰고, 10·30%는 순위로 위에서부터 자른다.
# (11.30) 취약성은 고령 '비율'(ratio, %) 기준. 비율은 00시 전체 인구 100명 이상인 칸에만 있다(08번).
def top_ids(key, p):
    if p == 0.2: return {c['CELL_ID'] for c in cells if c['hot' if key == 'lst' else 'top20']}
    pool = [c for c in cells if c.get(key) is not None]
    n = round(p*len(pool)); return {c['CELL_ID'] for c in sorted(pool, key=lambda c: -c[key])[:n]}
rows = []; base = None
for p in (0.1, 0.2, 0.3):
    H, O = top_ids('lst', p), top_ids('ratio', p)
    ql = min(c['lst'] for c in cells if c['CELL_ID'] in H); qo = min(c['ratio'] for c in cells if c['CELL_ID'] in O)
    both = [c for c in cells if c['CELL_ID'] in H and c['CELL_ID'] in O]
    for r, nm in ((1, '3×3 (약 750m)'), (2, '5×5 (약 1.25km)')):
        # 3×3은 03번이 원좌표로 센 값(sh33·sh33o)을 쓴다. 공개 파일의 쉼터 좌표는 반올림돼 격자 경계에서 48칸이 1개씩 달라진다
        na = (lambda c: c['sh33']) if r == 1 else (lambda c: near(c, SH[False], r))
        no = (lambda c: c['sh33o']) if r == 1 else (lambda c: near(c, SH[True], r))
        gap_all = {c['CELL_ID'] for c in both if na(c) == 0}
        gap_open = {c['CELL_ID'] for c in both if no(c) == 0}
        rows.append(dict(top=f'{int(p*100)}%', lst_cut=round(ql, 1), old_cut=qo, nb=nm, both=len(both),
                         gap_all=len(gap_all), gap_open=len(gap_open), _ids=gap_open))
        if p == 0.2 and r == 1: base = rows[-1]
# 기준 결과(상위 20%·3×3, 누구나 쓰는 쉼터)의 사각지대 격자가 다른 설정에서도 남는 비율
for r in rows:
    r['keep_base'] = f"{len(base['_ids'] & r['_ids'])}/{len(base['_ids'])}"
print('기준값(20%·3×3):', base['both'], base['gap_all'], base['gap_open'])

# 취약 동(수급자·독거노인 비율) 기준 민감도: 쪽방촌 5곳이 몇 곳 잡히나
dp = [f['properties'] for f in dong]
t = open(f'{S}/dong.js', encoding='utf-8').read(); ds = json.JSONDecoder().raw_decode(t[t.index('D["dong_stats"]=')+16:])[0]
jjd = {(j['gu'], j['dong']) for j in ds['jjokbang']}
weak_rows = []
for p in (0.1, 0.2, 0.3):
    qr = qv([d['recip_r'] for d in dp if d['recip_r'] is not None], p); qs = qv([d['solo_r'] for d in dp if d['solo_r'] is not None], p)
    W = [d for d in dp if d['recip_r'] is not None and (d['recip_r'] >= qr or d['solo_r'] >= qs)]
    caught = sum((d['gu'], d['dong']) in jjd for d in W)
    weak_rows.append(dict(top=f'{int(p*100)}%', recip_cut=qr, solo_cut=qs, weak=len(W), jjok=f'{caught}/5'))

with open(f'{A}/sensitivity.csv', 'w', encoding='utf-8-sig', newline='') as fo:
    w = csv.writer(fo, lineterminator='\n')
    w.writerow(['구분', '상위', '지표면온도 경계(℃)', '고령 비율 경계(%)', '주변 범위', '고온+고령 격자', '쉼터 없음(전체)', '쉼터 없음(누구나 이용)', '기준 사각지대 중 남는 칸'])
    for r in rows: w.writerow(['격자', r['top'], r['lst_cut'], r['old_cut'], r['nb'], r['both'], r['gap_all'], r['gap_open'], r['keep_base']])
    w.writerow([]); w.writerow(['구분', '상위', '수급자 100명당 경계', '독거노인 100명당 경계', '취약 동 수', '쪽방촌 포함'])
    for r in weak_rows: w.writerow(['행정동', r['top'], r['recip_cut'], r['solo_cut'], r['weak'], r['jjok']])
for r in rows: r.pop('_ids')
import os
rd = lambda n: list(csv.DictReader(open(f'{A}/{n}', encoding='utf-8-sig'))) if os.path.exists(f'{A}/{n}') else []
pop = rd('pop_month_compare.csv'); ratio_cmp = rd('ratio_compare.csv')   # 07번(기간·시간대), 09번(머릿수 vs 비율)
open(f'{S}/sens.js', 'w', encoding='utf-8').write('window.D=window.D||{};D["sens"]=' + json.dumps(dict(grid=rows, dong=weak_rows, pop=pop, ratio=ratio_cmp), ensure_ascii=False) + ';')
for r in rows: print(r)
for r in weak_rows: print(r)
