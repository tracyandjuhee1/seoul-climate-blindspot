# 08_update_heat_pop.py
# site/data/heat_pop.js의 취약성 지표를 7월 31일 평균(00시, ‘*’=1.5)의 고령 '비율'로 바꾸고 top20·both를 다시 계산한다.
#   ratio = 00시 65세 이상 ÷ 00시 전체 생활인구 (%). 전체 100명 미만인 칸은 비율을 계산하지 않는다(값이 튐).
#   old(명)·old14(명)·all(명)도 함께 넣는다. 지표면온도(lst·hot)와 쉼터 수(sh33·sh33o)는 그대로 둔다.
#   사용: python 08_update_heat_pop.py <github-upload 폴더>   (먼저 07번을 돌려 analysis/pop_month_cells.csv를 만든다)
import json, sys
import pandas as pd

MINPOP = 100
ROOT = sys.argv[1]; S = f'{ROOT}/site/data'; A = f'{ROOT}/analysis'
t = open(f'{S}/heat_pop.js', encoding='utf-8').read(); k = 'D["heat_pop"]='
fc = json.JSONDecoder().raw_decode(t[t.index(k)+len(k):])[0]; fs = fc['features']
m = pd.read_csv(f'{A}/pop_month_cells.csv', index_col=0)
ids = [f['properties']['CELL_ID'] for f in fs]
old = m['old00'].reindex(ids).fillna(0); allp = m['all00'].reindex(ids).fillna(0); old14 = m['old14'].reindex(ids).fillna(0)
ratio = (old/allp).where(allp >= MINPOP)
q = ratio.quantile(0.8)                                  # 07번과 같은 방식
for f, o, a, o14, r in zip(fs, old, allp, old14, ratio):
    p = f['properties']; p['old'] = int(round(o)); p['all'] = int(round(a)); p['old14'] = int(round(o14))
    p['ratio'] = None if pd.isna(r) else round(float(r)*100, 1)
    p['top20'] = bool(not pd.isna(r) and r >= q); p['both'] = bool(p['hot'] and p['top20'])
both = [f['properties'] for f in fs if f['properties']['both']]
st = dict(q80=round(float(q)*100, 1), minpop=MINPOP, top20=sum(f['properties']['top20'] for f in fs), both=len(both),
          both_nosh=sum(p['sh33'] == 0 for p in both), both_noopen=sum(p['sh33o'] == 0 for p in both),
          period='2026.07.01~07.31 (31일)', star='1.5', basis='ratio')
print(st)
open(f'{S}/heat_pop.js', 'w', encoding='utf-8').write('window.D=window.D||{};D["heat_pop"]=' + json.dumps(fc, ensure_ascii=False, separators=(',', ':'))
     + ';D["heat_stats"]=' + json.dumps(st, ensure_ascii=False) + ';')
