"""
카카오 API 401 오류 해결을 위한 테스트 스크립트
"""

import requests
import os
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()

# API 키 확인
api_key = os.getenv('KAKAO_API_KEY')
print(f"🔑 현재 API 키: {api_key}")
print(f"🔑 API 키 길이: {len(api_key) if api_key else 0}")

# 테스트 요청
def test_kakao_api():
    if not api_key:
        print("❌ API 키가 없습니다!")
        return
    
    headers = {"Authorization": f"KakaoAK {api_key}"}
    url = "https://dapi.kakao.com/v2/local/search/address.json"
    params = {"query": "서울특별시 강남구 테헤란로 152"}
    
    print(f"🔍 요청 URL: {url}")
    print(f"🔍 요청 헤더: {headers}")
    print(f"🔍 요청 파라미터: {params}")
    
    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        
        print(f"📊 응답 코드: {response.status_code}")
        print(f"📊 응답 헤더: {dict(response.headers)}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 성공! 응답 데이터: {data}")
        else:
            print(f"❌ 실패! 응답 내용: {response.text}")
            
    except Exception as e:
        print(f"❌ 오류 발생: {e}")

if __name__ == "__main__":
    test_kakao_api()
