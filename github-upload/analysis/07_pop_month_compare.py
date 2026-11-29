# 07_pop_month_compare.py
# (11.30 변경) 고령 '비율'(00시 65세 이상 ÷ 전체, 전체 100명 이상 칸) 상위 20% 기준으로 비교한다.
# 06번이 만든 일별 요약(day_YYYYMMDD.csv)으로 기간·‘*’ 처리·시간대를 바꿔 고온+고령 격자와 쉼터 공백을 다시 센다.
#   사용: python 07_pop_month_compare.py <github-upload 폴더> <일별요약 폴더>
#   출력: analysis/pop_month_compare.csv, analysis/pop_month_cells.csv(격자별 7월 평균)
import csv, glob, json, math, os, sys
import pandas as pd

ROOT, DAYS = sys.argv[1], sys.argv[2]
S = f'{ROOT}/site/data'; A = f'{ROOT}/analysis'
t = open(f'{S}/heat_pop.js', encoding='utf-8').read(); k = 'D["heat_pop"]='
cells = pd.DataFrame([f['properties'] for f in json.JSONDecoder().raw_decode(t[t.index(k)+len(k):])[0]['features']]).set_index('CELL_ID')

files = sorted(glob.glob(f'{DAYS}/day_*.csv'))
day = {os.path.basename(f)[4:12]: pd.read_csv(f, index_col='CELL_ID') for f in files}
print('일수', len(day), min(day), '~', max(day))

def mean(days, col):
    s = sum(day[d][col].reindex(cells.index).fillna(0) for d in days)   # 그날 자료가 없는 격자는 0 (03번과 같은 방식)
    return s/len(days)

MINPOP = 100   # 비율 기준: 00시 전체 생활인구가 이 값 이상인 칸만 (사람이 거의 없는 칸은 비율이 튐)
def run(name, days, col, allcol='all00'):
    old = mean(days, col); allp = mean(days, allcol)
    ratio = (old/allp).where(allp >= MINPOP)
    q = ratio.quantile(0.8); top = ratio >= q
    both = cells.hot & top
    return dict(설정=name, 일수=len(days), 경계_비율=f'{q*100:.1f}%', 고령상위=int(top.sum()), 고온고령=int(both.sum()),
                쉼터없음_전체=int((both & (cells.sh33 == 0)).sum()), 쉼터없음_누구나=int((both & (cells.sh33o == 0)).sum()),
                _gap=set(cells.index[both & (cells.sh33o == 0)]), _both=set(cells.index[both]), _old=old, _all=allp)

wk = [d for d in day if '20260720' <= d <= '20260726']; al = sorted(day)
R = [run('기존: 7일(7.20~26), 00시, ‘*’=0', wk, 'old00_0'),
     run('7월 31일, 00시, ‘*’=0', al, 'old00_0'),
     run('7월 31일, 00시, ‘*’=1.5 (수업 방식)', al, 'old00_15'),
     run('7월 31일, 14시, ‘*’=1.5', al, 'old14_15', 'all14')]
base = R[0]
for r in R:
    r['기존7일과겹침'] = len(r['_both'] & base['_both']); r['기존7일사각지대겹침'] = len(r['_gap'] & base['_gap'])
cols = ['설정', '일수', '경계_비율', '고령상위', '고온고령', '쉼터없음_전체', '쉼터없음_누구나', '기존7일과겹침', '기존7일사각지대겹침']
pd.DataFrame([{c: r[c] for c in cols} for r in R]).to_csv(f'{A}/pop_month_compare.csv', index=False, encoding='utf-8-sig')
for r in R: print({c: r[c] for c in cols})

# 격자별 7월 평균 저장 (00시·14시, ‘*’=1.5) → 사이트 갱신에 사용
out = pd.DataFrame({'old00': R[2]['_old'].round(1), 'all00': R[2]['_all'].round(1), 'old14': R[3]['_old'].round(1), 'all14': R[3]['_all'].round(1)})
out.to_csv(f'{A}/pop_month_cells.csv', encoding='utf-8-sig')
star = sum(day[d]['star00'].sum() for d in al) / sum(day[d]['n00'].sum() for d in al)
print('00시 고령 칸 중 ‘*’ 비율', round(star, 3))
