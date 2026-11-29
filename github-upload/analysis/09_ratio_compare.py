# 09_ratio_compare.py
# 교수님 피드백(11.23): "고령층 '비율'이 상위인 곳을 뽑아라" → 머릿수(명) 기준과 비율(%) 기준을 비교한다.
#   비율 = 00시 65세 이상 생활인구 ÷ 00시 전체 생활인구 (2026년 7월 31일 평균, ‘*’=1.5)
#   사람이 거의 없는 칸은 비율이 크게 튀므로(3명 중 3명 = 100%) 전체 인구 최소 기준(50·100·200명)을 둔다.
#   사용: python 09_ratio_compare.py <github-upload 폴더> <06번 일별요약 폴더>
#   출력: analysis/ratio_compare.csv
import glob, json, os, sys
import pandas as pd

ROOT, DAYS = sys.argv[1], sys.argv[2]; S = f'{ROOT}/site/data'; A = f'{ROOT}/analysis'
def load(name):
    t = open(f'{S}/{name}.js', encoding='utf-8').read(); k = f'D["{name}"]='
    return json.JSONDecoder().raw_decode(t[t.index(k)+len(k):])[0]
feats = load('heat_pop')['features']
cells = pd.DataFrame([f['properties'] for f in feats]).set_index('CELL_ID')

days = sorted(glob.glob(f'{DAYS}/day_*.csv'))
old = sum(pd.read_csv(f, index_col=0)['old00_15'].reindex(cells.index).fillna(0) for f in days) / len(days)
allp = sum(pd.read_csv(f, index_col=0)['all00'].reindex(cells.index).fillna(0) for f in days) / len(days)
cells['old_n'] = old; cells['all_n'] = allp
cells['ratio'] = (old / allp).where(allp > 0)

# 격자 → 행정동 (중심점), 쪽방촌이 있는 동 확인용
dong = load('dong')['features']
t = open(f'{S}/dong.js', encoding='utf-8').read(); stats = json.JSONDecoder().raw_decode(t[t.index('D["dong_stats"]=')+16:])[0]
def pip(x, y, g):
    c = False
    for pl in g['coordinates']:
        for r in pl:
            for i in range(len(r)-1):
                (x1, y1), (x2, y2) = r[i], r[i+1]
                if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: c = not c
    return c
for f in dong:
    xs = [p[0] for pl in f['geometry']['coordinates'] for r in pl for p in r]; ys = [p[1] for pl in f['geometry']['coordinates'] for r in pl for p in r]
    f['bb'] = (min(xs), min(ys), max(xs), max(ys))
dname = {}
for f in feats:
    r = f['geometry']['coordinates'][0]; x = (r[0][0]+r[2][0])/2; y = (r[0][1]+r[2][1])/2
    for d in dong:
        b = d['bb']
        if b[0] <= x <= b[2] and b[1] <= y <= b[3] and pip(x, y, d['geometry']):
            dname[f['properties']['CELL_ID']] = d['properties']['gu'] + ' ' + d['properties']['dong']; break
cells['dong'] = pd.Series(dname)
jj = {j['gu'] + ' ' + j['dong'] for j in stats['jjokbang']}

cnt_top = cells.old_n >= cells.old_n.quantile(0.8)                       # 머릿수 상위 20% (11.29까지의 메인 기준)
base_both = cells.hot & cnt_top; base_gap = base_both & (cells.sh33o == 0)
rows = [dict(기준='머릿수 상위 20% (이전 기준)', 최소인구='-', 경계=f"{cells.old_n[cnt_top].min():.0f}명", 고온고령=int(base_both.sum()),
             쉼터없음_전체=int((base_both & (cells.sh33 == 0)).sum()), 쉼터없음_누구나=int(base_gap.sum()),
             머릿수와겹침='-', 쪽방촌동_고온고령칸=int((base_both & cells.dong.isin(jj)).sum()), 고온고령_평균고령인구=round(cells.old_n[base_both].mean()))]
for mn in (50, 100, 200):
    ok = cells.all_n >= mn
    q = cells.ratio[ok].quantile(0.8); top = ok & (cells.ratio >= q)
    both = cells.hot & top; gap = both & (cells.sh33o == 0)
    rows.append(dict(기준='비율 상위 20%' + (' (지금 지도)' if mn == 100 else ''), 최소인구=f'{mn}명 이상', 경계=f'{q*100:.1f}%', 고온고령=int(both.sum()),
                     쉼터없음_전체=int((both & (cells.sh33 == 0)).sum()), 쉼터없음_누구나=int(gap.sum()),
                     머릿수와겹침=f'{int((both & base_both).sum())}칸 · 사각지대 {int((gap & base_gap).sum())}칸',
                     쪽방촌동_고온고령칸=int((both & cells.dong.isin(jj)).sum()), 고온고령_평균고령인구=round(cells.old_n[both].mean())))
    if mn == 100: sel = (both, gap)
pd.DataFrame(rows).to_csv(f'{A}/ratio_compare.csv', index=False, encoding='utf-8-sig')
for r in rows: print(r)

both, gap = sel
print('\n[비율 기준(100명 이상)에서 새로 잡힌 사각지대가 많은 동]')
print(cells[gap & ~base_gap].dong.value_counts().head(8).to_string())
print('\n[머릿수 기준에만 있고 비율 기준에서 빠진 사각지대가 많은 동]')
print(cells[base_gap & ~gap].dong.value_counts().head(8).to_string())
print('\n쪽방촌 동별 고온+고령 칸(비율 100명):', cells[both & cells.dong.isin(jj)].dong.value_counts().to_dict())
print('전체 00시 고령 비율', round(old.sum()/allp.sum()*100, 1), '%')
