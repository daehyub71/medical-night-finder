"""
공공 API 연동 테스트 스크립트
1. 행정안전부 공휴일 API
2. 응급의료기관 정보 API
"""

import requests
import os
from dotenv import load_dotenv
from datetime import datetime
import xml.etree.ElementTree as ET

# .env 파일 로드
load_dotenv()

# API 키 확인
public_api_key = os.getenv('PUBLIC_DATA_SERVICE_KEY')
print(f"🔑 공공데이터 API 키: {public_api_key[:20]}..." if public_api_key else "❌ API 키 없음")

def test_holiday_api():
    """행정안전부 공휴일 API 테스트"""
    print("\n" + "="*50)
    print("1. 행정안전부 공휴일 API 테스트")
    print("="*50)
    
    if not public_api_key:
        print("❌ 공공데이터 API 키가 없습니다!")
        return False
    
    # 현재 연도/월
    today = datetime.now()
    year = today.year
    month = f"{today.month:02d}"
    
    url = "http://apis.data.go.kr/B090041/openapi/service/SpcdeInfoService/getRestDeInfo"
    params = {
        'serviceKey': public_api_key,
        'pageNo': '1',
        'numOfRows': '100',
        'solYear': str(year),
        'solMonth': month
    }
    
    print(f"🔍 요청 URL: {url}")
    print(f"🔍 요청 파라미터: {params}")
    
    try:
        response = requests.get(url, params=params, timeout=10)
        print(f"📊 응답 코드: {response.status_code}")
        print(f"📊 응답 내용: {response.text[:500]}...")
        
        if response.status_code == 200:
            # XML 파싱
            root = ET.fromstring(response.text)
            
            # 공휴일 추출
            holidays = []
            for item in root.findall('.//item'):
                date_name = item.find('dateName')
                loc_date = item.find('locdate')
                
                if date_name is not None and loc_date is not None:
                    holidays.append({
                        'name': date_name.text,
                        'date': loc_date.text
                    })
            
            print(f"✅ 성공! {year}년 {month}월 공휴일: {len(holidays)}개")
            for holiday in holidays:
                print(f"   - {holiday['date']}: {holiday['name']}")
            
            return True
        else:
            print(f"❌ 실패: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 오류: {e}")
        return False

def test_emergency_hospital_api():
    """응급의료기관 정보 API 테스트"""
    print("\n" + "="*50)
    print("2. 응급의료기관 정보 API 테스트")
    print("="*50)
    
    if not public_api_key:
        print("❌ 공공데이터 API 키가 없습니다!")
        return False
    
    # 서울시청 기준 좌표
    lat = 37.5665
    lon = 126.9780
    
    url = "http://apis.data.go.kr/B552657/ErmctInfoInqireService/getEmrrmRltmUsefulSckbdInfoInqire"
    params = {
        'serviceKey': public_api_key,
        'WGS84_LON': str(lon),
        'WGS84_LAT': str(lat),
        'pageNo': '1',
        'numOfRows': '10'
    }
    
    print(f"🔍 요청 URL: {url}")
    print(f"🔍 요청 파라미터: {params}")
    
    try:
        response = requests.get(url, params=params, timeout=15)
        print(f"📊 응답 코드: {response.status_code}")
        print(f"📊 응답 내용: {response.text[:500]}...")
        
        if response.status_code == 200:
            # XML 파싱
            root = ET.fromstring(response.text)
            
            # 병원 정보 추출
            hospitals = []
            for item in root.findall('.//item'):
                name = item.find('dutyName')
                addr = item.find('dutyAddr')
                tel = item.find('dutyTel1')
                
                if name is not None:
                    hospitals.append({
                        'name': name.text if name.text else '정보없음',
                        'address': addr.text if addr is not None and addr.text else '정보없음',
                        'phone': tel.text if tel is not None and tel.text else '정보없음'
                    })
            
            print(f"✅ 성공! 응급의료기관: {len(hospitals)}개")
            for i, hospital in enumerate(hospitals[:3], 1):
                print(f"   {i}. {hospital['name']}")
                print(f"      주소: {hospital['address']}")
                print(f"      전화: {hospital['phone']}")
            
            return True
        else:
            print(f"❌ 실패: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 오류: {e}")
        return False

if __name__ == "__main__":
    print("🏥 공공 API 연동 테스트")
    
    # 1. 공휴일 API 테스트
    holiday_ok = test_holiday_api()
    
    # 2. 응급의료기관 API 테스트  
    hospital_ok = test_emergency_hospital_api()
    
    print("\n" + "="*50)
    print("📊 테스트 결과 요약")
    print("="*50)
    print(f"공휴일 API: {'✅ 성공' if holiday_ok else '❌ 실패'}")
    print(f"응급의료기관 API: {'✅ 성공' if hospital_ok else '❌ 실패'}")
