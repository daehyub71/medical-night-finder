# 모바일 배포 가이드

## 1. Streamlit Cloud 배포

### requirements.txt 확인
```
streamlit>=1.28.0
streamlit-folium>=0.15.0
folium>=0.14.0
requests>=2.31.0
python-dotenv>=1.0.0
```

### .streamlit/config.toml 생성
```toml
[global]
dataFrameSerialization = "legacy"

[server]
maxUploadSize = 200
enableCORS = true
enableXsrfProtection = true

[browser]
gatherUsageStats = false

[theme]
primaryColor = "#667eea"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f2f6"
textColor = "#262730"
```

## 2. HTTPS 필수 설정

### GPS는 HTTPS에서만 작동
- Streamlit Cloud는 자동으로 HTTPS 제공
- 커스텀 도메인 사용 시 SSL 인증서 필요

## 3. 모바일 최적화

### PWA (Progressive Web App) 설정
manifest.json 파일 생성:

```json
{
  "name": "지금 열린 병원/약국 찾기",
  "short_name": "응급의료",
  "description": "실시간 운영 병원/약국 GPS 검색",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#667eea",
  "theme_color": "#667eea",
  "orientation": "portrait-primary",
  "icons": [
    {
      "src": "icon-192.png",
      "sizes": "192x192",
      "type": "image/png",
      "purpose": "any"
    },
    {
      "src": "icon-512.png", 
      "sizes": "512x512",
      "type": "image/png",
      "purpose": "any"
    }
  ]
}
```

### 모바일 뷰포트 설정
HTML head에 추가:
```html
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
```

## 4. 환경변수 설정

### Streamlit Cloud에서
1. App settings → Advanced settings
2. Environment variables 섹션에 추가:
   - KAKAO_API_KEY = "실제_카카오_API_키"

### 로컬 테스트용 .env 파일
```
KAKAO_API_KEY=your_actual_kakao_api_key_here
```

## 5. 성능 최적화

### GPS 설정 최적화
```javascript
const options = {
    enableHighAccuracy: true,  // 정확도 우선
    timeout: 15000,           // 15초 타임아웃
    maximumAge: 30000         // 30초 캐시
};
```

### 모바일 배터리 고려
```javascript
// 배터리 절약 모드
const lowPowerOptions = {
    enableHighAccuracy: false,
    timeout: 10000,
    maximumAge: 300000  // 5분 캐시
};
```

## 6. 오류 처리

### 위치 권한 거부 시
- 수동 주소 입력으로 대체
- 주요 지역 빠른 선택 제공
- 사용자 안내 메시지 표시

### 네트워크 오류 시
- 캐시된 데이터 사용
- 오프라인 안내 메시지
- 재시도 버튼 제공

## 7. 사용자 경험 개선

### 로딩 상태 표시
- GPS 확인 중 스피너 표시
- 진행률 표시
- 예상 소요 시간 안내

### 모바일 인터페이스
- 터치 친화적 버튼 크기 (44px 이상)
- 스와이프 제스처 지원
- 키보드 호환성

## 8. 배포 체크리스트

- [ ] Kakao API 키 설정 완료
- [ ] HTTPS 인증서 확인
- [ ] 모바일 테스트 완료
- [ ] GPS 권한 테스트
- [ ] 오프라인 시나리오 테스트
- [ ] 성능 최적화 확인
- [ ] 오류 로깅 설정
- [ ] 사용자 피드백 수집 방법 준비

## 9. 모니터링

### 핵심 지표
- GPS 위치 정확도
- API 응답 시간
- 모바일 사용률
- 오류 발생률

### 로그 수집
```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# GPS 사용 로그
logger.info(f"GPS_USED: lat={lat}, accuracy={accuracy}m")
```

## 10. 향후 개선 방향

### Phase 1 (현재)
- GPS 기본 기능
- 실시간 운영 상태

### Phase 2 (예정)
- 백그라운드 위치 업데이트
- 즐겨찾기 동기화
- 푸시 알림

### Phase 3 (장기)
- 오프라인 지도
- 음성 안내
- AR 길찾기
