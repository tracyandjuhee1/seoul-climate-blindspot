# 08_update_heat_pop.py
# site/data/heat_pop.js의 고령인구를 7월 31일 평균(00시, ‘*’=1.5)으로 바꾸고 top20·both를 다시 계산한다.
# 14시 평균(old14)도 함께 넣는다. 지표면온도(lst·hot)와 쉼터 수(sh33·sh33o)는 그대로 둔다.
#   사용: python 08_update_heat_pop.py <github-upload 폴더>   (먼저 07번을 돌려 analysis/pop_month_cells.csv를 만든다)
import json, sys
import pandas as pd

ROOT = sys.argv[1]; S = f'{ROOT}/site/data'; A = f'{ROOT}/analysis'
t = open(f'{S}/heat_pop.js', encoding='utf-8').read(); k = 'D["heat_pop"]='
fc = json.JSONDecoder().raw_decode(t[t.index(k)+len(k):])[0]; fs = fc['features']
m = pd.read_csv(f'{A}/pop_month_cells.csv', index_col=0)
ids = [f['properties']['CELL_ID'] for f in fs]
old = m['old00'].reindex(ids).fillna(0); old14 = m['old14'].reindex(ids).fillna(0)
q = old.quantile(0.8)                                   # 07번과 같은 방식(반올림 전 값, 선형 보간)
for f, o, o14 in zip(fs, old, old14):
    p = f['properties']; p['old'] = int(round(o)); p['old14'] = int(round(o14))
    p['top20'] = bool(o >= q); p['both'] = bool(p['hot'] and p['top20'])
both = [f['properties'] for f in fs if f['properties']['both']]
st = dict(q80=round(float(q), 1), top20=sum(f['properties']['top20'] for f in fs), both=len(both),
          both_nosh=sum(p['sh33'] == 0 for p in both), both_noopen=sum(p['sh33o'] == 0 for p in both),
          period='2026.07.01~07.31 (31일)', star='1.5')
print(st)
open(f'{S}/heat_pop.js', 'w', encoding='utf-8').write('window.D=window.D||{};D["heat_pop"]=' + json.dumps(fc, ensure_ascii=False, separators=(',', ':'))
     + ';D["heat_stats"]=' + json.dumps(st, ensure_ascii=False) + ';')
