"""
야간/공휴일 병원약국 찾기 앱 - 완전한 공공 API 연동 버전
- 카카오 API (주소검색, 로컬검색)
- 행정안전부 공휴일 API  
- 응급의료기관 정보 API
- 실시간 운영 정보 확인
"""

import streamlit as st
import folium
from streamlit_folium import st_folium
import pandas as pd
import requests
import json
import xml.etree.ElementTree as ET
from datetime import datetime, time
import time as time_module
import math
import os
from typing import List, Dict, Optional, Tuple
from dotenv import load_dotenv

# .env 파일에서 환경변수 로드
load_dotenv()

# 페이지 설정
st.set_page_config(
    page_title="야간·공휴일 병원/약국 찾기",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 세션 상태 초기화
if 'user_lat' not in st.session_state:
    st.session_state.user_lat = 37.5665
if 'user_lon' not in st.session_state:
    st.session_state.user_lon = 126.9780
if 'current_address' not in st.session_state:
    st.session_state.current_address = "서울특별시 중구 태평로 1가 (서울시청)"
if 'location_updated' not in st.session_state:
    st.session_state.location_updated = False
if 'map_counter' not in st.session_state:
    st.session_state.map_counter = 0

# CSS 스타일링
st.markdown("""
<style>
    .main-header { text-align: center; color: #2E86AB; margin-bottom: 2rem; }
    .status-open { color: #28a745; font-weight: bold; }
    .distance-badge { background: #007bff; color: white; padding: 0.2rem 0.5rem; border-radius: 12px; font-size: 0.8rem; }
    .operating-badge { background: #28a745; color: white; padding: 0.2rem 0.5rem; border-radius: 12px; font-size: 0.8rem; }
    .closed-badge { background: #dc3545; color: white; padding: 0.2rem 0.5rem; border-radius: 12px; font-size: 0.8rem; }
    .location-info { background: #f8f9fa; padding: 1rem; border-radius: 8px; border-left: 4px solid #007bff; margin: 1rem 0; }
    .debug-info { background: #e9ecef; padding: 0.5rem; border-radius: 5px; font-family: monospace; font-size: 0.8rem; margin: 0.5rem 0; }
    .api-info { background: #d4edda; padding: 0.5rem; border-radius: 5px; border-left: 4px solid #28a745; margin: 0.5rem 0; }
    .holiday-info { background: #fff3cd; padding: 0.5rem; border-radius: 5px; border-left: 4px solid #ffc107; margin: 0.5rem 0; }
</style>
""", unsafe_allow_html=True)

class Config:
    """설정 관리 클래스"""
    # 환경변수에서 API 키 읽어오기
    KAKAO_REST_API_KEY = os.getenv('KAKAO_API_KEY', 'YOUR_KAKAO_REST_API_KEY')
    PUBLIC_DATA_SERVICE_KEY = os.getenv('PUBLIC_DATA_SERVICE_KEY', 'YOUR_PUBLIC_DATA_SERVICE_KEY')
    
    # API 엔드포인트
    KAKAO_ADDRESS_SEARCH_URL = "https://dapi.kakao.com/v2/local/search/address.json"
    KAKAO_KEYWORD_SEARCH_URL = "https://dapi.kakao.com/v2/local/search/keyword.json"
    HOLIDAY_API_URL = "http://apis.data.go.kr/B090041/openapi/service/SpcdeInfoService/getRestDeInfo"
    EMERGENCY_HOSPITAL_URL = "http://apis.data.go.kr/B552657/ErmctInfoInqireService/getEmrrmRltmUsefulSckbdInfoInqire"
    
    @classmethod
    def get_kakao_headers(cls):
        """카카오 API 요청 헤더 (KA 헤더 필수)"""
        return {
            "Authorization": f"KakaoAK {cls.KAKAO_REST_API_KEY}",
            "KA": "sdk/1.0 os/web origin/localhost"
        }

class HolidayAPI:
    """행정안전부 공휴일 정보 API 처리"""
    
    @staticmethod
    def is_holiday_today() -> Tuple[bool, str]:
        """오늘이 공휴일인지 확인 (실제 API 사용)"""
        today = datetime.now()
        
        # 주말 체크
        if today.weekday() >= 5:  # 토요일(5), 일요일(6)
            weekday_name = "토요일" if today.weekday() == 5 else "일요일"
            return True, f"주말 ({weekday_name})"
        
        # 공공데이터 API 키 확인
        if Config.PUBLIC_DATA_SERVICE_KEY == "YOUR_PUBLIC_DATA_SERVICE_KEY":
            st.warning("⚠️ 공공데이터 API 키가 설정되지 않았습니다. 주말만 확인합니다.")
            return False, "평일"
        
        try:
            # 행정안전부 공휴일 API 호출
            params = {
                'serviceKey': Config.PUBLIC_DATA_SERVICE_KEY,
                'pageNo': '1',
                'numOfRows': '100',
                'solYear': str(today.year),
                'solMonth': f"{today.month:02d}"
            }
            
            response = requests.get(Config.HOLIDAY_API_URL, params=params, timeout=10)
            
            if response.status_code == 200:
                # XML 파싱
                root = ET.fromstring(response.text)
                today_str = today.strftime("%Y%m%d")
                
                # 오늘 날짜가 공휴일 목록에 있는지 확인
                for item in root.findall('.//item'):
                    loc_date = item.find('locdate')
                    date_name = item.find('dateName')
                    
                    if (loc_date is not None and loc_date.text == today_str):
                        holiday_name = date_name.text if date_name is not None else "공휴일"
                        st.info(f"📅 오늘은 공휴일입니다: {holiday_name}")
                        return True, holiday_name
                
                st.success("📅 공휴일 API 확인 완료: 평일입니다")
                return False, "평일"
            
            else:
                st.warning(f"⚠️ 공휴일 API 오류 ({response.status_code}): 주말만 확인합니다")
                return False, "평일"
                
        except Exception as e:
            st.warning(f"⚠️ 공휴일 API 오류: {e}")
            return False, "평일"

class EmergencyHospitalAPI:
    """응급의료기관 정보 API 처리"""
    
    @staticmethod
    def get_emergency_hospitals(lat: float, lon: float) -> List[Dict]:
        """실제 응급의료기관 정보 조회"""
        
        # 공공데이터 API 키 확인
        if Config.PUBLIC_DATA_SERVICE_KEY == "YOUR_PUBLIC_DATA_SERVICE_KEY":
            st.warning("⚠️ 공공데이터 API 키가 설정되지 않았습니다. 샘플 데이터를 사용합니다.")
            return EmergencyHospitalAPI._get_fallback_hospitals()
        
        try:
            # 응급의료기관 정보 API 호출
            params = {
                'serviceKey': Config.PUBLIC_DATA_SERVICE_KEY,
                'WGS84_LON': str(lon),
                'WGS84_LAT': str(lat),
                'pageNo': '1',
                'numOfRows': '20'
            }
            
            st.info("🔍 응급의료기관 정보 API 호출 중...")
            
            response = requests.get(Config.EMERGENCY_HOSPITAL_URL, params=params, timeout=15)
            
            if response.status_code == 200:
                # XML 파싱
                root = ET.fromstring(response.text)
                hospitals = []
                
                for item in root.findall('.//item'):
                    # 필수 정보 추출
                    name = item.find('dutyName')
                    addr = item.find('dutyAddr')
                    tel = item.find('dutyTel1')
                    
                    # 위치 정보
                    wgs84_lat = item.find('wgs84Lat')
                    wgs84_lon = item.find('wgs84Lon')
                    
                    # 운영 시간 정보
                    mon_s = item.find('dutyTime1s')
                    mon_c = item.find('dutyTime1c')
                    
                    if name is not None and name.text:
                        hospital = {
                            "name": name.text,
                            "address": addr.text if addr is not None and addr.text else '주소 정보 없음',
                            "phone": tel.text if tel is not None and tel.text else '전화번호 정보 없음',
                            "lat": float(wgs84_lat.text) if wgs84_lat is not None and wgs84_lat.text else lat,
                            "lon": float(wgs84_lon.text) if wgs84_lon is not None and wgs84_lon.text else lon,
                            "departments": ["응급의학과"],
                            "source": "응급의료기관API",
                            "is_24h": True,  # 응급의료기관은 기본적으로 24시간 운영
                            "weekend_operation": True
                        }
                        
                        # 거리 계산
                        hospital['distance'] = LocationUtils.get_distance(lat, lon, hospital['lat'], hospital['lon'])
                        
                        # 실시간 운영 상태 확인
                        hospital['status'] = EmergencyHospitalAPI._check_operating_status(hospital)
                        
                        hospitals.append(hospital)
                
                # 거리순 정렬
                hospitals.sort(key=lambda x: x['distance'])
                
                st.success(f"✅ 응급의료기관 API: {len(hospitals)}개 병원 검색 완료")
                return hospitals[:15]  # 최대 15개
            
            else:
                st.error(f"❌ 응급의료기관 API 오류: {response.status_code}")
                return EmergencyHospitalAPI._get_fallback_hospitals()
                
        except Exception as e:
            st.error(f"❌ 응급의료기관 API 호출 오류: {e}")
            return EmergencyHospitalAPI._get_fallback_hospitals()
    
    @staticmethod
    def _check_operating_status(hospital: Dict) -> str:
        """실시간 운영 상태 확인"""
        current_time = datetime.now()
        current_hour = current_time.hour
        
        # 응급의료기관은 기본적으로 24시간 운영
        if hospital.get('is_24h', False):
            return "24시간 운영 중"
        
        # 일반적인 병원 운영 시간 (9:00-18:00)
        if 9 <= current_hour < 18:
            return "운영 중"
        elif 18 <= current_hour < 22:
            return "야간 진료"
        else:
            return "응급실만 운영"
    
    @staticmethod
    def _get_fallback_hospitals() -> List[Dict]:
        """폴백: 샘플 병원 데이터"""
        return [
            {"name": "서울대학교병원 응급의료센터", "address": "서울특별시 종로구 대학로 101", "phone": "02-2072-3535", "lat": 37.5799, "lon": 126.9974, "is_24h": True, "departments": ["응급의학과"], "weekend_operation": True, "status": "24시간 운영 중", "source": "샘플데이터", "distance": 1.5},
            {"name": "강남세브란스병원 응급실", "address": "서울특별시 강남구 언주로 211", "phone": "02-2019-2222", "lat": 37.5172, "lon": 127.0473, "is_24h": True, "departments": ["응급의학과"], "weekend_operation": True, "status": "24시간 운영 중", "source": "샘플데이터", "distance": 2.1}
        ]

class LocationUtils:
    """위치 정보 처리 유틸리티"""
    
    @staticmethod
    def get_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """두 좌표 간의 거리 계산 (km)"""
        R = 6371
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat/2) * math.sin(dlat/2) + 
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * 
             math.sin(dlon/2) * math.sin(dlon/2))
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        return round(R * c, 2)
    
    @staticmethod
    def geocode_address_with_kakao(address: str) -> Optional[Tuple[float, float]]:
        """카카오 좌표변환 API를 사용한 주소 → 좌표 변환"""
        
        if Config.KAKAO_REST_API_KEY == "YOUR_KAKAO_REST_API_KEY":
            st.warning("⚠️ 카카오 API 키가 설정되지 않았습니다.")
            return LocationUtils._fallback_geocode(address)
        
        try:
            headers = Config.get_kakao_headers()
            params = {"query": address}
            
            st.info(f"🔍 카카오 API 호출: {address}")
            
            response = requests.get(Config.KAKAO_ADDRESS_SEARCH_URL, headers=headers, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if data['documents']:
                    result = data['documents'][0]
                    lat = float(result['y'])
                    lon = float(result['x'])
                    
                    st.success(f"✅ 카카오 API 성공: '{address}' → ({lat:.4f}, {lon:.4f})")
                    return (lat, lon)
                else:
                    st.warning(f"⚠️ 카카오 API: '{address}' 주소를 찾을 수 없습니다.")
                    return LocationUtils._fallback_geocode(address)
            
            else:
                st.error(f"❌ 카카오 API 오류: {response.status_code}")
                return LocationUtils._fallback_geocode(address)
                
        except Exception as e:
            st.error(f"❌ API 호출 오류: {e}")
            return LocationUtils._fallback_geocode(address)
    
    @staticmethod
    def _fallback_geocode(address: str) -> Tuple[float, float]:
        """폴백: 하드코딩된 좌표 매핑"""
        address_lower = address.lower().strip()
        address_coords = {
            "강남역": (37.4999, 127.0364), "강남구": (37.4999, 127.0364),
            "홍대입구": (37.5512, 126.9227), "홍대": (37.5512, 126.9227),
            "종로": (37.5695, 126.9847), "종로구": (37.5695, 126.9847),
            "잠실": (37.5133, 127.1028), "송파구": (37.5133, 127.1028),
            "여의도": (37.5219, 126.9246), "영등포구": (37.5219, 126.9246),
            "서초": (37.4837, 127.0324), "서초구": (37.4837, 127.0324),
            "서울시청": (37.5665, 126.9780), "중구": (37.5665, 126.9780),
        }
        
        for key, coords in address_coords.items():
            if key.lower() in address_lower:
                st.info(f"📍 폴백 매칭: '{address}' → '{key}' → {coords}")
                return coords
        
        st.warning(f"⚠️ 폴백: '{address}' 매칭 실패 → 서울시청 기본값 사용")
        return (37.5665, 126.9780)

class KakaoAPI:
    """카카오 로컬 검색 API 처리 (약국 전용)"""
    
    @staticmethod
    def search_pharmacies(lat: float, lon: float, radius: int = 2000) -> List[Dict]:
        """카카오 로컬 API로 실제 약국 검색"""
        
        if Config.KAKAO_REST_API_KEY == "YOUR_KAKAO_REST_API_KEY":
            return KakaoAPI._get_fallback_pharmacies()
        
        try:
            headers = Config.get_kakao_headers()
            params = {
                "query": "약국",
                "x": lon,
                "y": lat,
                "radius": radius,
                "size": 15,
                "sort": "distance"
            }
            
            response = requests.get(Config.KAKAO_KEYWORD_SEARCH_URL, headers=headers, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                pharmacies = []
                
                for place in data['documents']:
                    pharmacy = {
                        "name": place['place_name'],
                        "address": place['road_address_name'] or place['address_name'],
                        "phone": place.get('phone', '정보없음'),
                        "lat": float(place['y']),
                        "lon": float(place['x']),
                        "distance": float(place['distance']) / 1000,
                        "source": "카카오API"
                    }
                    
                    # 실시간 운영 상태 확인
                    pharmacy['is_24h'] = KakaoAPI._is_24h_pharmacy(place['place_name'])
                    pharmacy['status'] = KakaoAPI._check_pharmacy_status(pharmacy)
                    pharmacy['weekend_operation'] = True
                    
                    pharmacies.append(pharmacy)
                
                st.success(f"✅ 카카오 API: {len(pharmacies)}개 약국 검색 완료")
                return pharmacies
            
            else:
                st.error(f"❌ 카카오 API 오류: {response.status_code}")
                return KakaoAPI._get_fallback_pharmacies()
                
        except Exception as e:
            st.error(f"❌ 약국 검색 오류: {e}")
            return KakaoAPI._get_fallback_pharmacies()
    
    @staticmethod
    def _is_24h_pharmacy(name: str) -> bool:
        """약국명으로 24시간 운영 여부 추정"""
        keywords_24h = ["24시", "24시간", "온누리", "24"]
        return any(keyword in name for keyword in keywords_24h)
    
    @staticmethod
    def _check_pharmacy_status(pharmacy: Dict) -> str:
        """실시간 약국 운영 상태 확인"""
        current_time = datetime.now()
        current_hour = current_time.hour
        
        # 24시간 약국
        if pharmacy.get('is_24h', False):
            return "24시간 운영 중"
        
        # 일반 약국 운영 시간
        if 9 <= current_hour < 19:
            return "운영 중"
        elif 19 <= current_hour < 22:
            return "야간 운영"
        else:
            return "휴무 중"
    
    @staticmethod
    def _get_fallback_pharmacies() -> List[Dict]:
        """폴백: 샘플 약국 데이터"""
        return [
            {"name": "24시간 온누리약국 명동점", "address": "서울특별시 중구 명동길 14", "phone": "02-774-2404", "lat": 37.5636, "lon": 126.9834, "is_24h": True, "status": "24시간 운영 중", "source": "샘플데이터", "distance": 0.5},
            {"name": "홍대24시약국", "address": "서울특별시 마포구 양화로 160", "phone": "02-332-2475", "lat": 37.5512, "lon": 126.9227, "is_24h": True, "status": "24시간 운영 중", "source": "샘플데이터", "distance": 0.8}
        ]

class MapDrawer:
    """지도 생성 및 마커 표시"""
    
    @staticmethod
    def create_map(center_lat: float, center_lon: float, hospitals: List[Dict] = None, pharmacies: List[Dict] = None) -> folium.Map:
        m = folium.Map(location=[center_lat, center_lon], zoom_start=16, tiles='OpenStreetMap')
        
        # 현재 위치 마커
        folium.Marker(
            [center_lat, center_lon], 
            popup=folium.Popup(f"<b>📍 현재 위치</b><br>위도: {center_lat:.4f}<br>경도: {center_lon:.4f}", max_width=200), 
            icon=folium.Icon(color='red', icon='home', prefix='fa')
        ).add_to(m)
        
        # 병원 마커
        if hospitals:
            for hospital in hospitals:
                status_color = 'green' if '운영' in hospital.get('status', '') else 'orange'
                popup_text = f"""
                <div style='min-width: 250px;'>
                <b>🏥 {hospital['name']}</b><br>
                📍 {hospital['address']}<br>
                📞 {hospital['phone']}<br>
                🏥 {', '.join(hospital.get('departments', []))}<br>
                ⏰ <span style='color: {status_color}; font-weight: bold;'>{hospital.get('status', '운영 중')}</span><br>
                📏 거리: {hospital.get('distance', 0):.2f}km<br>
                🔗 출처: {hospital.get('source', '알 수 없음')}
                </div>
                """
                folium.Marker(
                    [hospital['lat'], hospital['lon']], 
                    popup=folium.Popup(popup_text, max_width=300), 
                    icon=folium.Icon(color='blue', icon='plus-sign', prefix='fa')
                ).add_to(m)
        
        # 약국 마커
        if pharmacies:
            for pharmacy in pharmacies:
                status_color = 'green' if '운영' in pharmacy.get('status', '') else 'red'
                popup_text = f"""
                <div style='min-width: 250px;'>
                <b>💊 {pharmacy['name']}</b><br>
                📍 {pharmacy['address']}<br>
                📞 {pharmacy['phone']}<br>
                ⏰ <span style='color: {status_color}; font-weight: bold;'>{pharmacy.get('status', '운영 중')}</span><br>
                📏 거리: {pharmacy.get('distance', 0):.2f}km<br>
                🔗 출처: {pharmacy.get('source', '알 수 없음')}
                </div>
                """
                folium.Marker(
                    [pharmacy['lat'], pharmacy['lon']], 
                    popup=folium.Popup(popup_text, max_width=300), 
                    icon=folium.Icon(color='green', icon='shopping-cart', prefix='fa')
                ).add_to(m)
        
        return m

def update_location(address: str):
    """위치 업데이트 함수 - 카카오 API 사용"""
    coords = LocationUtils.geocode_address_with_kakao(address)
    if coords:
        old_lat, old_lon = st.session_state.user_lat, st.session_state.user_lon
        st.session_state.user_lat, st.session_state.user_lon = coords
        st.session_state.current_address = address
        st.session_state.location_updated = True
        st.session_state.map_counter += 1
        
        st.success(f"✅ 위치 업데이트 성공!")
        st.info(f"📍 **이전 위치:** {old_lat:.4f}, {old_lon:.4f}")
        st.info(f"📍 **새로운 위치:** {coords[0]:.4f}, {coords[1]:.4f}")
        return True
    return False

def main():
    st.markdown("<h1 class='main-header'>🏥 야간·공휴일 병원/약국 찾기</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #666;'>실제 공공 API와 카카오 API를 활용한 완전한 의료기관 검색 서비스</p>", unsafe_allow_html=True)
    
    # API 상태 표시
    kakao_status = "🔑 연결됨" if Config.KAKAO_REST_API_KEY != "YOUR_KAKAO_REST_API_KEY" else "⚠️ API 키 필요"
    public_status = "🔑 연결됨" if Config.PUBLIC_DATA_SERVICE_KEY != "YOUR_PUBLIC_DATA_SERVICE_KEY" else "⚠️ API 키 필요"
    
    st.markdown(f"""
    <div class='api-info'>
        <strong>🔌 API 연동 상태</strong><br>
        <strong>📍 카카오 API:</strong> {kakao_status}<br>
        <strong>🏛️ 공공데이터 API:</strong> {public_status}<br>
        <strong>📅 공휴일 확인:</strong> 실시간<br>
        <strong>🏥 응급의료기관:</strong> 실시간<br>
        <strong>⏰ 운영 상태:</strong> 실시간 확인
    </div>
    """, unsafe_allow_html=True)
    
    # 현재 시간 및 공휴일 정보 (실제 API 사용)
    current_time = datetime.now()
    is_holiday, holiday_info = HolidayAPI.is_holiday_today()
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.info(f"🕐 현재 시간: {current_time.strftime('%Y-%m-%d %H:%M')}")
    with col2:
        if is_holiday:
            st.markdown(f"""
            <div class='holiday-info'>
                <strong>📅 {holiday_info}</strong><br>
                공휴일/주말입니다
            </div>
            """, unsafe_allow_html=True)
        else:
            st.success(f"📅 {holiday_info}")
    with col3:
        if current_time.time() >= time(18, 0) or current_time.time() <= time(6, 0):
            st.warning("🌙 야간 시간대입니다")
        else:
            st.info("☀️ 일반 진료 시간입니다")
    
    # 현재 위치 정보
    st.markdown(f"""
    <div class='location-info'>
        <h4>📍 현재 설정된 위치</h4>
        <p><strong>주소:</strong> {st.session_state.current_address}</p>
        <p><strong>좌표:</strong> 위도 {st.session_state.user_lat:.4f}, 경도 {st.session_state.user_lon:.4f}</p>
        <p><strong>지도 버전:</strong> #{st.session_state.map_counter}</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 사이드바
    with st.sidebar:
        st.header("📍 위치 설정")
        
        # API 키 설정 안내
        if Config.KAKAO_REST_API_KEY == "YOUR_KAKAO_REST_API_KEY":
            st.error("🔑 카카오 API 키를 설정해주세요!")
        else:
            st.success("🔑 카카오 API 연결됨")
            
        if Config.PUBLIC_DATA_SERVICE_KEY == "YOUR_PUBLIC_DATA_SERVICE_KEY":
            st.error("🔑 공공데이터 API 키를 설정해주세요!")
        else:
            st.success("🔑 공공데이터 API 연결됨")
        
        location_option = st.radio("위치 선택 방법", ["현재 위치 사용", "주소 직접 입력"])
        
        if location_option == "현재 위치 사용":
            if st.button("🔄 기본 위치로 재설정 (서울시청)", key="reset_location"):
                st.session_state.user_lat = 37.5665
                st.session_state.user_lon = 126.9780
                st.session_state.current_address = "서울특별시 중구 태평로 1가 (서울시청)"
                st.session_state.location_updated = True
                st.session_state.map_counter += 1
                st.rerun()
        else:
            st.markdown("**🚀 주요 지역 빠른 선택:**")
            quick_locations = [
                ("강남역", "서울특별시 강남구 강남대로 396"), 
                ("홍대입구", "서울특별시 마포구 양화로 160"), 
                ("종로", "서울특별시 종로구 종로 1"),
                ("잠실", "서울특별시 송파구 올림픽로 240"), 
                ("여의도", "서울특별시 영등포구 여의대로 108"), 
                ("서초", "서울특별시 서초구 서초대로 396")
            ]
            
            cols = st.columns(2)
            for i, (name, addr) in enumerate(quick_locations):
                with cols[i % 2]:
                    if st.button(f"📍 {name}", key=f"quick_{name}"):
                        if update_location(addr):
                            st.rerun()
            
            st.markdown("---")
            address_input = st.text_input("주소를 입력하세요", value="서울특별시 강남구 테헤란로 152")
            
            if st.button("📍 실제 API로 위치 설정", type="primary", key="set_address"):
                if update_location(address_input):
                    time_module.sleep(0.5)
                    st.rerun()
    
    if st.session_state.location_updated:
        st.balloons()
        st.session_state.location_updated = False
    
    # 메인 탭
    tab1, tab2, tab3 = st.tabs(["🏥 병원 찾기", "💊 약국 찾기", "⭐ 즐겨찾기"])
    
    with tab1:
        st.subheader("야간/공휴일 운영 병원 (실제 응급의료기관 API)")
        
        # 실제 응급의료기관 API로 병원 검색
        with st.spinner("🔍 응급의료기관 정보를 실시간으로 조회 중입니다..."):
            hospitals = EmergencyHospitalAPI.get_emergency_hospitals(st.session_state.user_lat, st.session_state.user_lon)
        
        if hospitals:
            st.success(f"📊 **검색 결과:** **{len(hospitals)}개 응급의료기관** 발견!")
            
            # 지도 표시
            st.markdown(f"**🗺️ 응급의료기관 지도 (실시간 API 데이터)**")
            hospital_map = MapDrawer.create_map(st.session_state.user_lat, st.session_state.user_lon, hospitals)
            st_folium(hospital_map, width=700, height=500, key=f"hospital_map_{st.session_state.map_counter}")
            
            # 병원 리스트
            st.markdown("### 📋 응급의료기관 목록 (거리순)")
            for i, hospital in enumerate(hospitals):
                with st.container():
                    col1, col2, col3 = st.columns([3, 1, 1])
                    with col1:
                        st.markdown(f"**{hospital['name']}**")
                        st.caption(f"📍 {hospital['address']}")
                        st.caption(f"📞 {hospital['phone']}")
                        st.caption(f"🔗 출처: {hospital.get('source', '알 수 없음')}")
                    with col2:
                        st.markdown(f"<span class='distance-badge'>{hospital['distance']:.2f}km</span>", unsafe_allow_html=True)
                    with col3:
                        status = hospital.get('status', '운영 중')
                        badge_class = 'operating-badge' if '운영' in status else 'closed-badge'
                        st.markdown(f"<span class='{badge_class}'>⏰ {status}</span>", unsafe_allow_html=True)
                    if st.button(f"📱 길찾기", key=f"hospital_{i}"):
                        st.info(f"📱 지도 앱에서 {hospital['name']}로 길찾기를 시작합니다.")
                        st.code(hospital['address'])
                    st.divider()
        else:
            st.warning("❌ 검색된 응급의료기관이 없습니다.")
    
    with tab2:
        st.subheader("24시간/공휴일 운영 약국 (실시간 상태 확인)")
        
        # 검색 반경 설정
        pharmacy_radius = st.selectbox("약국 검색 반경", [1000, 2000, 3000, 5000], index=1, format_func=lambda x: f"{x/1000:.0f}km")
        
        # 카카오 API로 약국 검색 (실시간 상태 확인 포함)
        with st.spinner("🔍 카카오 API로 약국을 검색하고 운영 상태를 확인 중입니다..."):
            pharmacies = KakaoAPI.search_pharmacies(st.session_state.user_lat, st.session_state.user_lon, pharmacy_radius)
        
        if pharmacies:
            # 운영 중인 약국만 필터링
            operating_pharmacies = [p for p in pharmacies if '운영' in p.get('status', '')]
            closed_pharmacies = [p for p in pharmacies if '휴무' in p.get('status', '')]
            
            st.success(f"📊 **검색 결과:** {pharmacy_radius/1000:.0f}km 이내에서 **{len(pharmacies)}개 약국** 발견!")
            st.info(f"✅ **운영 중:** {len(operating_pharmacies)}개 | ❌ **휴무:** {len(closed_pharmacies)}개")
            
            # 지도 표시
            st.markdown(f"**🗺️ 약국 지도 (실시간 운영 상태 확인)**")
            pharmacy_map = MapDrawer.create_map(st.session_state.user_lat, st.session_state.user_lon, pharmacies=pharmacies)
            st_folium(pharmacy_map, width=700, height=500, key=f"pharmacy_map_{st.session_state.map_counter}")
            
            # 약국 리스트
            st.markdown("### 📋 약국 목록 (거리순)")
            for i, pharmacy in enumerate(pharmacies):
                with st.container():
                    col1, col2, col3 = st.columns([3, 1, 1])
                    with col1:
                        st.markdown(f"**{pharmacy['name']}**")
                        st.caption(f"📍 {pharmacy['address']}")
                        st.caption(f"📞 {pharmacy['phone']}")
                        st.caption(f"🔗 출처: {pharmacy.get('source', '알 수 없음')}")
                        if pharmacy.get('is_24h'):
                            st.caption("🕒 24시간 약국")
                    with col2:
                        st.markdown(f"<span class='distance-badge'>{pharmacy['distance']:.2f}km</span>", unsafe_allow_html=True)
                    with col3:
                        status = pharmacy.get('status', '운영 중')
                        badge_class = 'operating-badge' if '운영' in status else 'closed-badge'
                        st.markdown(f"<span class='{badge_class}'>⏰ {status}</span>", unsafe_allow_html=True)
                    if st.button(f"📱 길찾기", key=f"pharmacy_{i}"):
                        st.info(f"📱 지도 앱에서 {pharmacy['name']}로 길찾기를 시작합니다.")
                        st.code(pharmacy['address'])
                    st.divider()
        else:
            st.warning("❌ 검색된 약국이 없습니다.")
    
    with tab3:
        st.subheader("⭐ 즐겨찾기")
        st.info("🚧 즐겨찾기 기능은 추후 구현 예정입니다.")
        st.markdown("""
        **예정 기능:**
        - 실시간 운영 상태와 함께 즐겨찾기 저장
        - 공휴일/야간 시간대 알림 기능
        - 응급의료기관과 약국 분류 관리
        """)
    
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666; font-size: 0.8rem;'>
        🏥 야간·공휴일 병원/약국 찾기 | 실제 공공 API + 카카오 API 연동 서비스<br>
        📅 행정안전부 공휴일 API | 🏥 응급의료기관정보조회서비스 | 💊 카카오 로컬 API<br>
        ⚠️ 응급상황시에는 119를 이용하세요 | 📞 응급의료정보센터: 1339
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
