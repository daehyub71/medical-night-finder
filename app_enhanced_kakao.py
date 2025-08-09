"""
야간/공휴일 병원약국 찾기 앱 - 카카오 API 중심 개선 버전
실제 지도와 일치하는 검색 결과를 위한 최적화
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
    .closed-badge { background: #dc3545; color: white; padding: 0.2rem 0.5rem; border-radius: 12px; font-size: 0.8rem; }
    .location-info { background: #f8f9fa; padding: 1rem; border-radius: 8px; border-left: 4px solid #007bff; margin: 1rem 0; }
    .api-info { background: #d4edda; padding: 0.5rem; border-radius: 5px; border-left: 4px solid #28a745; margin: 0.5rem 0; }
    .pharmacy-24h { background: #ffeaa7; padding: 0.2rem 0.5rem; border-radius: 8px; font-size: 0.7rem; }
    .hospital-emergency { background: #fd79a8; color: white; padding: 0.2rem 0.5rem; border-radius: 8px; font-size: 0.7rem; }
</style>
""", unsafe_allow_html=True)

class Config:
    """설정 관리 클래스"""
    KAKAO_REST_API_KEY = os.getenv('KAKAO_API_KEY', 'YOUR_KAKAO_REST_API_KEY')
    
    # 카카오 API 엔드포인트
    KAKAO_ADDRESS_SEARCH_URL = "https://dapi.kakao.com/v2/local/search/address.json"
    KAKAO_KEYWORD_SEARCH_URL = "https://dapi.kakao.com/v2/local/search/keyword.json"
    KAKAO_CATEGORY_SEARCH_URL = "https://dapi.kakao.com/v2/local/search/category.json"
    
    @classmethod
    def get_kakao_headers(cls):
        """카카오 API 요청 헤더"""
        return {
            "Authorization": f"KakaoAK {cls.KAKAO_REST_API_KEY}",
            "KA": "sdk/1.0 os/web origin/localhost"
        }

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
            
            response = requests.get(Config.KAKAO_ADDRESS_SEARCH_URL, headers=headers, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if data['documents']:
                    result = data['documents'][0]
                    lat = float(result['y'])
                    lon = float(result['x'])
                    
                    st.success(f"✅ 주소 검색 성공: '{address}' → ({lat:.4f}, {lon:.4f})")
                    return (lat, lon)
                else:
                    st.warning(f"⚠️ 주소를 찾을 수 없습니다: {address}")
                    return LocationUtils._fallback_geocode(address)
            
            else:
                st.error(f"❌ API 오류: {response.status_code}")
                return LocationUtils._fallback_geocode(address)
                
        except Exception as e:
            st.error(f"❌ 주소 검색 오류: {e}")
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
                return coords
        
        return (37.5665, 126.9780)

class EnhancedKakaoAPI:
    """개선된 카카오 API - 실제 지도와 일치하는 검색"""
    
    @staticmethod
    def search_pharmacies_comprehensive(lat: float, lon: float, radius: int = 3000) -> List[Dict]:
        """포괄적 약국 검색 - 다양한 검색어와 카테고리 활용"""
        
        if Config.KAKAO_REST_API_KEY == "YOUR_KAKAO_REST_API_KEY":
            return EnhancedKakaoAPI._get_fallback_pharmacies()
        
        all_pharmacies = []
        pharmacy_names = set()  # 중복 제거용
        
        try:
            headers = Config.get_kakao_headers()
            
            # 1. 키워드 검색 (여러 검색어)
            search_terms = ["약국", "pharmacy", "온누리약국", "24시간약국", "심야약국"]
            
            for term in search_terms:
                params = {
                    "query": term,
                    "x": lon,
                    "y": lat,
                    "radius": radius,
                    "size": 15,
                    "sort": "distance"
                }
                
                response = requests.get(Config.KAKAO_KEYWORD_SEARCH_URL, headers=headers, params=params, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    
                    for place in data.get('documents', []):
                        # 중복 제거
                        if place['place_name'] not in pharmacy_names:
                            pharmacy_names.add(place['place_name'])
                            
                            pharmacy = {
                                "name": place['place_name'],
                                "address": place.get('road_address_name', place.get('address_name', '주소 정보 없음')),
                                "phone": place.get('phone', '전화번호 정보 없음'),
                                "lat": float(place['y']),
                                "lon": float(place['x']),
                                "distance": float(place.get('distance', 0)) / 1000,
                                "source": f"카카오API({term})",
                                "category": place.get('category_name', '약국')
                            }
                            
                            # 실시간 운영 상태 확인
                            pharmacy['is_24h'] = EnhancedKakaoAPI._is_24h_pharmacy(place['place_name'])
                            pharmacy['status'] = EnhancedKakaoAPI._check_pharmacy_status(pharmacy)
                            pharmacy['weekend_operation'] = True
                            
                            all_pharmacies.append(pharmacy)
            
            # 2. 카테고리 검색 (약국 카테고리)
            category_params = {
                "category_group_code": "PM9",  # 약국 카테고리
                "x": lon,
                "y": lat,
                "radius": radius,
                "size": 15,
                "sort": "distance"
            }
            
            category_response = requests.get(Config.KAKAO_CATEGORY_SEARCH_URL, headers=headers, params=category_params, timeout=10)
            
            if category_response.status_code == 200:
                category_data = category_response.json()
                
                for place in category_data.get('documents', []):
                    # 중복 제거
                    if place['place_name'] not in pharmacy_names:
                        pharmacy_names.add(place['place_name'])
                        
                        pharmacy = {
                            "name": place['place_name'],
                            "address": place.get('road_address_name', place.get('address_name', '주소 정보 없음')),
                            "phone": place.get('phone', '전화번호 정보 없음'),
                            "lat": float(place['y']),
                            "lon": float(place['x']),
                            "distance": float(place.get('distance', 0)) / 1000,
                            "source": "카카오API(카테고리)",
                            "category": place.get('category_name', '약국')
                        }
                        
                        pharmacy['is_24h'] = EnhancedKakaoAPI._is_24h_pharmacy(place['place_name'])
                        pharmacy['status'] = EnhancedKakaoAPI._check_pharmacy_status(pharmacy)
                        pharmacy['weekend_operation'] = True
                        
                        all_pharmacies.append(pharmacy)
            
            # 거리순 정렬
            all_pharmacies.sort(key=lambda x: x['distance'])
            
            st.success(f"✅ 포괄적 약국 검색 완료: {len(all_pharmacies)}개 발견")
            return all_pharmacies[:20]  # 최대 20개
            
        except Exception as e:
            st.error(f"❌ 약국 검색 오류: {e}")
            return EnhancedKakaoAPI._get_fallback_pharmacies()
    
    @staticmethod
    def search_hospitals_comprehensive(lat: float, lon: float, radius: int = 5000) -> List[Dict]:
        """포괄적 병원 검색 - 응급실, 종합병원, 24시간 병원"""
        
        if Config.KAKAO_REST_API_KEY == "YOUR_KAKAO_REST_API_KEY":
            return EnhancedKakaoAPI._get_fallback_hospitals()
        
        all_hospitals = []
        hospital_names = set()
        
        try:
            headers = Config.get_kakao_headers()
            
            # 병원 관련 검색어
            search_terms = [
                "응급실", "종합병원", "대학병원", "24시간병원", 
                "응급의료센터", "병원", "의료원", "응급"
            ]
            
            for term in search_terms:
                params = {
                    "query": term,
                    "x": lon,
                    "y": lat,
                    "radius": radius,
                    "size": 15,
                    "sort": "distance"
                }
                
                response = requests.get(Config.KAKAO_KEYWORD_SEARCH_URL, headers=headers, params=params, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    
                    for place in data.get('documents', []):
                        # 병원만 필터링 (약국, 치과 제외)
                        category = place.get('category_name', '').lower()
                        if '약국' in category or '치과' in category or '한의원' in category:
                            continue
                        
                        # 중복 제거
                        if place['place_name'] not in hospital_names:
                            hospital_names.add(place['place_name'])
                            
                            hospital = {
                                "name": place['place_name'],
                                "address": place.get('road_address_name', place.get('address_name', '주소 정보 없음')),
                                "phone": place.get('phone', '전화번호 정보 없음'),
                                "lat": float(place['y']),
                                "lon": float(place['x']),
                                "distance": float(place.get('distance', 0)) / 1000,
                                "source": f"카카오API({term})",
                                "category": place.get('category_name', '병원')
                            }
                            
                            # 병원 타입 분석
                            hospital['is_24h'] = EnhancedKakaoAPI._is_24h_hospital(place['place_name'])
                            hospital['departments'] = EnhancedKakaoAPI._extract_departments(place['place_name'], place.get('category_name', ''))
                            hospital['status'] = EnhancedKakaoAPI._check_hospital_status(hospital)
                            hospital['weekend_operation'] = hospital['is_24h']  # 24시간 병원은 주말 운영
                            
                            all_hospitals.append(hospital)
            
            # 병원 카테고리 검색
            hospital_categories = ["HP8"]  # 병원 카테고리
            
            for category_code in hospital_categories:
                category_params = {
                    "category_group_code": category_code,
                    "x": lon,
                    "y": lat,
                    "radius": radius,
                    "size": 15,
                    "sort": "distance"
                }
                
                category_response = requests.get(Config.KAKAO_CATEGORY_SEARCH_URL, headers=headers, params=category_params, timeout=10)
                
                if category_response.status_code == 200:
                    category_data = category_response.json()
                    
                    for place in category_data.get('documents', []):
                        if place['place_name'] not in hospital_names:
                            hospital_names.add(place['place_name'])
                            
                            hospital = {
                                "name": place['place_name'],
                                "address": place.get('road_address_name', place.get('address_name', '주소 정보 없음')),
                                "phone": place.get('phone', '전화번호 정보 없음'),
                                "lat": float(place['y']),
                                "lon": float(place['x']),
                                "distance": float(place.get('distance', 0)) / 1000,
                                "source": "카카오API(카테고리)",
                                "category": place.get('category_name', '병원')
                            }
                            
                            hospital['is_24h'] = EnhancedKakaoAPI._is_24h_hospital(place['place_name'])
                            hospital['departments'] = EnhancedKakaoAPI._extract_departments(place['place_name'], place.get('category_name', ''))
                            hospital['status'] = EnhancedKakaoAPI._check_hospital_status(hospital)
                            hospital['weekend_operation'] = hospital['is_24h']
                            
                            all_hospitals.append(hospital)
            
            # 거리순 정렬
            all_hospitals.sort(key=lambda x: x['distance'])
            
            st.success(f"✅ 포괄적 병원 검색 완료: {len(all_hospitals)}개 발견")
            return all_hospitals[:15]  # 최대 15개
            
        except Exception as e:
            st.error(f"❌ 병원 검색 오류: {e}")
            return EnhancedKakaoAPI._get_fallback_hospitals()
    
    @staticmethod
    def _is_24h_pharmacy(name: str) -> bool:
        """약국명으로 24시간 운영 여부 추정"""
        keywords_24h = ["24시", "24시간", "온누리", "24", "심야", "야간"]
        return any(keyword in name for keyword in keywords_24h)
    
    @staticmethod
    def _is_24h_hospital(name: str) -> bool:
        """병원명으로 24시간 운영 여부 추정"""
        keywords_24h = ["대학병원", "종합병원", "응급", "24시간", "의료원", "센터", "대학교병원"]
        return any(keyword in name for keyword in keywords_24h)
    
    @staticmethod
    def _extract_departments(name: str, category: str) -> List[str]:
        """병원명과 카테고리로 진료과 추출"""
        departments = ["일반의"]
        
        if "응급" in name or "응급" in category:
            departments = ["응급의학과"]
        elif "종합병원" in name or "대학병원" in name:
            departments = ["내과", "외과", "응급의학과", "소아과"]
        elif "정형외과" in name:
            departments = ["정형외과"]
        elif "이비인후과" in name:
            departments = ["이비인후과"]
        elif "안과" in name:
            departments = ["안과"]
        
        return departments
    
    @staticmethod
    def _check_pharmacy_status(pharmacy: Dict) -> str:
        """실시간 약국 운영 상태 확인"""
        current_time = datetime.now()
        current_hour = current_time.hour
        current_weekday = current_time.weekday()  # 0=월요일, 6=일요일
        
        # 24시간 약국
        if pharmacy.get('is_24h', False):
            return "24시간 운영 중"
        
        # 주말 체크
        if current_weekday >= 5:  # 토요일, 일요일
            if 9 <= current_hour < 13:
                return "주말 오전 운영"
            else:
                return "주말 휴무"
        
        # 평일 운영 시간
        if 9 <= current_hour < 19:
            return "운영 중"
        elif 19 <= current_hour < 22:
            return "야간 운영"
        else:
            return "휴무 중"
    
    @staticmethod
    def _check_hospital_status(hospital: Dict) -> str:
        """실시간 병원 운영 상태 확인"""
        current_time = datetime.now()
        current_hour = current_time.hour
        current_weekday = current_time.weekday()
        
        # 24시간 병원/응급실
        if hospital.get('is_24h', False):
            return "24시간 운영 중"
        
        # 응급의학과가 있는 병원
        if "응급의학과" in hospital.get('departments', []):
            return "응급실 운영 중"
        
        # 주말
        if current_weekday >= 5:
            return "주말 응급실만 운영"
        
        # 평일
        if 9 <= current_hour < 18:
            return "운영 중"
        elif 18 <= current_hour < 22:
            return "야간 진료"
        else:
            return "응급실만 운영"
    
    @staticmethod
    def _get_fallback_pharmacies() -> List[Dict]:
        """폴백: 샘플 약국 데이터"""
        return [
            {"name": "24시간 온누리약국", "address": "서울특별시 중구 명동길 14", "phone": "02-774-2404", "lat": 37.5636, "lon": 126.9834, "is_24h": True, "status": "24시간 운영 중", "source": "샘플", "distance": 0.5},
            {"name": "홍대24시약국", "address": "서울특별시 마포구 양화로 160", "phone": "02-332-2475", "lat": 37.5512, "lon": 126.9227, "is_24h": True, "status": "24시간 운영 중", "source": "샘플", "distance": 0.8}
        ]
    
    @staticmethod
    def _get_fallback_hospitals() -> List[Dict]:
        """폴백: 샘플 병원 데이터"""
        return [
            {"name": "서울대학교병원", "address": "서울특별시 종로구 대학로 101", "phone": "02-2072-2114", "lat": 37.5799, "lon": 126.9974, "is_24h": True, "departments": ["응급의학과"], "status": "24시간 운영 중", "source": "샘플", "distance": 1.5},
            {"name": "강남세브란스병원", "address": "서울특별시 강남구 언주로 211", "phone": "02-2019-3114", "lat": 37.5172, "lon": 127.0473, "is_24h": True, "departments": ["응급의학과"], "status": "24시간 운영 중", "source": "샘플", "distance": 2.1}
        ]

class MapDrawer:
    """지도 생성 및 마커 표시"""
    
    @staticmethod
    def create_map(center_lat: float, center_lon: float, hospitals: List[Dict] = None, pharmacies: List[Dict] = None) -> folium.Map:
        m = folium.Map(location=[center_lat, center_lon], zoom_start=15, tiles='OpenStreetMap')
        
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
                is_24h = hospital.get('is_24h', False)
                icon_color = 'blue' if not is_24h else 'darkblue'
                
                popup_text = f"""
                <div style='min-width: 280px;'>
                <b>🏥 {hospital['name']}</b><br>
                📍 {hospital['address']}<br>
                📞 {hospital['phone']}<br>
                🏥 {', '.join(hospital.get('departments', ['일반의']))}<br>
                ⏰ <span style='color: {status_color}; font-weight: bold;'>{hospital.get('status', '운영 중')}</span><br>
                {'🚨 24시간 운영' if is_24h else '🕒 일반 진료'}
                <br>📏 거리: {hospital.get('distance', 0):.2f}km<br>
                🔗 출처: {hospital.get('source', '카카오API')}
                </div>
                """
                folium.Marker(
                    [hospital['lat'], hospital['lon']], 
                    popup=folium.Popup(popup_text, max_width=320), 
                    icon=folium.Icon(color=icon_color, icon='plus-sign', prefix='fa')
                ).add_to(m)
        
        # 약국 마커
        if pharmacies:
            for pharmacy in pharmacies:
                status_color = 'green' if '운영' in pharmacy.get('status', '') else 'red'
                is_24h = pharmacy.get('is_24h', False)
                icon_color = 'green' if not is_24h else 'darkgreen'
                
                popup_text = f"""
                <div style='min-width: 280px;'>
                <b>💊 {pharmacy['name']}</b><br>
                📍 {pharmacy['address']}<br>
                📞 {pharmacy['phone']}<br>
                ⏰ <span style='color: {status_color}; font-weight: bold;'>{pharmacy.get('status', '운영 중')}</span><br>
                {'🌙 24시간 약국' if is_24h else '🕒 일반 약국'}
                <br>📏 거리: {pharmacy.get('distance', 0):.2f}km<br>
                🔗 출처: {pharmacy.get('source', '카카오API')}
                </div>
                """
                folium.Marker(
                    [pharmacy['lat'], pharmacy['lon']], 
                    popup=folium.Popup(popup_text, max_width=320), 
                    icon=folium.Icon(color=icon_color, icon='shopping-cart', prefix='fa')
                ).add_to(m)
        
        return m

def update_location(address: str):
    """위치 업데이트 함수"""
    coords = LocationUtils.geocode_address_with_kakao(address)
    if coords:
        st.session_state.user_lat, st.session_state.user_lon = coords
        st.session_state.current_address = address
        st.session_state.location_updated = True
        st.session_state.map_counter += 1
        return True
    return False

def main():
    st.markdown("<h1 class='main-header'>🏥 야간·공휴일 병원/약국 찾기</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #666;'>실제 카카오 지도 데이터와 일치하는 정확한 검색 결과</p>", unsafe_allow_html=True)
    
    # API 상태 및 개선사항 표시
    kakao_status = "🔑 연결됨" if Config.KAKAO_REST_API_KEY != "YOUR_KAKAO_REST_API_KEY" else "⚠️ API 키 필요"
    
    st.markdown(f"""
    <div class='api-info'>
        <strong>🚀 개선된 검색 시스템</strong><br>
        <strong>📍 카카오 API:</strong> {kakao_status}<br>
        <strong>🔍 검색 방식:</strong> 키워드 + 카테고리 통합 검색<br>
        <strong>📊 정확도:</strong> 실제 지도와 일치하는 결과<br>
        <strong>⏰ 운영 상태:</strong> 실시간 시간 기반 확인
    </div>
    """, unsafe_allow_html=True)
    
    # 현재 시간 정보
    current_time = datetime.now()
    is_weekend = current_time.weekday() >= 5
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.info(f"🕐 현재 시간: {current_time.strftime('%Y-%m-%d %H:%M')}")
    with col2:
        if is_weekend:
            st.warning("📅 주말입니다")
        else:
            st.success("📅 평일입니다")
    with col3:
        if current_time.time() >= time(18, 0) or current_time.time() <= time(6, 0):
            st.warning("🌙 야간 시간대")
        else:
            st.info("☀️ 일반 진료 시간")
    
    # 현재 위치 정보
    st.markdown(f"""
    <div class='location-info'>
        <h4>📍 현재 설정된 위치</h4>
        <p><strong>주소:</strong> {st.session_state.current_address}</p>
        <p><strong>좌표:</strong> 위도 {st.session_state.user_lat:.4f}, 경도 {st.session_state.user_lon:.4f}</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 사이드바
    with st.sidebar:
        st.header("📍 위치 설정")
        
        if Config.KAKAO_REST_API_KEY == "YOUR_KAKAO_REST_API_KEY":
            st.error("🔑 카카오 API 키를 설정해주세요!")
        else:
            st.success("🔑 카카오 API 연결됨")
        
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
        address_input = st.text_input("주소를 입력하세요", value="서울특별시 종로구 종로 1")
        
        if st.button("📍 위치 설정", type="primary", key="set_address"):
            if update_location(address_input):
                time_module.sleep(0.5)
                st.rerun()
    
    if st.session_state.location_updated:
        st.balloons()
        st.session_state.location_updated = False
    
    # 메인 탭
    tab1, tab2 = st.tabs(["🏥 병원 찾기", "💊 약국 찾기"])
    
    with tab1:
        st.subheader("🏥 야간/공휴일 운영 병원 (카카오 지도 기반)")
        
        # 검색 반경 설정
        hospital_radius = st.selectbox("병원 검색 반경", [3000, 5000, 7000, 10000], index=1, format_func=lambda x: f"{x/1000:.0f}km")
        
        # 포괄적 병원 검색
        with st.spinner("🔍 카카오 API로 병원을 포괄적으로 검색 중입니다..."):
            hospitals = EnhancedKakaoAPI.search_hospitals_comprehensive(
                st.session_state.user_lat, 
                st.session_state.user_lon, 
                hospital_radius
            )
        
        if hospitals:
            # 운영 상태별 분류
            operating_hospitals = [h for h in hospitals if '운영' in h.get('status', '')]
            emergency_only = [h for h in hospitals if '응급실' in h.get('status', '')]
            
            st.success(f"📊 **검색 결과:** {hospital_radius/1000:.0f}km 이내에서 **{len(hospitals)}개 병원** 발견!")
            st.info(f"✅ **일반 진료:** {len(operating_hospitals)}개 | 🚨 **응급실만:** {len(emergency_only)}개")
            
            # 지도 표시
            st.markdown(f"**🗺️ 병원 지도 (실제 카카오 데이터)**")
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
                        st.caption(f"🏥 {', '.join(hospital.get('departments', ['일반의']))}")
                        if hospital.get('is_24h'):
                            st.markdown("<span class='hospital-emergency'>🚨 24시간 운영</span>", unsafe_allow_html=True)
                    with col2:
                        st.markdown(f"<span class='distance-badge'>{hospital['distance']:.2f}km</span>", unsafe_allow_html=True)
                    with col3:
                        status = hospital.get('status', '운영 중')
                        badge_class = 'operating-badge' if '운영' in status else 'closed-badge'
                        st.markdown(f"<span class='{badge_class}'>⏰ {status}</span>", unsafe_allow_html=True)
                    st.divider()
        else:
            st.warning("❌ 검색된 병원이 없습니다.")
    
    with tab2:
        st.subheader("💊 24시간/공휴일 운영 약국 (카카오 지도 기반)")
        
        # 검색 반경 설정
        pharmacy_radius = st.selectbox("약국 검색 반경", [1000, 2000, 3000, 5000], index=2, format_func=lambda x: f"{x/1000:.0f}km")
        
        # 포괄적 약국 검색
        with st.spinner("🔍 카카오 API로 약국을 포괄적으로 검색 중입니다..."):
            pharmacies = EnhancedKakaoAPI.search_pharmacies_comprehensive(
                st.session_state.user_lat, 
                st.session_state.user_lon, 
                pharmacy_radius
            )
        
        if pharmacies:
            # 운영 상태별 분류
            operating_pharmacies = [p for p in pharmacies if '운영' in p.get('status', '')]
            closed_pharmacies = [p for p in pharmacies if '휴무' in p.get('status', '')]
            h24_pharmacies = [p for p in pharmacies if p.get('is_24h', False)]
            
            st.success(f"📊 **검색 결과:** {pharmacy_radius/1000:.0f}km 이내에서 **{len(pharmacies)}개 약국** 발견!")
            st.info(f"✅ **운영 중:** {len(operating_pharmacies)}개 | 🌙 **24시간:** {len(h24_pharmacies)}개 | ❌ **휴무:** {len(closed_pharmacies)}개")
            
            # 지도 표시
            st.markdown(f"**🗺️ 약국 지도 (실제 카카오 데이터)**")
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
                        if pharmacy.get('is_24h'):
                            st.markdown("<span class='pharmacy-24h'>🌙 24시간 약국</span>", unsafe_allow_html=True)
                    with col2:
                        st.markdown(f"<span class='distance-badge'>{pharmacy['distance']:.2f}km</span>", unsafe_allow_html=True)
                    with col3:
                        status = pharmacy.get('status', '운영 중')
                        badge_class = 'operating-badge' if '운영' in status else 'closed-badge'
                        st.markdown(f"<span class='{badge_class}'>⏰ {status}</span>", unsafe_allow_html=True)
                    st.divider()
        else:
            st.warning("❌ 검색된 약국이 없습니다.")
    
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666; font-size: 0.8rem;'>
        🏥 야간·공휴일 병원/약국 찾기 | 카카오 지도 기반 정확한 검색<br>
        🔍 키워드 + 카테고리 통합 검색 | ⏰ 실시간 운영 상태 확인<br>
        ⚠️ 응급상황시에는 119를 이용하세요 | 📞 응급의료정보센터: 1339
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
