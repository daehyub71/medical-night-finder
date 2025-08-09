"""
카카오 API 401 오류 해결을 위한 테스트 스크립트 (KA 헤더 추가)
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

# 테스트 요청 (KA 헤더 추가)
def test_kakao_api_with_ka_header():
    if not api_key:
        print("❌ API 키가 없습니다!")
        return
    
    # KA 헤더 추가
    headers = {
        "Authorization": f"KakaoAK {api_key}",
        "KA": "sdk/1.0 os/web origin/localhost"
    }
    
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

# 다른 헤더 조합 테스트
def test_different_headers():
    if not api_key:
        return
    
    print("\n" + "="*50)
    print("다른 헤더 조합 테스트")
    print("="*50)
    
    # 방법 1: User-Agent 추가
    headers1 = {
        "Authorization": f"KakaoAK {api_key}",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    # 방법 2: Origin 헤더 추가
    headers2 = {
        "Authorization": f"KakaoAK {api_key}",
        "Origin": "http://localhost:8501"
    }
    
    # 방법 3: Referer 헤더 추가
    headers3 = {
        "Authorization": f"KakaoAK {api_key}",
        "Referer": "http://localhost:8501"
    }
    
    url = "https://dapi.kakao.com/v2/local/search/address.json"
    params = {"query": "서울특별시 강남구 테헤란로 152"}
    
    for i, headers in enumerate([headers1, headers2, headers3], 1):
        print(f"\n🧪 테스트 {i}: {headers}")
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            print(f"📊 응답 코드: {response.status_code}")
            if response.status_code == 200:
                print("✅ 성공!")
                return headers
            else:
                print(f"❌ 실패: {response.text}")
        except Exception as e:
            print(f"❌ 오류: {e}")
    
    return None

if __name__ == "__main__":
    print("1. KA 헤더 테스트")
    test_kakao_api_with_ka_header()
    
    print("\n2. 다른 헤더 조합 테스트")
    test_different_headers()
