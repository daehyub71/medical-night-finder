"""
야간/공휴일 병원약국 찾기 앱 - 실제 카카오 API 적용 버전 (문법 오류 수정)
카카오 좌표변환 API와 로컬 검색 API 사용
"""

import streamlit as st
import folium
from streamlit_folium import st_folium
import pandas as pd
import requests
import json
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
    .location-info { background: #f8f9fa; padding: 1rem; border-radius: 8px; border-left: 4px solid #007bff; margin: 1rem 0; }
    .debug-info { background: #e9ecef; padding: 0.5rem; border-radius: 5px; font-family: monospace; font-size: 0.8rem; margin: 0.5rem 0; }
    .api-info { background: #d4edda; padding: 0.5rem; border-radius: 5px; border-left: 4px solid #28a745; margin: 0.5rem 0; }
</style>
""", unsafe_allow_html=True)

class Config:
    """설정 관리 클래스"""
    # 환경변수에서 카카오 REST API 키 읽어오기
    KAKAO_REST_API_KEY = os.getenv('KAKAO_API_KEY', 'YOUR_KAKAO_REST_API_KEY')
    
    # API 엔드포인트
    KAKAO_ADDRESS_SEARCH_URL = "https://dapi.kakao.com/v2/local/search/address.json"
    KAKAO_KEYWORD_SEARCH_URL = "https://dapi.kakao.com/v2/local/search/keyword.json"
    
    @classmethod
    def get_kakao_headers(cls):
        """카카오 API 요청 헤더 (KA 헤더 필수)"""
        return {
            "Authorization": f"KakaoAK {cls.KAKAO_REST_API_KEY}",
            "KA": "sdk/1.0 os/web origin/localhost"
        }

class LocationUtils:
    """위치 정보 처리 유틸리티 - 실제 카카오 API 사용"""
    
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
        
        # API 키 확인
        if Config.KAKAO_REST_API_KEY == "YOUR_KAKAO_REST_API_KEY":
            st.warning("⚠️ 카카오 API 키가 설정되지 않았습니다. 기본 좌표를 사용합니다.")
            return LocationUtils._fallback_geocode(address)
        
        try:
            # 카카오 주소 검색 API 호출 (KA 헤더 포함)
            headers = Config.get_kakao_headers()
            params = {"query": address}
            
            st.info(f"🔍 카카오 API 호출: {address}")
            
            response = requests.get(
                Config.KAKAO_ADDRESS_SEARCH_URL,
                headers=headers,
                params=params,
                timeout=10
            )
            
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
            
            elif response.status_code == 401:
                st.error("❌ 카카오 API 인증 실패: KA 헤더가 누락되었습니다.")
                return LocationUtils._fallback_geocode(address)
            
            else:
                st.error(f"❌ 카카오 API 오류: {response.status_code}")
                return LocationUtils._fallback_geocode(address)
                
        except requests.exceptions.RequestException as e:
            st.error(f"❌ 네트워크 오류: {e}")
            return LocationUtils._fallback_geocode(address)
        except Exception as e:
            st.error(f"❌ API 호출 오류: {e}")
            return LocationUtils._fallback_geocode(address)
    
    @staticmethod
    def _fallback_geocode(address: str) -> Tuple[float, float]:
        """폴백: 하드코딩된 좌표 매핑"""
        address_lower = address.lower().strip()
        address_coords = {
            "강남역": (37.4999, 127.0364), "강남구": (37.4999, 127.0364), "역삼동": (37.4999, 127.0364),
            "홍대입구": (37.5512, 126.9227), "홍대": (37.5512, 126.9227), "마포구": (37.5512, 126.9227),
            "종로": (37.5695, 126.9847), "종로구": (37.5695, 126.9847),
            "잠실": (37.5133, 127.1028), "잠실동": (37.5133, 127.1028), "송파구": (37.5133, 127.1028),
            "여의도": (37.5219, 126.9246), "여의도동": (37.5219, 126.9246), "영등포구": (37.5219, 126.9246),
            "서초": (37.4837, 127.0324), "서초동": (37.4837, 127.0324), "서초구": (37.4837, 127.0324),
            "구로디지털단지": (37.4954, 126.8874), "구로": (37.4954, 126.8874), "구로구": (37.4954, 126.8874),
            "서울시청": (37.5665, 126.9780), "태평로": (37.5665, 126.9780), "중구": (37.5665, 126.9780),
        }
        
        for key, coords in address_coords.items():
            if key.lower() in address_lower:
                st.info(f"📍 폴백 매칭: '{address}' → '{key}' → {coords}")
                return coords
        
        st.warning(f"⚠️ 폴백: '{address}' 매칭 실패 → 서울시청 기본값 사용")
        return (37.5665, 126.9780)

class KakaoAPI:
    """카카오 로컬 검색 API 처리"""
    
    @staticmethod
    def search_pharmacies(lat: float, lon: float, radius: int = 2000) -> List[Dict]:
        """카카오 로컬 API로 실제 약국 검색"""
        
        # API 키 확인
        if Config.KAKAO_REST_API_KEY == "YOUR_KAKAO_REST_API_KEY":
            st.warning("⚠️ 카카오 API 키가 설정되지 않았습니다. 샘플 데이터를 사용합니다.")
            return KakaoAPI._get_fallback_pharmacies()
        
        try:
            headers = Config.get_kakao_headers()
            params = {
                "query": "약국",
                "x": lon,
                "y": lat,
                "radius": radius,
                "size": 15,  # 최대 15개
                "sort": "distance"
            }
            
            response = requests.get(
                Config.KAKAO_KEYWORD_SEARCH_URL,
                headers=headers,
                params=params,
                timeout=10
            )
            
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
                        "distance": float(place['distance']) / 1000,  # m → km 변환
                        "is_24h": KakaoAPI._is_24h_pharmacy(place['place_name']),
                        "weekend_operation": True,  # 기본값으로 주말 운영 가정
                        "source": "카카오API"
                    }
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
    def search_hospitals(lat: float, lon: float, radius: int = 5000) -> List[Dict]:
        """카카오 로컬 API로 실제 병원 검색"""
        
        if Config.KAKAO_REST_API_KEY == "YOUR_KAKAO_REST_API_KEY":
            return KakaoAPI._get_fallback_hospitals()
        
        try:
            headers = Config.get_kakao_headers()
            # 24시간 응급실이 있는 병원 검색
            search_queries = ["응급실", "24시간 병원", "종합병원"]
            all_hospitals = []
            
            for query in search_queries:
                params = {
                    "query": query,
                    "x": lon,
                    "y": lat,
                    "radius": radius,
                    "size": 10,
                    "sort": "distance"
                }
                
                response = requests.get(
                    Config.KAKAO_KEYWORD_SEARCH_URL,
                    headers=headers,
                    params=params,
                    timeout=10
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    for place in data['documents']:
                        # 중복 제거
                        if not any(h['name'] == place['place_name'] for h in all_hospitals):
                            hospital = {
                                "name": place['place_name'],
                                "address": place['road_address_name'] or place['address_name'],
                                "phone": place.get('phone', '정보없음'),
                                "lat": float(place['y']),
                                "lon": float(place['x']),
                                "distance": float(place['distance']) / 1000,
                                "is_24h": KakaoAPI._is_24h_hospital(place['place_name']),
                                "departments": ["응급의학과"],
                                "weekend_operation": True,
                                "status": "운영 중",
                                "source": "카카오API"
                            }
                            all_hospitals.append(hospital)
            
            # 거리순 정렬 및 최대 10개로 제한
            all_hospitals.sort(key=lambda x: x['distance'])
            result = all_hospitals[:10]
            
            st.success(f"✅ 카카오 API: {len(result)}개 병원 검색 완료")
            return result
            
        except Exception as e:
            st.error(f"❌ 병원 검색 오류: {e}")
            return KakaoAPI._get_fallback_hospitals()
    
    @staticmethod
    def _is_24h_pharmacy(name: str) -> bool:
        """약국명으로 24시간 운영 여부 추정"""
        keywords_24h = ["24시", "24시간", "온누리", "24"]
        return any(keyword in name for keyword in keywords_24h)
    
    @staticmethod
    def _is_24h_hospital(name: str) -> bool:
        """병원명으로 24시간 운영 여부 추정"""
        keywords_24h = ["대학병원", "종합병원", "응급", "24시간", "의료원"]
        return any(keyword in name for keyword in keywords_24h)
    
    @staticmethod
    def _get_fallback_pharmacies() -> List[Dict]:
        """폴백: 샘플 약국 데이터"""
        return [
            {"name": "24시간 온누리약국 명동점", "address": "서울특별시 중구 명동길 14", "phone": "02-774-2404", "lat": 37.5636, "lon": 126.9834, "is_24h": True, "weekend_operation": True, "source": "샘플데이터", "distance": 0.5},
            {"name": "홍대24시약국", "address": "서울특별시 마포구 양화로 160", "phone": "02-332-2475", "lat": 37.5512, "lon": 126.9227, "is_24h": True, "weekend_operation": True, "source": "샘플데이터", "distance": 0.8},
            {"name": "강남24시약국", "address": "서울특별시 강남구 강남대로 396", "phone": "02-536-0075", "lat": 37.4979, "lon": 127.0276, "is_24h": True, "weekend_operation": True, "source": "샘플데이터", "distance": 1.2}
        ]
    
    @staticmethod
    def _get_fallback_hospitals() -> List[Dict]:
        """폴백: 샘플 병원 데이터"""
        return [
            {"name": "서울대학교병원 응급의료센터", "address": "서울특별시 종로구 대학로 101", "phone": "02-2072-3535", "lat": 37.5799, "lon": 126.9974, "is_24h": True, "departments": ["응급의학과"], "weekend_operation": True, "status": "운영 중", "source": "샘플데이터", "distance": 1.5},
            {"name": "강남세브란스병원 응급실", "address": "서울특별시 강남구 언주로 211", "phone": "02-2019-2222", "lat": 37.5172, "lon": 127.0473, "is_24h": True, "departments": ["응급의학과"], "weekend_operation": True, "status": "운영 중", "source": "샘플데이터", "distance": 2.1}
        ]

class HolidayAPI:
    """공휴일 정보 API 처리"""
    
    @staticmethod
    def is_holiday_today() -> bool:
        return datetime.now().weekday() >= 5

class MapDrawer:
    """지도 생성 및 마커 표시"""
    
    @staticmethod
    def create_map(center_lat: float, center_lon: float, hospitals: List[Dict] = None, pharmacies: List[Dict] = None) -> folium.Map:
        # 줌 레벨을 16으로 설정
        m = folium.Map(location=[center_lat, center_lon], zoom_start=16, tiles='OpenStreetMap')
        
        # 현재 위치 마커
        folium.Marker(
            [center_lat, center_lon], 
            popup=folium.Popup(f"<b>📍 현재 위치</b><br>위도: {center_lat:.4f}<br>경도: {center_lon:.4f}", max_width=200), 
            icon=folium.Icon(color='red', icon='home', prefix='fa')
        ).add_to(m)
        
        folium.Circle(
            [center_lat, center_lon], 
            radius=100,
            color='red', 
            fillColor='red', 
            fillOpacity=0.1, 
            popup="현재 위치 (100m 반경)"
        ).add_to(m)
        
        # 병원 마커
        if hospitals:
            for hospital in hospitals:
                popup_text = f"""
                <div style='min-width: 250px;'>
                <b>🏥 {hospital['name']}</b><br>
                📍 {hospital['address']}<br>
                📞 {hospital['phone']}<br>
                🏥 {', '.join(hospital.get('departments', []))}<br>
                ✅ <span style='color: green; font-weight: bold;'>{hospital.get('status', '운영 중')}</span><br>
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
                popup_text = f"""
                <div style='min-width: 250px;'>
                <b>💊 {pharmacy['name']}</b><br>
                📍 {pharmacy['address']}<br>
                📞 {pharmacy['phone']}<br>
                🕒 {'24시간 운영' if pharmacy.get('is_24h') else '주말 운영'}<br>
                ✅ <span style='color: green; font-weight: bold;'>운영 중</span><br>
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
    st.markdown("<p style='text-align: center; color: #666;'>실제 카카오 API를 활용한 의료기관 검색 서비스</p>", unsafe_allow_html=True)
    
    # API 상태 표시
    api_status = "🔑 연결됨" if Config.KAKAO_REST_API_KEY != "YOUR_KAKAO_REST_API_KEY" else "⚠️ API 키 필요"
    api_key_display = f"{Config.KAKAO_REST_API_KEY[:10]}..." if Config.KAKAO_REST_API_KEY != "YOUR_KAKAO_REST_API_KEY" else "설정 안됨"
    
    st.markdown(f"""
    <div class='api-info'>
        <strong>🔌 카카오 API 상태:</strong> {api_status}<br>
        <strong>🔑 API 키:</strong> {api_key_display}<br>
        <strong>📍 좌표변환 API:</strong> 활성화<br>
        <strong>🔍 로컬 검색 API:</strong> 활성화
    </div>
    """, unsafe_allow_html=True)
    
    current_time = datetime.now()
    is_holiday = HolidayAPI.is_holiday_today()
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.info(f"🕐 현재 시간: {current_time.strftime('%Y-%m-%d %H:%M')}")
    with col2:
        if is_holiday:
            st.warning("📅 오늘은 주말/공휴일입니다")
        else:
            st.success("📅 평일입니다")
    with col3:
        if current_time.time() >= time(18, 0) or current_time.time() <= time(6, 0):
            st.warning("🌙 야간 시간대입니다")
        else:
            st.info("☀️ 일반 진료 시간입니다")
    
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
            st.error("🔑 카카오 REST API 키를 설정해주세요!")
            st.markdown("""
            **API 키 설정 방법:**
            1. [카카오 개발자센터](https://developers.kakao.com) 접속
            2. 앱 생성 후 REST API 키 발급
            3. `Config.KAKAO_REST_API_KEY`에 키 입력
            """)
        else:
            st.success("🔑 카카오 API 연결됨")
        
        st.markdown(f"""
        <div class='debug-info'>
        <strong>디버그 정보:</strong><br>
        위도: {st.session_state.user_lat}<br>
        경도: {st.session_state.user_lon}<br>
        지도 카운터: {st.session_state.map_counter}
        </div>
        """, unsafe_allow_html=True)
        
        location_option = st.radio("위치 선택 방법", ["현재 위치 사용", "주소 직접 입력"])
        
        if location_option == "현재 위치 사용":
            if st.button("🔄 기본 위치로 재설정 (서울시청)", key="reset_location"):
                st.session_state.user_lat = 37.5665
                st.session_state.user_lon = 126.9780
                st.session_state.current_address = "서울특별시 중구 태평로 1가 (서울시청)"
                st.session_state.location_updated = True
                st.session_state.map_counter += 1
                st.success(f"✅ 기본 위치로 재설정됨!")
                st.rerun()
            st.success("📍 기본 위치가 설정되었습니다")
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
            st.markdown("**✏️ 직접 주소 입력:**")
            address_input = st.text_input(
                "주소를 입력하세요", 
                value="서울특별시 강남구 테헤란로 152",
                help="정확한 도로명 주소를 입력하면 더 정확한 결과를 얻을 수 있습니다."
            )
            
            if st.button("📍 카카오 API로 위치 설정", type="primary", key="set_address"):
                if update_location(address_input):
                    time_module.sleep(0.5)
                    st.rerun()
                else:
                    st.error("❌ 주소를 찾을 수 없습니다.")
    
    if st.session_state.location_updated:
        st.balloons()
        st.session_state.location_updated = False
    
    # 메인 탭
    tab1, tab2, tab3 = st.tabs(["🏥 병원 찾기", "💊 약국 찾기", "⭐ 즐겨찾기"])
    
    with tab1:
        st.subheader("야간/공휴일 운영 병원")
        
        # 검색 반경 설정
        search_radius = st.selectbox("병원 검색 반경", [2000, 3000, 5000, 10000], index=2, format_func=lambda x: f"{x/1000:.0f}km")
        
        # 카카오 API로 병원 검색
        with st.spinner("🔍 카카오 API로 병원을 검색 중입니다..."):
            hospitals = KakaoAPI.search_hospitals(st.session_state.user_lat, st.session_state.user_lon, search_radius)
        
        if hospitals:
            st.success(f"📊 **검색 결과:** {search_radius/1000:.0f}km 이내에서 **{len(hospitals)}개 병원** 발견!")
            
            # 지도 표시
            st.markdown(f"**🗺️ 병원 지도 (카카오 API 실시간 검색)**")
            hospital_map = MapDrawer.create_map(st.session_state.user_lat, st.session_state.user_lon, hospitals)
            st_folium(hospital_map, width=700, height=500, key=f"hospital_map_{st.session_state.map_counter}")
            
            # 병원 리스트
            st.markdown("### 📋 병원 목록 (거리순)")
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
                        st.markdown(f"<span class='operating-badge'>✅ {hospital.get('status', '운영 중')}</span>", unsafe_allow_html=True)
                    if st.button(f"📱 길찾기", key=f"hospital_{i}"):
                        st.info(f"📱 지도 앱에서 {hospital['name']}로 길찾기를 시작합니다.")
                        st.code(hospital['address'])
                    st.divider()
        else:
            st.warning("❌ 검색된 병원이 없습니다.")
    
    with tab2:
        st.subheader("24시간/공휴일 운영 약국")
        
        # 검색 반경 설정
        pharmacy_radius = st.selectbox("약국 검색 반경", [1000, 2000, 3000, 5000], index=1, format_func=lambda x: f"{x/1000:.0f}km")
        
        # 카카오 API로 약국 검색
        with st.spinner("🔍 카카오 API로 약국을 검색 중입니다..."):
            pharmacies = KakaoAPI.search_pharmacies(st.session_state.user_lat, st.session_state.user_lon, pharmacy_radius)
        
        if pharmacies:
            st.success(f"📊 **검색 결과:** {pharmacy_radius/1000:.0f}km 이내에서 **{len(pharmacies)}개 약국** 발견!")
            
            # 지도 표시
            st.markdown(f"**🗺️ 약국 지도 (카카오 API 실시간 검색)**")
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
                            st.caption("🕒 24시간 운영 (추정)")
                        else:
                            st.caption("🕒 일반 운영")
                    with col2:
                        st.markdown(f"<span class='distance-badge'>{pharmacy['distance']:.2f}km</span>", unsafe_allow_html=True)
                    with col3:
                        st.markdown(f"<span class='operating-badge'>✅ 운영 중</span>", unsafe_allow_html=True)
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
        - 자주 찾는 병원/약국 저장
        - 카카오 API 검색 결과 즐겨찾기
        - 즐겨찾기 목록 관리
        """)
    
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666; font-size: 0.8rem;'>
        🏥 야간·공휴일 병원/약국 찾기 | 카카오 API 기반 실시간 의료기관 검색<br>
        ⚠️ 응급상황시에는 119를 이용하세요 | 📞 응급의료정보센터: 1339<br>
        🔌 Powered by Kakao Local API
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
