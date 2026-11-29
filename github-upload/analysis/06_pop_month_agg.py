# 06_pop_month_agg.py
# 250m 격자 생활인구 일별 원자료(250_LOCAL_RESD_YYYYMMDD.csv, cp949)에서
# 00시·14시 65세 이상 인구를 격자별로 뽑아 하루 한 줄씩 저장한다(원자료가 커서 하루씩 줄여 둠).
#   사용: python 06_pop_month_agg.py <출력폴더> <원자료.csv> [<원자료.csv> ...]
#   출력: <출력폴더>/day_YYYYMMDD.csv  (CELL_ID, old00_0, old00_15, all00, old14_0, old14_15, all14, star00, n00)
#   old*_0  = ‘*’(3명 이하 비식별)를 0으로,  old*_15 = ‘*’를 1.5로 채운 값 (수업 방식)
import os, sys
import pandas as pd

O = sys.argv[1]; os.makedirs(O, exist_ok=True)
COLS = ['남자 65~69세', '남자 70세 이상', '여자 65~69세', '여자 70세 이상']
for f in sys.argv[2:]:
    day = os.path.basename(f)[-12:-4]
    d = pd.read_csv(f, encoding='cp949', dtype=str, usecols=['일자', '시간', '250M격자', '생활인구합계'] + COLS)
    d['시간'] = d['시간'].str.strip(); d = d[d['시간'].isin(['00', '14'])].copy()
    st = d[COLS].apply(lambda s: s.str.strip() == '*')
    v0 = d[COLS].apply(lambda s: pd.to_numeric(s.str.strip().replace('*', '0'), errors='coerce')).fillna(0)
    v15 = d[COLS].apply(lambda s: pd.to_numeric(s.str.strip().replace('*', '1.5'), errors='coerce')).fillna(0)
    d['o0'] = v0.sum(axis=1); d['o15'] = v15.sum(axis=1); d['star'] = st.sum(axis=1); d['n'] = len(COLS)
    d['all'] = pd.to_numeric(d['생활인구합계'], errors='coerce').fillna(0)
    g = d.groupby(['시간', '250M격자'])[['o0', 'o15', 'all', 'star', 'n']].sum()   # 한 격자가 여러 행정동에 걸치면 합산
    a = g.loc['00'].rename(columns=lambda c: c + '00'); b = g.loc['14'].rename(columns=lambda c: c + '14')
    out = a.join(b, how='outer').fillna(0)
    out = out.rename(columns={'o000': 'old00_0', 'o1500': 'old00_15', 'all00': 'all00', 'o014': 'old14_0', 'o1514': 'old14_15', 'star00': 'star00', 'n00': 'n00'})
    out[['old00_0', 'old00_15', 'all00', 'old14_0', 'old14_15', 'all14', 'star00', 'n00']].round(2).to_csv(f'{O}/day_{day}.csv', index_label='CELL_ID')
    print(day, len(out), 'cells', round(out.old00_0.sum()), round(out.old14_0.sum()))
