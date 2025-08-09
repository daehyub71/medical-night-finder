"""
야간/공휴일 병원약국 찾기 앱 - 실시간 운영 중심 개선 버전
"지금 당장 갈 수 있는 곳만 보여주기"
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
    page_title="지금 열린 병원/약국 찾기",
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
if 'show_all' not in st.session_state:
    st.session_state.show_all = False

# CSS 스타일링 - 실시간 상태 중심
st.markdown("""
<style>
    .main-header { 
        text-align: center; 
        color: #2E86AB; 
        margin-bottom: 1rem; 
        font-size: 2.5rem;
    }
    .subtitle { 
        text-align: center; 
        color: #666; 
        font-size: 1.2rem;
        margin-bottom: 2rem;
    }
    
    /* 실시간 상태 표시 */
    .status-open { 
        background: #28a745; 
        color: white; 
        padding: 0.3rem 0.8rem; 
        border-radius: 15px; 
        font-weight: bold;
        font-size: 0.9rem;
        display: inline-block;
        margin: 0.2rem;
    }
    .status-closing-soon { 
        background: #fd7e14; 
        color: white; 
        padding: 0.3rem 0.8rem; 
        border-radius: 15px; 
        font-weight: bold;
        font-size: 0.9rem;
        display: inline-block;
        margin: 0.2rem;
    }
    .status-24h { 
        background: #0d6efd; 
        color: white; 
        padding: 0.3rem 0.8rem; 
        border-radius: 15px; 
        font-weight: bold;
        font-size: 0.9rem;
        display: inline-block;
        margin: 0.2rem;
    }
    .status-emergency { 
        background: #dc3545; 
        color: white; 
        padding: 0.3rem 0.8rem; 
        border-radius: 15px; 
        font-weight: bold;
        font-size: 0.9rem;
        display: inline-block;
        margin: 0.2rem;
    }
    .status-closed { 
        background: #6c757d; 
        color: white; 
        padding: 0.3rem 0.8rem; 
        border-radius: 15px; 
        font-weight: bold;
        font-size: 0.9rem;
        display: inline-block;
        margin: 0.2rem;
    }
    
    .distance-badge { 
        background: #17a2b8; 
        color: white; 
        padding: 0.2rem 0.6rem; 
        border-radius: 12px; 
        font-size: 0.8rem;
        font-weight: bold;
    }
    
    .time-info { 
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white; 
        padding: 1rem; 
        border-radius: 10px; 
        text-align: center;
        margin: 1rem 0;
    }
    
    .filter-toggle {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 10px;
        border: 2px solid #dee2e6;
        margin: 1rem 0;
    }
    
    .emergency-priority {
        background: linear-gradient(135deg, #ff6b6b 0%, #ee5a24 100%);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
        border-left: 5px solid #c0392b;
    }
    
    .stats-container {
        background: #e8f5e8;
        padding: 1rem;
        border-radius: 10px;
        border-left: 4px solid #28a745;
        margin: 1rem 0;
    }
    
    .facility-card {
        background: white;
        border: 1px solid #dee2e6;
        border-radius: 8px;
        padding: 1rem;
        margin: 0.5rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .facility-card:hover {
        box-shadow: 0 4px 8px rgba(0,0,0,0.15);
        transform: translateY(-2px);
        transition: all 0.3s ease;
    }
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

class RealTimeStatusChecker:
    """실시간 운영 상태 확인 클래스"""
    
    @staticmethod
    def get_current_time_info():
        """현재 시간 정보 반환"""
        now = datetime.now()
        return {
            'datetime': now,
            'hour': now.hour,
            'minute': now.minute,
            'weekday': now.weekday(),  # 0=월요일, 6=일요일
            'is_weekend': now.weekday() >= 5,
            'is_night': now.hour >= 22 or now.hour < 7,
            'is_early_morning': 0 <= now.hour < 7,
            'is_late_night': 22 <= now.hour <= 23,
            'formatted_time': now.strftime('%Y-%m-%d %H:%M'),
            'day_name': ['월', '화', '수', '목', '금', '토', '일'][now.weekday()]
        }
    
    @staticmethod
    def check_hospital_status(hospital: Dict) -> Dict:
        """병원 운영 상태 실시간 확인"""
        time_info = RealTimeStatusChecker.get_current_time_info()
        
        # 24시간 응급실 또는 대학병원
        if hospital.get('is_24h', False) or '응급' in hospital.get('name', '') or '대학병원' in hospital.get('name', ''):
            return {
                'status': '24시간 운영',
                'status_class': 'status-24h',
                'emoji': '🌙',
                'is_open': True,
                'priority': 1,
                'detail': '24시간 응급실 운영'
            }
        
        # 응급의학과가 있는 병원
        if "응급의학과" in hospital.get('departments', []):
            return {
                'status': '응급실 운영 중',
                'status_class': 'status-emergency',
                'emoji': '🚨',
                'is_open': True,
                'priority': 2,
                'detail': '응급실 24시간 운영'
            }
        
        # 주말인 경우
        if time_info['is_weekend']:
            return {
                'status': '주말 응급실만',
                'status_class': 'status-closed',
                'emoji': '❌',
                'is_open': False,
                'priority': 4,
                'detail': '응급실만 운영 (일반 진료 휴무)'
            }
        
        # 평일 운영시간 확인
        current_hour = time_info['hour']
        
        if 9 <= current_hour < 18:
            return {
                'status': '진료 중',
                'status_class': 'status-open',
                'emoji': '✅',
                'is_open': True,
                'priority': 2,
                'detail': f'일반 진료 시간 (오후 {18-current_hour}시간 남음)'
            }
        elif 18 <= current_hour < 22:
            return {
                'status': '야간 진료',
                'status_class': 'status-open',
                'emoji': '🌆',
                'is_open': True,
                'priority': 2,
                'detail': f'야간 진료 중 (밤 {22-current_hour}시간 남음)'
            }
        elif 21 <= current_hour < 22:
            return {
                'status': '곧 진료 종료',
                'status_class': 'status-closing-soon',
                'emoji': '⏰',
                'is_open': True,
                'priority': 3,
                'detail': f'곧 진료 종료 ({22-current_hour}시간 남음)'
            }
        else:
            return {
                'status': '응급실만 운영',
                'status_class': 'status-closed',
                'emoji': '🚨',
                'is_open': False,
                'priority': 4,
                'detail': '일반 진료 종료, 응급실만 운영'
            }
    
    @staticmethod
    def check_pharmacy_status(pharmacy: Dict) -> Dict:
        """약국 운영 상태 실시간 확인"""
        time_info = RealTimeStatusChecker.get_current_time_info()
        
        # 24시간 약국
        if pharmacy.get('is_24h', False):
            return {
                'status': '24시간 운영',
                'status_class': 'status-24h',
                'emoji': '🌙',
                'is_open': True,
                'priority': 1,
                'detail': '연중무휴 24시간 운영'
            }
        
        current_hour = time_info['hour']
        
        # 주말인 경우
        if time_info['is_weekend']:
            if 9 <= current_hour < 13:
                return {
                    'status': '주말 오전 운영',
                    'status_class': 'status-open',
                    'emoji': '✅',
                    'is_open': True,
                    'priority': 2,
                    'detail': f'주말 오전 운영 중 (오후 {13-current_hour}시간 남음)'
                }
            else:
                return {
                    'status': '주말 휴무',
                    'status_class': 'status-closed',
                    'emoji': '❌',
                    'is_open': False,
                    'priority': 4,
                    'detail': '주말 휴무 (24시간 약국 이용 권장)'
                }
        
        # 평일 운영시간
        if 9 <= current_hour < 19:
            return {
                'status': '운영 중',
                'status_class': 'status-open',
                'emoji': '✅',
                'is_open': True,
                'priority': 2,
                'detail': f'정상 운영 중 (저녁 {19-current_hour}시간 남음)'
            }
        elif 19 <= current_hour < 21:
            return {
                'status': '야간 운영',
                'status_class': 'status-open',
                'emoji': '🌆',
                'is_open': True,
                'priority': 2,
                'detail': f'야간 운영 중 ({21-current_hour}시간 남음)'
            }
        elif 20 <= current_hour < 21:
            return {
                'status': '곧 운영 종료',
                'status_class': 'status-closing-soon',
                'emoji': '⏰',
                'is_open': True,
                'priority': 3,
                'detail': f'곧 운영 종료 ({21-current_hour}시간 남음)'
            }
        else:
            return {
                'status': '운영 종료',
                'status_class': 'status-closed',
                'emoji': '❌',
                'is_open': False,
                'priority': 4,
                'detail': '운영 종료 (24시간 약국 이용 권장)'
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
    """개선된 카카오 API - 실시간 운영 중심"""
    
    @staticmethod
    def search_pharmacies_comprehensive(lat: float, lon: float, radius: int = 3000) -> List[Dict]:
        """포괄적 약국 검색 - 실시간 상태 포함"""
        
        if Config.KAKAO_REST_API_KEY == "YOUR_KAKAO_REST_API_KEY":
            return EnhancedKakaoAPI._get_fallback_pharmacies()
        
        all_pharmacies = []
        pharmacy_names = set()
        
        try:
            headers = Config.get_kakao_headers()
            
            # 검색어 확장 - 24시간 약국 우선
            search_terms = ["24시간약국", "온누리약국", "심야약국", "야간약국", "약국", "pharmacy"]
            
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
                            
                            # 24시간 약국 여부 확인
                            pharmacy['is_24h'] = EnhancedKakaoAPI._is_24h_pharmacy(place['place_name'])
                            
                            # 실시간 상태 확인
                            status_info = RealTimeStatusChecker.check_pharmacy_status(pharmacy)
                            pharmacy.update(status_info)
                            
                            all_pharmacies.append(pharmacy)
            
            # 카테고리 검색 추가
            category_params = {
                "category_group_code": "PM9",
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
                        status_info = RealTimeStatusChecker.check_pharmacy_status(pharmacy)
                        pharmacy.update(status_info)
                        
                        all_pharmacies.append(pharmacy)
            
            # 우선순위에 따른 정렬 (운영 상태 > 거리)
            all_pharmacies.sort(key=lambda x: (x['priority'], x['distance']))
            
            return all_pharmacies[:20]
            
        except Exception as e:
            st.error(f"❌ 약국 검색 오류: {e}")
            return EnhancedKakaoAPI._get_fallback_pharmacies()
    
    @staticmethod
    def search_hospitals_comprehensive(lat: float, lon: float, radius: int = 5000) -> List[Dict]:
        """포괄적 병원 검색 - 응급실 우선 표시"""
        
        if Config.KAKAO_REST_API_KEY == "YOUR_KAKAO_REST_API_KEY":
            return EnhancedKakaoAPI._get_fallback_hospitals()
        
        all_hospitals = []
        hospital_names = set()
        
        try:
            headers = Config.get_kakao_headers()
            
            # 응급실/24시간 병원 우선 검색
            search_terms = [
                "응급실", "24시간병원", "대학병원", "종합병원", 
                "응급의료센터", "의료원", "병원"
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
                        category = place.get('category_name', '').lower()
                        if '약국' in category or '치과' in category or '한의원' in category:
                            continue
                        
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
                            
                            # 실시간 상태 확인
                            status_info = RealTimeStatusChecker.check_hospital_status(hospital)
                            hospital.update(status_info)
                            
                            all_hospitals.append(hospital)
            
            # 병원 카테고리 검색
            category_params = {
                "category_group_code": "HP8",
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
                        status_info = RealTimeStatusChecker.check_hospital_status(hospital)
                        hospital.update(status_info)
                        
                        all_hospitals.append(hospital)
            
            # 우선순위에 따른 정렬 (응급실 > 운영상태 > 거리)
            all_hospitals.sort(key=lambda x: (x['priority'], x['distance']))
            
            return all_hospitals[:15]
            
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
    def _get_fallback_pharmacies() -> List[Dict]:
        """폴백: 샘플 약국 데이터"""
        pharmacies = [
            {"name": "24시간 온누리약국", "address": "서울특별시 중구 명동길 14", "phone": "02-774-2404", "lat": 37.5636, "lon": 126.9834, "is_24h": True, "source": "샘플", "distance": 0.5},
            {"name": "홍대24시약국", "address": "서울특별시 마포구 양화로 160", "phone": "02-332-2475", "lat": 37.5512, "lon": 126.9227, "is_24h": True, "source": "샘플", "distance": 0.8},
            {"name": "강남약국", "address": "서울특별시 강남구 강남대로 396", "phone": "02-567-8900", "lat": 37.4999, "lon": 127.0364, "is_24h": False, "source": "샘플", "distance": 1.2}
        ]
        
        for pharmacy in pharmacies:
            status_info = RealTimeStatusChecker.check_pharmacy_status(pharmacy)
            pharmacy.update(status_info)
        
        return pharmacies
    
    @staticmethod
    def _get_fallback_hospitals() -> List[Dict]:
        """폴백: 샘플 병원 데이터"""
        hospitals = [
            {"name": "서울대학교병원", "address": "서울특별시 종로구 대학로 101", "phone": "02-2072-2114", "lat": 37.5799, "lon": 126.9974, "is_24h": True, "departments": ["응급의학과"], "source": "샘플", "distance": 1.5},
            {"name": "강남세브란스병원", "address": "서울특별시 강남구 언주로 211", "phone": "02-2019-3114", "lat": 37.5172, "lon": 127.0473, "is_24h": True, "departments": ["응급의학과"], "source": "샘플", "distance": 2.1},
            {"name": "강남구보건소", "address": "서울특별시 강남구 선릉로 326", "phone": "02-3423-5000", "lat": 37.5048, "lon": 127.0482, "is_24h": False, "departments": ["일반의"], "source": "샘플", "distance": 2.5}
        ]
        
        for hospital in hospitals:
            status_info = RealTimeStatusChecker.check_hospital_status(hospital)
            hospital.update(status_info)
        
        return hospitals

class RealTimeMapDrawer:
    """실시간 상태 반영 지도 생성"""
    
    @staticmethod
    def create_map(center_lat: float, center_lon: float, hospitals: List[Dict] = None, pharmacies: List[Dict] = None) -> folium.Map:
        m = folium.Map(location=[center_lat, center_lon], zoom_start=15, tiles='OpenStreetMap')
        
        # 현재 위치 마커
        folium.Marker(
            [center_lat, center_lon], 
            popup=folium.Popup(f"<b>📍 현재 위치</b><br>위도: {center_lat:.4f}<br>경도: {center_lon:.4f}", max_width=200), 
            icon=folium.Icon(color='red', icon='home', prefix='fa')
        ).add_to(m)
        
        # 병원 마커 - 운영 상태별 색상
        if hospitals:
            for hospital in hospitals:
                # 우선순위에 따른 마커 색상
                if hospital.get('priority', 4) == 1:  # 24시간
                    marker_color = 'darkblue'
                    icon_name = 'plus-circle'
                elif hospital.get('priority', 4) == 2:  # 운영중/응급실
                    marker_color = 'blue'
                    icon_name = 'plus-sign'
                elif hospital.get('priority', 4) == 3:  # 곧 종료
                    marker_color = 'orange'
                    icon_name = 'exclamation-sign'
                else:  # 휴무
                    marker_color = 'gray'
                    icon_name = 'minus-sign'
                
                popup_text = f"""
                <div style='min-width: 300px;'>
                <b>🏥 {hospital['name']}</b><br>
                📍 {hospital['address']}<br>
                📞 {hospital['phone']}<br>
                🏥 {', '.join(hospital.get('departments', ['일반의']))}<br>
                <span style='background: #{RealTimeMapDrawer._get_status_color(hospital.get('status_class', ''))}; 
                color: white; padding: 2px 6px; border-radius: 10px; font-weight: bold;'>
                {hospital.get('emoji', '🏥')} {hospital.get('status', '운영 중')}
                </span><br>
                📝 {hospital.get('detail', '')}<br>
                📏 거리: {hospital.get('distance', 0):.2f}km<br>
                🔗 출처: {hospital.get('source', '카카오API')}
                </div>
                """
                folium.Marker(
                    [hospital['lat'], hospital['lon']], 
                    popup=folium.Popup(popup_text, max_width=320), 
                    icon=folium.Icon(color=marker_color, icon=icon_name, prefix='fa')
                ).add_to(m)
        
        # 약국 마커 - 운영 상태별 색상
        if pharmacies:
            for pharmacy in pharmacies:
                # 우선순위에 따른 마커 색상
                if pharmacy.get('priority', 4) == 1:  # 24시간
                    marker_color = 'darkgreen'
                    icon_name = 'star'
                elif pharmacy.get('priority', 4) == 2:  # 운영중
                    marker_color = 'green'
                    icon_name = 'shopping-cart'
                elif pharmacy.get('priority', 4) == 3:  # 곧 종료
                    marker_color = 'orange'
                    icon_name = 'exclamation-sign'
                else:  # 휴무
                    marker_color = 'gray'
                    icon_name = 'minus-sign'
                
                popup_text = f"""
                <div style='min-width: 300px;'>
                <b>💊 {pharmacy['name']}</b><br>
                📍 {pharmacy['address']}<br>
                📞 {pharmacy['phone']}<br>
                <span style='background: #{RealTimeMapDrawer._get_status_color(pharmacy.get('status_class', ''))}; 
                color: white; padding: 2px 6px; border-radius: 10px; font-weight: bold;'>
                {pharmacy.get('emoji', '💊')} {pharmacy.get('status', '운영 중')}
                </span><br>
                📝 {pharmacy.get('detail', '')}<br>
                📏 거리: {pharmacy.get('distance', 0):.2f}km<br>
                🔗 출처: {pharmacy.get('source', '카카오API')}
                </div>
                """
                folium.Marker(
                    [pharmacy['lat'], pharmacy['lon']], 
                    popup=folium.Popup(popup_text, max_width=320), 
                    icon=folium.Icon(color=marker_color, icon=icon_name, prefix='fa')
                ).add_to(m)
        
        return m
    
    @staticmethod
    def _get_status_color(status_class: str) -> str:
        """상태별 색상 코드 반환"""
        color_map = {
            'status-24h': '0d6efd',
            'status-emergency': 'dc3545',
            'status-open': '28a745',
            'status-closing-soon': 'fd7e14',
            'status-closed': '6c757d'
        }
        return color_map.get(status_class, '6c757d')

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

def filter_by_operating_status(facilities: List[Dict], show_all: bool = False) -> Tuple[List[Dict], Dict]:
    """운영 상태별 필터링 및 통계"""
    if show_all:
        return facilities, {}
    
    # 현재 운영 중인 시설만 필터링
    operating_facilities = [f for f in facilities if f.get('is_open', False)]
    
    # 통계 계산
    stats = {
        'total': len(facilities),
        'operating': len(operating_facilities),
        'h24': len([f for f in facilities if f.get('priority', 4) == 1]),
        'emergency': len([f for f in facilities if f.get('priority', 4) == 2 and '응급' in f.get('status', '')]),
        'closing_soon': len([f for f in facilities if f.get('priority', 4) == 3]),
        'closed': len([f for f in facilities if not f.get('is_open', False)])
    }
    
    return operating_facilities, stats

def main():
    # 현재 시간 정보
    time_info = RealTimeStatusChecker.get_current_time_info()
    
    # 헤더
    st.markdown("<h1 class='main-header'>🚨 지금 열린 병원/약국 찾기</h1>", unsafe_allow_html=True)
    st.markdown("<p class='subtitle'>\"지금 당장 갈 수 있는 곳만 보여주기\"</p>", unsafe_allow_html=True)
    
    # 현재 시간 정보 강조 표시
    st.markdown(f"""
    <div class='time-info'>
        <h3>🕐 현재 시간: {time_info['formatted_time']} ({time_info['day_name']}요일)</h3>
        <p>
        {'🌙 야간 시간대입니다' if time_info['is_night'] else '☀️ 일반 진료 시간입니다'} | 
        {'📅 주말입니다' if time_info['is_weekend'] else '📅 평일입니다'}
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # 필터 토글
    st.markdown("""
    <div class='filter-toggle'>
        <h4>🔍 표시 옵션</h4>
    </div>
    """, unsafe_allow_html=True)
    
    col_filter1, col_filter2 = st.columns(2)
    with col_filter1:
        show_all = st.checkbox(
            "🔄 전체 보기 (운영 종료 포함)", 
            value=st.session_state.show_all,
            help="체크하면 운영 종료된 병원/약국도 표시됩니다"
        )
        st.session_state.show_all = show_all
    
    with col_filter2:
        if not show_all:
            st.success("✅ 현재 운영 중인 곳만 표시 (기본값)")
        else:
            st.info("🔄 전체 표시 모드")
    
    # 응급상황 안내
    if time_info['is_night'] or time_info['is_weekend']:
        st.markdown("""
        <div class='emergency-priority'>
            <h4>🚨 응급상황 안내</h4>
            <p>
            • <strong>응급상황:</strong> 119 (응급실 직행)<br>
            • <strong>응급의료정보:</strong> 1339<br>
            • <strong>24시간 응급실:</strong> 아래 지도에서 파란색 마커 확인
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    # 현재 위치 정보
    st.markdown(f"""
    <div style='background: #f8f9fa; padding: 1rem; border-radius: 8px; border-left: 4px solid #007bff; margin: 1rem 0;'>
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
        st.subheader("🏥 실시간 운영 병원")
        
        # 검색 반경 설정
        hospital_radius = st.selectbox("병원 검색 반경", [3000, 5000, 7000, 10000], index=1, format_func=lambda x: f"{x/1000:.0f}km")
        
        # 병원 검색
        with st.spinner("🔍 실시간 운영 상태를 확인하며 병원을 검색 중입니다..."):
            all_hospitals = EnhancedKakaoAPI.search_hospitals_comprehensive(
                st.session_state.user_lat, 
                st.session_state.user_lon, 
                hospital_radius
            )
        
        if all_hospitals:
            # 운영 상태별 필터링
            hospitals, stats = filter_by_operating_status(all_hospitals, show_all)
            
            # 통계 표시
            if stats:
                st.markdown(f"""
                <div class='stats-container'>
                    <h4>📊 병원 검색 결과 ({hospital_radius/1000:.0f}km 이내)</h4>
                    <p>
                    🏥 <strong>전체:</strong> {stats['total']}개 | 
                    ✅ <strong>운영 중:</strong> {stats['operating']}개 | 
                    🌙 <strong>24시간:</strong> {stats['h24']}개 | 
                    🚨 <strong>응급실:</strong> {stats['emergency']}개 | 
                    ⏰ <strong>곧 종료:</strong> {stats['closing_soon']}개 | 
                    ❌ <strong>휴무:</strong> {stats['closed']}개
                    </p>
                </div>
                """, unsafe_allow_html=True)
            
            # 지도 표시
            st.markdown(f"**🗺️ 실시간 운영 상태 지도**")
            hospital_map = RealTimeMapDrawer.create_map(st.session_state.user_lat, st.session_state.user_lon, hospitals)
            st_folium(hospital_map, width=700, height=500, key=f"hospital_map_{st.session_state.map_counter}")
            
            # 병원 리스트 (우선순위별 정렬)
            st.markdown(f"### 📋 병원 목록 ({len(hospitals)}개)")
            
            if not show_all and len(hospitals) == 0:
                st.warning("⚠️ 현재 운영 중인 병원이 없습니다. '전체 보기'를 선택하여 모든 병원을 확인하세요.")
            
            for i, hospital in enumerate(hospitals):
                with st.container():
                    st.markdown(f"""
                    <div class='facility-card'>
                        <div style='display: flex; justify-content: space-between; align-items: flex-start;'>
                            <div style='flex: 1;'>
                                <h4 style='margin: 0 0 0.5rem 0;'>{hospital['name']}</h4>
                                <p style='margin: 0.2rem 0; color: #666;'>📍 {hospital['address']}</p>
                                <p style='margin: 0.2rem 0; color: #666;'>📞 {hospital['phone']}</p>
                                <p style='margin: 0.2rem 0; color: #666;'>🏥 {', '.join(hospital.get('departments', ['일반의']))}</p>
                                <p style='margin: 0.5rem 0; font-size: 0.9rem; color: #555;'>{hospital.get('detail', '')}</p>
                            </div>
                            <div style='text-align: right; margin-left: 1rem;'>
                                <span class='distance-badge'>{hospital['distance']:.2f}km</span><br><br>
                                <span class='{hospital.get('status_class', 'status-closed')}'>
                                    {hospital.get('emoji', '🏥')} {hospital.get('status', '운영 중')}
                                </span>
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.warning("❌ 검색된 병원이 없습니다.")
    
    with tab2:
        st.subheader("💊 실시간 운영 약국")
        
        # 검색 반경 설정
        pharmacy_radius = st.selectbox("약국 검색 반경", [1000, 2000, 3000, 5000], index=2, format_func=lambda x: f"{x/1000:.0f}km")
        
        # 약국 검색
        with st.spinner("🔍 실시간 운영 상태를 확인하며 약국을 검색 중입니다..."):
            all_pharmacies = EnhancedKakaoAPI.search_pharmacies_comprehensive(
                st.session_state.user_lat, 
                st.session_state.user_lon, 
                pharmacy_radius
            )
        
        if all_pharmacies:
            # 운영 상태별 필터링
            pharmacies, stats = filter_by_operating_status(all_pharmacies, show_all)
            
            # 통계 표시
            if stats:
                st.markdown(f"""
                <div class='stats-container'>
                    <h4>📊 약국 검색 결과 ({pharmacy_radius/1000:.0f}km 이내)</h4>
                    <p>
                    💊 <strong>전체:</strong> {stats['total']}개 | 
                    ✅ <strong>운영 중:</strong> {stats['operating']}개 | 
                    🌙 <strong>24시간:</strong> {stats['h24']}개 | 
                    ⏰ <strong>곧 종료:</strong> {stats['closing_soon']}개 | 
                    ❌ <strong>휴무:</strong> {stats['closed']}개
                    </p>
                </div>
                """, unsafe_allow_html=True)
            
            # 지도 표시
            st.markdown(f"**🗺️ 실시간 운영 상태 지도**")
            pharmacy_map = RealTimeMapDrawer.create_map(st.session_state.user_lat, st.session_state.user_lon, pharmacies=pharmacies)
            st_folium(pharmacy_map, width=700, height=500, key=f"pharmacy_map_{st.session_state.map_counter}")
            
            # 약국 리스트 (우선순위별 정렬)
            st.markdown(f"### 📋 약국 목록 ({len(pharmacies)}개)")
            
            if not show_all and len(pharmacies) == 0:
                st.warning("⚠️ 현재 운영 중인 약국이 없습니다. '전체 보기'를 선택하여 모든 약국을 확인하세요.")
            
            for i, pharmacy in enumerate(pharmacies):
                with st.container():
                    st.markdown(f"""
                    <div class='facility-card'>
                        <div style='display: flex; justify-content: space-between; align-items: flex-start;'>
                            <div style='flex: 1;'>
                                <h4 style='margin: 0 0 0.5rem 0;'>{pharmacy['name']}</h4>
                                <p style='margin: 0.2rem 0; color: #666;'>📍 {pharmacy['address']}</p>
                                <p style='margin: 0.2rem 0; color: #666;'>📞 {pharmacy['phone']}</p>
                                <p style='margin: 0.5rem 0; font-size: 0.9rem; color: #555;'>{pharmacy.get('detail', '')}</p>
                                {'<p style="margin: 0.2rem 0; font-weight: bold; color: #0d6efd;">🌙 24시간 운영 약국</p>' if pharmacy.get('is_24h') else ''}
                            </div>
                            <div style='text-align: right; margin-left: 1rem;'>
                                <span class='distance-badge'>{pharmacy['distance']:.2f}km</span><br><br>
                                <span class='{pharmacy.get('status_class', 'status-closed')}'>
                                    {pharmacy.get('emoji', '💊')} {pharmacy.get('status', '운영 중')}
                                </span>
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.warning("❌ 검색된 약국이 없습니다.")
    
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666; font-size: 0.9rem; padding: 1rem;'>
        🚨 <strong>지금 열린 병원/약국 찾기</strong> | 실시간 운영 상태 확인<br>
        ✅ 현재 운영 중인 곳만 우선 표시 | 🌙 24시간 운영 시설 강조<br>
        🚨 <strong>응급상황:</strong> 119 | 📞 <strong>응급의료정보:</strong> 1339<br>
        ⚠️ 방문 전 전화 확인을 권장합니다
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
