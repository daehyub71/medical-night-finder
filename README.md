# 🏥 야간·공휴일 병원/약국 찾기 앱

서울/수도권 직장인을 위한 **야간(18:00~06:00)** 및 **주말/공휴일** 진료 가능한 병원과 약국을 **현위치 또는 사무실 위치 기반**으로 실시간 확인할 수 있는 **모바일 웹 앱**입니다.

## 📋 목차

- [프로젝트 개요](#-프로젝트-개요)
- [주요 기능](#-주요-기능)
- [기술 스택](#-기술-스택)
- [설치 및 실행](#-설치-및-실행)
- [프로젝트 구조](#-프로젝트-구조)
- [API 설정](#-api-설정)
- [사용법](#-사용법)
- [개발 환경 설정](#-개발-환경-설정)
- [배포](#-배포)
- [향후 개선 방향](#-향후-개선-방향)

## 🎯 프로젝트 개요

### 목적
- 야근, 교대근무, 심야 증상으로 인해 일반 진료시간 외에 의료서비스가 필요한 직장인들을 위한 서비스
- 갑작스러운 건강 문제 시 병원/약국 찾기의 스트레스 최소화
- 위치 기반 실시간 운영 정보 제공

### 대상 사용자
- 야근, 교대근무, 야간 근무를 하는 직장인
- 주말/공휴일에도 근무하거나 건강 이상에 대비해야 하는 사용자
- 타지에서 근무 중 갑작스러운 몸살이나 통증을 겪는 직장인

## ✨ 주요 기능

### 🔍 핵심 기능
- **야간/공휴일 병원 검색**: 현재 시간과 요일/날짜 기준으로 운영 중인 병·의원 검색
- **심야/공휴일 약국 검색**: 연중무휴 또는 주말/공휴일 운영하는 약국 표시
- **위치 기반 정렬**: 현위치 또는 입력 위치를 기준으로 거리순 정렬
- **휴일 여부 자동 인식**: 오늘이 공휴일일 경우 병·약국 필터 자동 전환
- **운영시간 확인**: 현재 기준 실시간 영업 여부 표시 (예: '영업 중', '휴무')
- **지도 연동**: Folium 지도 연동으로 길찾기 및 주변 시설 확인

### 🗺 지도 기능
- **인터랙티브 지도**: 병원/약국 위치를 지도에 마커로 표시
- **상세 정보 팝업**: 마커 클릭 시 병원명, 운영시간, 전화번호, 길찾기 링크 제공
- **거리 계산**: 현재 위치에서 각 의료시설까지의 거리 및 예상 이동시간 표시
- **운영 상태 구분**: 24시간 운영, 야간 운영, 일반 운영 등 상태별 아이콘 색상 구분

## 🛠 기술 스택

### Backend
- **Python 3.11+**
- **Streamlit**: 웹 애플리케이션 프레임워크
- **Folium**: 지도 시각화 라이브러리
- **Requests**: HTTP API 통신

### Frontend
- **Streamlit**: 사용자 인터페이스
- **HTML/CSS**: 커스텀 스타일링
- **Folium + Leaflet.js**: 인터랙티브 지도

### External APIs
- **카카오 로컬 API**: 주소 검색 및 좌표 변환
- **공공보건의료포털 API**: 응급의료기관/심야약국 정보
- **행정안전부 API**: 공휴일 정보

### Database
- **SQLite**: 즐겨찾기 및 캐시 데이터 저장 (추후 구현)

## 🚀 설치 및 실행

### 사전 요구사항
- Python 3.11 이상
- pip (Python 패키지 관리자)

### 1. 프로젝트 클론
```bash
git clone https://github.com/your-username/medical-night-finder.git
cd medical-night-finder
```

### 2. 가상환경 생성 및 활성화
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. 의존성 설치
```bash
pip install -r requirements.txt
```

### 4. 환경 변수 설정
```bash
# .env 파일 생성
cp .env.example .env

# .env 파일 편집
KAKAO_API_KEY=your_kakao_api_key
PUBLIC_DATA_SERVICE_KEY=your_public_data_service_key
```

### 5. 애플리케이션 실행
```bash
streamlit run app.py
```

### 6. 브라우저 접속
```
http://localhost:8501
```

## 📁 프로젝트 구조

```
medical-night-finder/
│
├── app.py                  # Streamlit 메인 애플리케이션
├── config.py              # 설정 파일
├── requirements.txt       # 의존성 패키지
├── README.md             # 프로젝트 설명서
├── .env.example          # 환경변수 예시 파일
│
├── api/                  # 외부 API 연동 모듈
│   ├── __init__.py
│   ├── kakao_api.py      # 카카오 로컬 API
│   ├── hospital_api.py   # 병원 정보 API
│   ├── pharmacy_api.py   # 약국 정보 API
│   └── holiday_api.py    # 공휴일 정보 API
│
├── utils/                # 유틸리티 모듈
│   ├── __init__.py
│   ├── geolocation.py    # 위치 정보 처리
│   ├── data_parser.py    # 데이터 파싱
│   └── map_drawer.py     # 지도 생성
│
├── data/                 # 데이터 저장소
│   ├── cache/           # API 응답 캐시
│   └── db/              # SQLite 데이터베이스
│
└── assets/              # 정적 파일
    └── style.css        # 커스텀 CSS
```

## 🔑 API 설정

### 1. 카카오 API 키 발급
1. [카카오 개발자 센터](https://developers.kakao.com/) 접속
2. 애플리케이션 등록
3. **플랫폼 설정** → **Web 플랫폼 추가** → 도메인 등록
4. **제품 설정** → **카카오맵** → **Web** 활성화
5. **앱 키** → **REST API 키** 복사

### 2. 공공데이터포털 API 키 발급
1. [공공데이터포털](https://www.data.go.kr/) 회원가입
2. 다음 API 신청:
   - **응급의료기관정보조회서비스**
   - **공공심야약국정보서비스**
   - **특일정보서비스**
3. 승인 후 **인증키(서비스키)** 복사

### 3. .env 파일 설정
```bash
# .env 파일 내용
KAKAO_API_KEY=your_kakao_rest_api_key
PUBLIC_DATA_SERVICE_KEY=your_public_data_service_key
FLASK_ENV=development
```

## 📱 사용법

### 1. 위치 설정
- **현재 위치 사용**: GPS 기반 자동 위치 설정
- **주소 직접 입력**: 사무실이나 특정 위치 주소 입력

### 2. 병원 찾기
- **야간/공휴일 운영 병원** 탭 선택
- 현재 시간 기준 운영 중인 병원 목록 확인
- 지도에서 병원 위치 및 상세 정보 확인
- 거리순 정렬된 목록에서 적합한 병원 선택

### 3. 약국 찾기
- **24시간/공휴일 운영 약국** 탭 선택
- 심야 및 공휴일 운영 약국 목록 확인
- 지도에서 약국 위치 및 운영 정보 확인

### 4. 상세 정보 확인
- 마커 클릭 시 팝업으로 상세 정보 표시
- **전화 걸기**: 직접 전화 연결
- **길찾기**: 카카오맵 앱으로 길찾기 연결

## 💻 개발 환경 설정

### 개발 모드 실행
```bash
# 디버그 모드로 실행
streamlit run app.py --logger.level debug

# 특정 포트로 실행
streamlit run app.py --server.port 8502
```

### 코드 스타일 (권장)
```bash
# Black 코드 포매터
pip install black
black .

# Flake8 린터
pip install flake8
flake8 .
```

### 테스트 실행
```bash
# pytest 설치 및 실행
pip install pytest
pytest tests/
```

## 🌐 배포

### 1. Streamlit Cloud 배포
1. GitHub 리포지토리에 코드 푸시
2. [Streamlit Cloud](https://streamlit.io/cloud) 접속
3. GitHub 연동 및 앱 배포
4. 환경 변수 설정 (Secrets 메뉴)

### 2. AWS EC2 배포
```bash
# EC2 인스턴스 접속
ssh -i your-key.pem ubuntu@your-ec2-ip

# 프로젝트 설정
git clone your-repo-url
cd medical-night-finder
pip install -r requirements.txt

# systemd 서비스 등록
sudo nano /etc/systemd/system/medical-finder.service

# 서비스 시작
sudo systemctl start medical-finder
sudo systemctl enable medical-finder
```

### 3. Docker 배포
```dockerfile
# Dockerfile 예시
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8501

CMD ["streamlit", "run", "app.py", "--server.address", "0.0.0.0"]
```

## 🔮 향후 개선 방향

### 단기 개선 사항
- **즐겨찾기 기능**: 자주 찾는 병원/약국 저장
- **알림 기능**: 즐겨찾는 병원이 운영 중일 때 푸시 알림
- **리뷰 시스템**: 사용자 후기 및 평점 기능

### 중기 개선 사항
- **병원 혼잡도 정보**: 실시간 대기시간 표시
- **증상 기반 추천**: 간단한 증상 입력 → 적합한 진료과 추천
- **챗봇 연동**: AI 기반 의료상담 서비스

### 장기 개선 사항
- **모바일 앱 개발**: React Native 또는 Flutter 기반
- **전국 확대**: 서울/수도권 외 지역 서비스 확장
- **의료진 연동**: 병원과의 직접 연동 서비스

## 📞 문의 및 지원

### 응급상황 안내
- **응급상황**: 119 (소방서)
- **응급의료정보센터**: 1339
- **중독정보센터**: 1588-7129

### 프로젝트 문의
- **이슈 리포트**: [GitHub Issues](https://github.com/your-repo/issues)
- **기능 제안**: [GitHub Discussions](https://github.com/your-repo/discussions)

## 📄 라이선스

이 프로젝트는 MIT 라이선스 하에 배포됩니다. 자세한 내용은 [LICENSE](LICENSE) 파일을 참조하세요.

## 🙏 감사의 말

- **공공데이터포털**: 응급의료기관 및 약국 정보 제공
- **카카오 개발자**: 지도 및 로컬 검색 API 제공
- **Streamlit**: 빠른 웹 애플리케이션 개발 환경 제공
- **Folium**: 아름다운 지도 시각화 라이브러리 제공

---

**⚠️ 주의사항**: 이 앱의 정보는 참고용이며, 응급상황 시에는 반드시 119를 이용하시기 바랍니다.