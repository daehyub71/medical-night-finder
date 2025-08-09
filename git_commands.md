# Git 명령어 모음 (PowerShell/CMD용)

# 1. 프로젝트 디렉토리로 이동
cd C:\data_analysis\medical-night-finder

# 2. 배포 스크립트 실행
deploy_commands.bat

# 3. GitHub 저장소와 연결 (YOUR_USERNAME을 본인 GitHub 사용자명으로 변경!)
git remote add origin https://github.com/YOUR_USERNAME/medical-night-finder.git
git branch -M main
git push -u origin main

# 이후 파일 수정 시
git add .
git commit -m "Update app features"
git push
