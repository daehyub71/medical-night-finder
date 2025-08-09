"""
API 문제 진단 및 해결 스크립트
"""

import requests
import os
from dotenv import load_dotenv
import xml.etree.ElementTree as ET

load_dotenv()

def test_kakao_pharmacy_search():
    """카카오 약국 검색 상세 테스트"""
    print("=" * 50)
    print("1. 카카오 약국 검색 상세 테스트")
    print("=" * 50)
    
    api_key = os.getenv('KAKAO_API_KEY')
    if not api_key:
        print("❌ 카카오 API 키가 없습니다!")
        return
    
    # 종로구 좌표 (이미지와 동일한 지역)
    lat = 37.5695
    lon = 126.9847
    
    headers = {
        "Authorization": f"KakaoAK {api_key}",
        "KA": "sdk/1.0 os/web origin/localhost"
    }
    
    # 다양한 검색어로 테스트
    search_terms = ["약국", "24시간약국", "온누리약국", "pharmacy"]
    
    for term in search_terms:
        print(f"\n🔍 검색어: '{term}'")
        
        params = {
            "query": term,
            "x": lon,
            "y": lat,
            "radius": 2000,
            "size": 15,
            "sort": "distance"
        }
        
        try:
            response = requests.get(
                "https://dapi.kakao.com/v2/local/search/keyword.json",
                headers=headers,
                params=params,
                timeout=10
            )
            
            print(f"📊 응답 코드: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                places = data.get('documents', [])
                print(f"✅ 검색 결과: {len(places)}개")
                
                for i, place in enumerate(places[:3]):
                    print(f"   {i+1}. {place['place_name']}")
                    print(f"      주소: {place.get('road_address_name', place.get('address_name'))}")
                    print(f"      거리: {place.get('distance')}m")
            else:
                print(f"❌ 실패: {response.text}")
                
        except Exception as e:
            print(f"❌ 오류: {e}")

def test_emergency_hospital_api():
    """응급의료기관 API 상세 테스트"""
    print("\n" + "=" * 50)
    print("2. 응급의료기관 API 상세 테스트")
    print("=" * 50)
    
    public_key = os.getenv('PUBLIC_DATA_SERVICE_KEY')
    if not public_key:
        print("❌ 공공데이터 API 키가 없습니다!")
        print("🔗 발급 방법: https://www.data.go.kr")
        return
    
    # 종로구 좌표
    lat = 37.5695
    lon = 126.9847
    
    # 여러 API 엔드포인트 테스트
    apis = [
        {
            "name": "응급의료기관 정보 조회",
            "url": "http://apis.data.go.kr/B552657/ErmctInfoInqireService/getEmrrmRltmUsefulSckbdInfoInqire",
            "params": {
                'serviceKey': public_key,
                'WGS84_LON': str(lon),
                'WGS84_LAT': str(lat),
                'pageNo': '1',
                'numOfRows': '10'
            }
        },
        {
            "name": "전국 응급의료기관 조회",
            "url": "http://apis.data.go.kr/B552657/ErmctInfoInqireService/getEgytListInfoInqire",
            "params": {
                'serviceKey': public_key,
                'Q0': '서울특별시',
                'Q1': '종로구',
                'pageNo': '1',
                'numOfRows': '10'
            }
        }
    ]
    
    for api in apis:
        print(f"\n🔍 API: {api['name']}")
        print(f"🔗 URL: {api['url']}")
        
        try:
            response = requests.get(api['url'], params=api['params'], timeout=15)
            print(f"📊 응답 코드: {response.status_code}")
            print(f"📊 응답 길이: {len(response.text)} 문자")
            
            if response.status_code == 200:
                try:
                    # XML 파싱
                    root = ET.fromstring(response.text)
                    
                    # 에러 코드 확인
                    result_code = root.find('.//resultCode')
                    result_msg = root.find('.//resultMsg')
                    
                    if result_code is not None:
                        print(f"📋 결과 코드: {result_code.text}")
                        print(f"📋 결과 메시지: {result_msg.text if result_msg is not None else 'N/A'}")
                    
                    # 실제 데이터 확인
                    items = root.findall('.//item')
                    print(f"✅ 검색 결과: {len(items)}개 병원")
                    
                    for i, item in enumerate(items[:3]):
                        name = item.find('dutyName')
                        addr = item.find('dutyAddr')
                        if name is not None:
                            print(f"   {i+1}. {name.text}")
                            if addr is not None:
                                print(f"      주소: {addr.text}")
                    
                    if len(items) > 0:
                        print("✅ API 정상 작동!")
                        return True
                        
                except ET.ParseError as e:
                    print(f"❌ XML 파싱 오류: {e}")
                    print(f"📄 응답 내용 (처음 500자): {response.text[:500]}")
            else:
                print(f"❌ HTTP 오류: {response.text}")
                
        except Exception as e:
            print(f"❌ 요청 오류: {e}")
    
    return False

def suggest_solutions():
    """해결 방안 제시"""
    print("\n" + "=" * 50)
    print("3. 해결 방안")
    print("=" * 50)
    
    print("""
🔧 약국 검색 개선 방안:
1. 카카오 검색어 다양화: "약국", "pharmacy", "24시간약국"
2. 검색 반경 확대: 2km → 3km
3. 카테고리 검색 사용: 카카오 카테고리 코드 활용

🔧 병원 검색 해결 방안:
1. 공공데이터 API 키 재발급
2. 다른 API 엔드포인트 시도
3. 카카오 API로 "병원", "응급실" 검색 병행

🔧 즉시 적용 가능한 개선:
1. 카카오 API만으로도 충분한 결과 제공
2. 병원도 카카오 키워드 검색으로 대체
3. 실시간 운영 상태는 시간 기반 추정 유지
    """)

if __name__ == "__main__":
    print("🔍 API 문제 진단 시작")
    
    # 1. 카카오 약국 검색 테스트
    test_kakao_pharmacy_search()
    
    # 2. 응급의료기관 API 테스트
    hospital_api_works = test_emergency_hospital_api()
    
    # 3. 해결 방안 제시
    suggest_solutions()
    
    print(f"\n📊 진단 완료!")
    print(f"응급의료기관 API: {'✅ 작동' if hospital_api_works else '❌ 문제'}")
