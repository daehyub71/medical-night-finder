@echo off
echo ========================================
echo 🚀 GitHub + Streamlit Cloud 배포 스크립트
echo ========================================

echo.
echo 📁 1단계: 필요한 파일들 생성 중...

REM requirements.txt 확인/생성
echo streamlit>=1.28.0 > requirements.txt
echo streamlit-folium>=0.15.0 >> requirements.txt
echo folium>=0.14.0 >> requirements.txt
echo requests>=2.31.0 >> requirements.txt
echo python-dotenv>=1.0.0 >> requirements.txt

REM .gitignore 생성
echo .env > .gitignore
echo __pycache__/ >> .gitignore
echo *.pyc >> .gitignore
echo .venv/ >> .gitignore
echo venv/ >> .gitignore
echo .streamlit/secrets.toml >> .gitignore

REM .env.example 생성
echo KAKAO_API_KEY=your_kakao_api_key_here > .env.example

REM README.md 생성
echo # 지금 열린 병원/약국 찾기 > README.md
echo. >> README.md
echo 🚨 실시간으로 운영 중인 병원과 약국을 GPS 기반으로 찾아주는 모바일 웹앱 >> README.md
echo. >> README.md
echo ## 주요 기능 >> README.md
echo - 📱 GPS 기반 현재 위치 자동 감지 >> README.md
echo - 🏥 실시간 운영 상태 확인 >> README.md
echo - 💊 24시간 약국 우선 표시 >> README.md
echo - 🚨 응급실 정보 제공 >> README.md
echo. >> README.md
echo ## 사용 방법 >> README.md
echo 1. GPS 위치 허용 >> README.md
echo 2. "현재 위치 확인" 버튼 클릭 >> README.md
echo 3. 주변 운영 중인 병원/약국 확인 >> README.md

REM .streamlit 폴더 및 config.toml 생성
if not exist .streamlit mkdir .streamlit
echo [global] > .streamlit\config.toml
echo dataFrameSerialization = "legacy" >> .streamlit\config.toml
echo. >> .streamlit\config.toml
echo [server] >> .streamlit\config.toml
echo maxUploadSize = 200 >> .streamlit\config.toml
echo enableCORS = true >> .streamlit\config.toml
echo enableXsrfProtection = true >> .streamlit\config.toml
echo. >> .streamlit\config.toml
echo [browser] >> .streamlit\config.toml
echo gatherUsageStats = false >> .streamlit\config.toml
echo. >> .streamlit\config.toml
echo [theme] >> .streamlit\config.toml
echo primaryColor = "#667eea" >> .streamlit\config.toml
echo backgroundColor = "#ffffff" >> .streamlit\config.toml
echo secondaryBackgroundColor = "#f0f2f6" >> .streamlit\config.toml
echo textColor = "#262730" >> .streamlit\config.toml

echo ✅ 파일 생성 완료!

echo.
echo 📤 2단계: Git 초기화 및 커밋...

git init
git add .
git commit -m "Initial commit: GPS-enabled hospital/pharmacy finder app"

echo ✅ Git 초기화 완료!

echo.
echo ⚠️  다음 단계를 수동으로 진행하세요:
echo.
echo 1. GitHub에서 새 저장소 생성:
echo    - https://github.com 접속
echo    - New repository 클릭
echo    - 저장소명: medical-night-finder
echo    - Public 선택 후 Create
echo.
echo 2. 아래 명령어 실행 (YOUR_USERNAME을 본인 것으로 변경):
echo    git remote add origin https://github.com/YOUR_USERNAME/medical-night-finder.git
echo    git branch -M main
echo    git push -u origin main
echo.
echo 3. Streamlit Cloud 배포:
echo    - https://share.streamlit.io 접속
echo    - Sign in with GitHub
echo    - New app 클릭
echo    - Repository: YOUR_USERNAME/medical-night-finder
echo    - Main file: app_enhanced_filtered.py
echo    - Advanced settings에서 Secrets 설정:
echo      KAKAO_API_KEY = "실제_API_키"
echo.
echo 📱 완료 후 모바일에서 테스트하세요!

pause
