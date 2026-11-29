// Google Earth Engine: 2026 여름(6~8월) 서울 식생지수(NDVI, 30m)와 나무 덮개(ESA WorldCover, 10m)
// 목적: 250m 격자 "안"에서 어느 거리가 그늘·나무 없이 뜨거운지 보기 (11.23 교수님 피드백: 250m는 너무 크다, 그림자·수목)
// 사용: code.earthengine.google.com 에 붙여넣고 [Run] → 오른쪽 Tasks 탭에서 두 내보내기 [RUN]
var seoul = ee.Geometry.Rectangle([126.76, 37.41, 127.19, 37.72]);

// 1) NDVI: 지표면온도와 같은 Landsat 8/9 장면, 같은 구름 제거 규칙, 여름 중앙값
function prep(img) {
  var qa = img.select('QA_PIXEL');
  var mask = qa.bitwiseAnd(1<<1).eq(0).and(qa.bitwiseAnd(1<<3).eq(0))
    .and(qa.bitwiseAnd(1<<4).eq(0)).and(qa.bitwiseAnd(1<<5).eq(0));
  var sr = img.select(['SR_B4', 'SR_B5']).multiply(0.0000275).add(-0.2);   // 반사율 보정
  return sr.normalizedDifference(['SR_B5', 'SR_B4']).rename('NDVI').updateMask(mask);
}
var col = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
  .merge(ee.ImageCollection('LANDSAT/LC09/C02/T1_L2'))
  .filterBounds(seoul).filterDate('2026-06-01', '2026-09-01')
  .filter(ee.Filter.lt('CLOUD_COVER', 60));
print('장면 수', col.size());
var ndvi = col.map(prep).median().clip(seoul);

// 2) 나무 덮개: ESA WorldCover 10m (2021) 중 'Tree cover'(값 10) = 1, 나머지 = 0
var tree = ee.ImageCollection('ESA/WorldCover/v200').first().select('Map').eq(10).rename('TREE').clip(seoul);

Map.centerObject(seoul, 11);
Map.addLayer(ndvi, {min: 0, max: 0.6, palette: ['d8b365', 'f5f5f5', '5ab4ac', '01665e']}, 'NDVI');
Map.addLayer(tree.selfMask(), {palette: ['1b7837']}, 'Tree cover');

// 지표면온도(Seoul_LST_Summer2026.tif)와 같은 폴더·좌표계로 내보낸다
Export.image.toDrive({image: ndvi, description: 'Seoul_NDVI_Summer2026', folder: 'GEE_exports',
  region: seoul, scale: 30, crs: 'EPSG:5179', maxPixels: 1e9});
Export.image.toDrive({image: tree.toByte(), description: 'Seoul_TreeCover_10m', folder: 'GEE_exports',
  region: seoul, scale: 10, crs: 'EPSG:5179', maxPixels: 1e10});
