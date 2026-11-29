# 기후위기의 사각지대
서울 폭염 취약지역과 무더위쉼터의 공간적 불일치 (250m 격자 + 행정동 보완)
스마트시티융합기술세미나(스마트도시데이터분석) 기말 프로젝트

**연구 질문**: 폭염 취약성이 높은 곳에, 어르신이 실제로 기댈 수 있는 대응역량이 있는가?
- RQ1 (위험이 겹치는 곳) 노출(지표면온도)과 민감도(65세 이상 비율)가 동시에 높은 곳은? → 327칸
- RQ2 (제도적 대응) 그곳에서 걸어갈 거리(주변 3×3)에 누구나 쓸 수 있는 쉼터가 있는가? → 목록상 3칸, 실제 47칸이 사각지대
- RQ3 (마지노선) 쉼터가 닿지 않는 그곳에, 언제든 쓸 수 있는 나무 그늘(녹지)은 있는가? → 19칸은 녹지마저 하위 20% (칸 평균 NDVI 0.258 이하)

분석틀: 노출·민감도·대응역량(IPCC 2007; Reid et al. 2009). 상위 20% 분위 중첩(가중치 없음). 사이트: 분석 지도(index.html, 문제→질문→방법→결과→결론), 1부 이야기(story.html), 방법·검증(methods.html: 분석틀·정의·강건성·한계·참고문헌)

> 11.29 팀 결정: 침수는 제외하고 폭염에 집중한다.

## 현재 결과 (11.30, 취약성 = 고령 비율)
- 교수님 피드백(11.23)에 따라 취약성을 고령인구 **비율**(00시 65세 이상 ÷ 00시 전체 생활인구, 전체 100명 이상 칸)로 바꿈
- 고온 상위 20% 2,024칸 ∩ 고령 비율 상위 20%(27.6% 이상) → 327칸. 주변 3×3에 쉼터 없음 3칸, 누구나 이용 가능한 쉼터만 세면 47칸
- 머릿수 기준(이전): 655칸, 3칸 → 84칸. 겹치는 칸 190칸, 사각지대는 25칸만 겹침 (`analysis/ratio_compare.csv`)
- 기간·시간대(`analysis/pop_month_compare.csv`): 7일 → 31일로 늘려도 사각지대 44칸 중 39칸 유지, 14시 기준 370칸·45칸
- 민감도(`analysis/sensitivity.csv`): 상위 10·20·30% 모두 회원제 쉼터를 빼면 빈 곳이 크게 늘어남(0→11, 3→47, 18→122칸). 5×5로 넓히면 0~16칸
- 보완: 주민 100명당 수급자·독거노인 상위 20% 취약 동 116곳. 쪽방촌이 있는 동 5곳 중 4곳 포함
- 250m 칸 안(30m): 칸 안 화소 온도 차이 중앙값 3.0℃(상위 10% 칸 6.6℃ 이상). 고온+고령 칸은 2.3℃로 고르게 뜨거움. 칸 전체는 고온이 아니지만 일부가 45℃ 이상인 고령 비율 상위 칸 10칸(`analysis/lst30_summary.csv`)
- 녹지(NDVI 30m): 서울 격자는 칸 안 나무·풀 화소가 중앙값 50%, 고온+고령 칸은 6.9%. 사각지대 47칸 중 19칸은 녹지도 하위 20% (`analysis/ndvi_summary.csv`)
- 사이트: 분석 지도(index.html), 1부 이야기(story.html), 동네 찾아보기(index.html#finder)

## 구성
- `site/` Cloudflare Pages에 올린 웹페이지 (Leaflet, 가공된 경량 GeoJSON만 포함)
- `gee/` Google Earth Engine 지표면온도 스크립트
- `analysis/` Python 전처리 코드
  - `01_flood_facilities.py` (침수, 제외됨 — 기록용으로만 보관)
  - `02_lst_grid.py` GEE 결과(30m)를 250m 격자 중앙값으로 집계
  - `03_elderly_pop_shelter.py` 00시 65세 이상 생활인구, 고온·고령 교집합, 쉼터 3×3 집계
  - `04_dong_vulnerability.py` 행정동별 수급자·독거노인 비율(주민 100명당) 상위 20% = 취약 동 → 그 안의 고온 격자와 쉼터 3×3 집계, 쪽방촌 5곳 확인. 출력 `site/data/dong.js`, `analysis/dong_vulnerability.csv`
    - 분모: `analysis/pop_2025_kosis.txt` (KOSIS 서울시 등록인구 연령별/동별 DT_201003_A010006, 2025, 계)
  - `05_sensitivity.py` 상위 10·20·30%, 주변 3×3·5×5, 취약 동 기준 민감도. 출력 `analysis/sensitivity.csv`, `site/data/sens.js`
  - `06_pop_month_agg.py` 생활인구 일별 원자료(250_LOCAL_RESD_YYYYMMDD.csv)에서 격자별 00시·14시 65세 이상(‘*’=0, 1.5)을 하루 한 줄로 요약
  - `07_pop_month_compare.py` 기간(7일·31일)·‘*’ 처리·시간대(00시·14시)별 결과 비교 → `pop_month_compare.csv`, 격자별 7월 평균 `pop_month_cells.csv`
  - `08_update_heat_pop.py` `site/data/heat_pop.js`의 취약성을 7월 31일 평균 고령 비율로 갱신(old·all·ratio·old14)
  - `09_ratio_compare.py` 머릿수 기준 vs 비율 기준(최소 인구 50·100·200명) 비교
  - `10_lst30_detail.py` 30m 지표면온도로 250m 칸 안의 온도 차이 집계(`lst30_summary.csv`, `lst30_cells.csv`), 지도용 `site/data/lst30.png` (입력: GEE `Seoul_LST_Summer2026.tif`, 저장소 밖)
  - `11_ndvi_detail.py` 30m NDVI로 격자별 녹지(NDVI 0.4 이상 화소 비율) 집계. 판정 기준은 칸 평균 NDVI 하위 20%(0.258 이하, `bare`), 설명용으로 NDVI 0.4 이상 화소 비율(`green`)(`ndvi_summary.csv`, `ndvi_cells.csv`), 지도용 `site/data/ndvi30.png` (입력: GEE `Seoul_NDVI_Summer2026.tif`, `gee/seoul_ndvi_tree_summer2026.js`)
  - `tiffread.py` GEE GeoTIFF(LZW) 읽기 (rasterio 없이)
  - 실행 순서(외부 GIS 라이브러리 불필요): `06 <요약폴더> <원자료들>` → `07 . <요약폴더>` → `08 .` → `09 . <요약폴더>` → `04 .` → `05 .`

## 원자료 (용량·재배포 문제로 저장소에 포함하지 않음)
- 서울 열린데이터광장: 무더위쉼터(OA-21065), 250m 격자 생활인구(OA-22784, 2026년 6~8월 일별 파일은 팀 구글 드라이브 `250_LOCAL_RESD_2026MM` 폴더)
- 서울시 기본통계: 국민기초생활보장 수급자, 독거노인 현황 (2025, `analysis/`에 포함)
- SGIS 행정동 경계 2025.06.30 (`site/data/bnd_dong_seoul_2025_2Q.*`), 국가 250m 격자(EPSG:5179)
- USGS Landsat 8/9 Collection 2 Level 2 (Google Earth Engine)

좌표계는 모두 EPSG:5179로 통일했다.
