"""
야간/공휴일 병원약국 찾기 앱 - 실시간 운영 중심 + 업종 필터링 강화
"지금 당장 갈 수 있는 곳만 보여주기" + "실제 의료시설만 표시"
"""

import streamlit as st
import streamlit.components.v1 as components
import folium
from streamlit_folium import st_folium
import pandas as pd
import requests
import json
from datetime import datetime, time
import time as time_module
import math
import os
import re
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

# CSS 스타일링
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
    
    .filtered-notice {
        background: #fff3cd;
        color: #856404;
        padding: 0.5rem 1rem;
        border-radius: 5px;
        border-left: 4px solid #ffc107;
        margin: 0.5rem 0;
        font-size: 0.9rem;
    }
    
    .facility-type-badge {
        background: #e3f2fd;
        color: #1976d2;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 0.75rem;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

class Config:
    """설정 관리 클래스"""
    KAKAO_REST_API_KEY = os.getenv('KAKAO_API_KEY', 'YOUR_KAKAO_REST_API_KEY')
    
    KAKAO_ADDRESS_SEARCH_URL = "https://dapi.kakao.com/v2/local/search/address.json"
    KAKAO_KEYWORD_SEARCH_URL = "https://dapi.kakao.com/v2/local/search/keyword.json"
    KAKAO_CATEGORY_SEARCH_URL = "https://dapi.kakao.com/v2/local/search/category.json"
    
    @classmethod
    def get_kakao_headers(cls):
        return {
            "Authorization": f"KakaoAK {cls.KAKAO_REST_API_KEY}",
            "KA": "sdk/1.0 os/web origin/localhost"
        }

class MedicalFacilityFilter:
    """의료시설 필터링 클래스"""
    
    VALID_MEDICAL_KEYWORDS = [
        '병원', '의원', '클리닉', '센터', '보건소', '의료원', 
        '요양병원', '한방병원', '치과병원', '정신병원',
        '재활병원', '전문병원', '종합병원', '대학병원'
    ]
    
    EXCLUDE_KEYWORDS = [
        # 음식점 키워드
        '떡볶이', '치킨', '피자', '족발', '보쌈', '찜닭', '순대', '국밥', '곱창', '막창',
        '삼겹살', '갈비', '불고기', '냉면', '라면', '우동', '파스타', '스테이크',
        '국물', '찌개', '탕', '전골', '부대찌개', '김치찌개', '된장찌개',
        # 카페/베이커리
        '카페', '커피', '베이커리', '제과', '케이크', '도넛', '빵집', 
        # 의류/액세서리
        '구두', '신발', '옷', '의류', '패션', '가방', '액세서리',
        # 미용 관련
        '미용실', '헤어샵', '네일샵', '피부관리실', '에스테틱',
        # 숙박업
        '펜션', '모텔', '호텔', '여관', '숙박',
        # 오락업
        '노래방', 'PC방', '게임', '오락실', '당구장',
        # 소매업
        '마트', '슈퍼', '편의점', '할인점', '쇼핑',
        # 주점
        '주점', '술집', '바', '호프', '맥주', '소주', '안주',
        # 교육
        '학원', '교육', '과외', '독서실', '도서관',
        # 기타 서비스업
        '은행', '보험', '부동산', '공인중개사',
        '자동차', '정비', '세차', '타이어', '카센터',
        '꽃집', '화훼', '원예', '식물',
        '세탁소', '빨래방', '드라이클리닝',
        # 배송/물류/운송업
        '익스프레스', '택배', '배송', '물류', '운송', '퀵서비스', '배달',
        # 행정/민원 서비스
        '민원', '발급', '청구', '행정', '사무소', '대행',
        # 기타 비의료 서비스
        '렌탈', '리스', '임대', '중고', '매입', '판매', '상사', '무역',
        '인테리어', '시공', '건설', '철거', '청소', '방역',
        '광고', '홍보', '마케팅', '기획', '컨설팅'
    ]
    
    VALID_PHARMACY_KEYWORDS = [
        '약국', 'pharmacy', '조제약국', '한약국', '온누리약국'
    ]
    
    EXCLUDE_PHARMACY_KEYWORDS = [
        '떡볶이', '치킨', '음식', '식당', '카페', '커피', '국물'
    ]
    
    @classmethod
    def is_valid_hospital(cls, name: str, category: str = '', address: str = '') -> bool:
        name_lower = name.lower()
        category_lower = category.lower()
        address_lower = address.lower()
        
        for exclude_word in cls.EXCLUDE_KEYWORDS:
            if exclude_word in name_lower:
                return False
        
        medical_categories = ['병원', '의원', '클리닉', '의료', '응급', '보건']
        if any(cat in category_lower for cat in medical_categories):
            return True
        
        for medical_word in cls.VALID_MEDICAL_KEYWORDS:
            if medical_word in name_lower:
                if not any(exclude in name_lower for exclude in cls.EXCLUDE_KEYWORDS):
                    return True
        
        medical_address_keywords = ['의료', '병원', '보건소', '의원']
        if any(addr_word in address_lower for addr_word in medical_address_keywords):
            return True
        
        return False
    
    @classmethod
    def is_valid_pharmacy(cls, name: str, category: str = '', address: str = '') -> bool:
        name_lower = name.lower()
        category_lower = category.lower()
        
        for exclude_word in cls.EXCLUDE_PHARMACY_KEYWORDS:
            if exclude_word in name_lower:
                return False
        
        if '약국' in category_lower or 'pharmacy' in category_lower:
            return True
        
        for pharmacy_word in cls.VALID_PHARMACY_KEYWORDS:
            if pharmacy_word in name_lower:
                return True
        
        return False
    
    @classmethod
    def get_medical_facility_type(cls, name: str, category: str = '') -> str:
        name_lower = name.lower()
        category_lower = category.lower()
        
        if '응급' in name_lower or '응급' in category_lower:
            return '응급의료센터'
        elif '대학병원' in name_lower:
            return '대학병원'
        elif '종합병원' in name_lower:
            return '종합병원'
        elif '보건소' in name_lower:
            return '보건소'
        elif '클리닉' in name_lower:
            return '클리닉'
        elif '의원' in name_lower:
            return '의원'
        elif '병원' in name_lower:
            return '병원'
        else:
            return '의료시설'

class RealTimeStatusChecker:
    """실시간 운영 상태 확인"""
    
    @staticmethod
    def get_current_time_info():
        now = datetime.now()
        return {
            'datetime': now,
            'hour': now.hour,
            'minute': now.minute,
            'weekday': now.weekday(),
            'is_weekend': now.weekday() >= 5,
            'is_night': now.hour >= 22 or now.hour < 7,
            'is_early_morning': 0 <= now.hour < 7,
            'is_late_night': 22 <= now.hour <= 23,
            'formatted_time': now.strftime('%Y-%m-%d %H:%M'),
            'day_name': ['월', '화', '수', '목', '금', '토', '일'][now.weekday()]
        }
    
    @staticmethod
    def check_hospital_status(hospital: Dict) -> Dict:
        time_info = RealTimeStatusChecker.get_current_time_info()
        
        if hospital.get('is_24h', False) or '응급' in hospital.get('name', '') or '대학병원' in hospital.get('name', ''):
            return {
                'status': '24시간 운영',
                'status_class': 'status-24h',
                'emoji': '🌙',
                'is_open': True,
                'priority': 1,
                'detail': '24시간 응급실 운영'
            }
        
        if "응급의학과" in hospital.get('departments', []):
            return {
                'status': '응급실 운영 중',
                'status_class': 'status-emergency',
                'emoji': '🚨',
                'is_open': True,
                'priority': 2,
                'detail': '응급실 24시간 운영'
            }
        
        if time_info['is_weekend']:
            return {
                'status': '주말 응급실만',
                'status_class': 'status-closed',
                'emoji': '❌',
                'is_open': False,
                'priority': 4,
                'detail': '응급실만 운영 (일반 진료 휴무)'
            }
        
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
        time_info = RealTimeStatusChecker.get_current_time_info()
        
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
    @staticmethod
    def get_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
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
    @staticmethod
    def search_pharmacies_comprehensive(lat: float, lon: float, radius: int = 3000) -> List[Dict]:
        if Config.KAKAO_REST_API_KEY == "YOUR_KAKAO_REST_API_KEY":
            return EnhancedKakaoAPI._get_fallback_pharmacies()
        
        all_pharmacies = []
        pharmacy_names = set()
        filtered_count = 0
        
        try:
            headers = Config.get_kakao_headers()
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
                        if not MedicalFacilityFilter.is_valid_pharmacy(
                            place['place_name'], 
                            place.get('category_name', ''),
                            place.get('address_name', '')
                        ):
                            filtered_count += 1
                            continue
                        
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
                                "category": place.get('category_name', '약국'),
                                "facility_type": "약국"
                            }
                            
                            pharmacy['is_24h'] = EnhancedKakaoAPI._is_24h_pharmacy(place['place_name'])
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
                    if not MedicalFacilityFilter.is_valid_pharmacy(
                        place['place_name'], 
                        place.get('category_name', ''),
                        place.get('address_name', '')
                    ):
                        filtered_count += 1
                        continue
                    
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
                            "category": place.get('category_name', '약국'),
                            "facility_type": "약국"
                        }
                        
                        pharmacy['is_24h'] = EnhancedKakaoAPI._is_24h_pharmacy(place['place_name'])
                        status_info = RealTimeStatusChecker.check_pharmacy_status(pharmacy)
                        pharmacy.update(status_info)
                        
                        all_pharmacies.append(pharmacy)
            
            all_pharmacies.sort(key=lambda x: (x['priority'], x['distance']))
            
            if filtered_count > 0:
                st.info(f"🔍 필터링: 약국이 아닌 {filtered_count}개 업소 제외")
            
            return all_pharmacies[:20]
            
        except Exception as e:
            st.error(f"❌ 약국 검색 오류: {e}")
            return EnhancedKakaoAPI._get_fallback_pharmacies()
    
    @staticmethod
    def search_hospitals_comprehensive(lat: float, lon: float, radius: int = 5000) -> List[Dict]:
        if Config.KAKAO_REST_API_KEY == "YOUR_KAKAO_REST_API_KEY":
            return EnhancedKakaoAPI._get_fallback_hospitals()
        
        all_hospitals = []
        hospital_names = set()
        filtered_count = 0
        
        try:
            headers = Config.get_kakao_headers()
            search_terms = [
                "응급실", "24시간병원", "대학병원", "종합병원", 
                "응급의료센터", "의료원", "병원", "의원", "클리닉"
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
                        if not MedicalFacilityFilter.is_valid_hospital(
                            place['place_name'], 
                            place.get('category_name', ''),
                            place.get('address_name', '')
                        ):
                            filtered_count += 1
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
                                "category": place.get('category_name', '병원'),
                                "facility_type": MedicalFacilityFilter.get_medical_facility_type(
                                    place['place_name'], 
                                    place.get('category_name', '')
                                )
                            }
                            
                            hospital['is_24h'] = EnhancedKakaoAPI._is_24h_hospital(place['place_name'])
                            hospital['departments'] = EnhancedKakaoAPI._extract_departments(place['place_name'], place.get('category_name', ''))
                            
                            status_info = RealTimeStatusChecker.check_hospital_status(hospital)
                            hospital.update(status_info)
                            
                            all_hospitals.append(hospital)
            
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
                    if not MedicalFacilityFilter.is_valid_hospital(
                        place['place_name'], 
                        place.get('category_name', ''),
                        place.get('address_name', '')
                    ):
                        filtered_count += 1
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
                            "source": "카카오API(카테고리)",
                            "category": place.get('category_name', '병원'),
                            "facility_type": MedicalFacilityFilter.get_medical_facility_type(
                                place['place_name'], 
                                place.get('category_name', '')
                            )
                        }
                        
                        hospital['is_24h'] = EnhancedKakaoAPI._is_24h_hospital(place['place_name'])
                        hospital['departments'] = EnhancedKakaoAPI._extract_departments(place['place_name'], place.get('category_name', ''))
                        status_info = RealTimeStatusChecker.check_hospital_status(hospital)
                        hospital.update(status_info)
                        
                        all_hospitals.append(hospital)
            
            all_hospitals.sort(key=lambda x: (x['priority'], x['distance']))
            
            if filtered_count > 0:
                st.info(f"🔍 필터링: 의료시설이 아닌 {filtered_count}개 업소 제외")
            
            return all_hospitals[:15]
            
        except Exception as e:
            st.error(f"❌ 병원 검색 오류: {e}")
            return EnhancedKakaoAPI._get_fallback_hospitals()
    
    @staticmethod
    def _is_24h_pharmacy(name: str) -> bool:
        keywords_24h = ["24시", "24시간", "온누리", "24", "심야", "야간"]
        return any(keyword in name for keyword in keywords_24h)
    
    @staticmethod
    def _is_24h_hospital(name: str) -> bool:
        keywords_24h = ["대학병원", "종합병원", "응급", "24시간", "의료원", "센터", "대학교병원"]
        return any(keyword in name for keyword in keywords_24h)
    
    @staticmethod
    def _extract_departments(name: str, category: str) -> List[str]:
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
        pharmacies = [
            {"name": "24시간 온누리약국", "address": "서울특별시 중구 명동길 14", "phone": "02-774-2404", "lat": 37.5636, "lon": 126.9834, "is_24h": True, "source": "샘플", "distance": 0.5, "facility_type": "약국"},
            {"name": "홍대24시약국", "address": "서울특별시 마포구 양화로 160", "phone": "02-332-2475", "lat": 37.5512, "lon": 126.9227, "is_24h": True, "source": "샘플", "distance": 0.8, "facility_type": "약국"},
            {"name": "강남약국", "address": "서울특별시 강남구 강남대로 396", "phone": "02-567-8900", "lat": 37.4999, "lon": 127.0364, "is_24h": False, "source": "샘플", "distance": 1.2, "facility_type": "약국"}
        ]
        
        for pharmacy in pharmacies:
            status_info = RealTimeStatusChecker.check_pharmacy_status(pharmacy)
            pharmacy.update(status_info)
        
        return pharmacies
    
    @staticmethod
    def _get_fallback_hospitals() -> List[Dict]:
        hospitals = [
            {"name": "서울대학교병원", "address": "서울특별시 종로구 대학로 101", "phone": "02-2072-2114", "lat": 37.5799, "lon": 126.9974, "is_24h": True, "departments": ["응급의학과"], "source": "샘플", "distance": 1.5, "facility_type": "대학병원"},
            {"name": "강남세브란스병원", "address": "서울특별시 강남구 언주로 211", "phone": "02-2019-3114", "lat": 37.5172, "lon": 127.0473, "is_24h": True, "departments": ["응급의학과"], "source": "샘플", "distance": 2.1, "facility_type": "대학병원"},
            {"name": "강남구보건소", "address": "서울특별시 강남구 선릉로 326", "phone": "02-3423-5000", "lat": 37.5048, "lon": 127.0482, "is_24h": False, "departments": ["일반의"], "source": "샘플", "distance": 2.5, "facility_type": "보건소"}
        ]
        
        for hospital in hospitals:
            status_info = RealTimeStatusChecker.check_hospital_status(hospital)
            hospital.update(status_info)
        
        return hospitals

def create_map(center_lat: float, center_lon: float, hospitals: List[Dict] = None, pharmacies: List[Dict] = None):
    m = folium.Map(location=[center_lat, center_lon], zoom_start=15, tiles='OpenStreetMap')
    
    folium.Marker(
        [center_lat, center_lon], 
        popup=folium.Popup(f"<b>📍 현재 위치</b><br>위도: {center_lat:.4f}<br>경도: {center_lon:.4f}", max_width=200), 
        icon=folium.Icon(color='red', icon='home', prefix='fa')
    ).add_to(m)
    
    if hospitals:
        for hospital in hospitals:
            if hospital.get('priority', 4) == 1:
                marker_color = 'darkblue'
                icon_name = 'plus-circle'
            elif hospital.get('priority', 4) == 2:
                marker_color = 'blue'
                icon_name = 'plus-sign'
            elif hospital.get('priority', 4) == 3:
                marker_color = 'orange'
                icon_name = 'exclamation-sign'
            else:
                marker_color = 'gray'
                icon_name = 'minus-sign'
            
            popup_text = f"""
            <div style='min-width: 320px;'>
            <b>🏥 {hospital['name']}</b><br>
            📋 {hospital.get('facility_type', '의료시설')}<br>
            📍 {hospital['address']}<br>
            📞 {hospital['phone']}<br>
            🏥 {', '.join(hospital.get('departments', ['일반의']))}<br>
            {hospital.get('emoji', '🏥')} {hospital.get('status', '운영 중')}<br>
            📝 {hospital.get('detail', '')}<br>
            📏 거리: {hospital.get('distance', 0):.2f}km
            </div>
            """
            folium.Marker(
                [hospital['lat'], hospital['lon']], 
                popup=folium.Popup(popup_text, max_width=340), 
                icon=folium.Icon(color=marker_color, icon=icon_name, prefix='fa')
            ).add_to(m)
    
    if pharmacies:
        for pharmacy in pharmacies:
            if pharmacy.get('priority', 4) == 1:
                marker_color = 'darkgreen'
                icon_name = 'star'
            elif pharmacy.get('priority', 4) == 2:
                marker_color = 'green'
                icon_name = 'shopping-cart'
            elif pharmacy.get('priority', 4) == 3:
                marker_color = 'orange'
                icon_name = 'exclamation-sign'
            else:
                marker_color = 'gray'
                icon_name = 'minus-sign'
            
            popup_text = f"""
            <div style='min-width: 320px;'>
            <b>💊 {pharmacy['name']}</b><br>
            📋 {pharmacy.get('facility_type', '약국')}<br>
            📍 {pharmacy['address']}<br>
            📞 {pharmacy['phone']}<br>
            {pharmacy.get('emoji', '💊')} {pharmacy.get('status', '운영 중')}<br>
            📝 {pharmacy.get('detail', '')}<br>
            📏 거리: {pharmacy.get('distance', 0):.2f}km
            </div>
            """
            folium.Marker(
                [pharmacy['lat'], pharmacy['lon']], 
                popup=folium.Popup(popup_text, max_width=340), 
                icon=folium.Icon(color=marker_color, icon=icon_name, prefix='fa')
            ).add_to(m)
    
    return m

def update_location(address: str):
    coords = LocationUtils.geocode_address_with_kakao(address)
    if coords:
        st.session_state.user_lat, st.session_state.user_lon = coords
        st.session_state.current_address = address
        st.session_state.location_updated = True
        st.session_state.map_counter += 1
        return True
    return False

def filter_by_operating_status(facilities: List[Dict], show_all: bool = False) -> Tuple[List[Dict], Dict]:
    if show_all:
        return facilities, {}
    
    operating_facilities = [f for f in facilities if f.get('is_open', False)]
    
    stats = {
        'total': len(facilities),
        'operating': len(operating_facilities),
        'h24': len([f for f in facilities if f.get('priority', 4) == 1]),
        'emergency': len([f for f in facilities if f.get('priority', 4) == 2 and '응급' in f.get('status', '')]),
        'closing_soon': len([f for f in facilities if f.get('priority', 4) == 3]),
        'closed': len([f for f in facilities if not f.get('is_open', False)])
    }
    
    return operating_facilities, stats

def add_gps_location_button():
    """GPS 위치 확인 버튼 추가"""
    
    gps_html = """
    <div style="
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 15px;
        text-align: center;
        margin: 1.5rem 0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    ">
        <h3 style="margin: 0 0 1rem 0;">📱 GPS로 정확한 위치 찾기</h3>
        
        <button onclick="getGPSLocation()" style="
            background: white;
            color: #667eea;
            border: none;
            padding: 0.8rem 2rem;
            border-radius: 25px;
            cursor: pointer;
            font-weight: bold;
            font-size: 1rem;
            margin: 0.5rem;
            box-shadow: 0 2px 10px rgba(0,0,0,0.2);
            transition: all 0.3s ease;
        " onmouseover="this.style.transform='scale(1.05)'" onmouseout="this.style.transform='scale(1)'">
            🌍 현재 위치 확인
        </button>
        
        <div id="gps-status" style="
            margin-top: 1rem;
            font-size: 0.9rem;
            opacity: 0.9;
        ">
            📍 GPS로 주변 병원/약국을 정확하게 찾아드립니다
        </div>
        
        <div id="gps-result" style="
            background: rgba(255,255,255,0.15);
            border-radius: 10px;
            padding: 1rem;
            margin-top: 1rem;
            display: none;
        "></div>
    </div>

    <script>
    function getGPSLocation() {
        const statusDiv = document.getElementById('gps-status');
        const resultDiv = document.getElementById('gps-result');
        
        if (!navigator.geolocation) {
            statusDiv.innerHTML = '❌ 이 브라우저는 GPS를 지원하지 않습니다';
            statusDiv.style.color = '#ffcccb';
            return;
        }
        
        statusDiv.innerHTML = '🔍 GPS로 정확한 위치를 확인하는 중...';
        
        const options = {
            enableHighAccuracy: true,
            timeout: 15000,
            maximumAge: 30000
        };
        
        navigator.geolocation.getCurrentPosition(
            function(position) {
                const lat = position.coords.latitude;
                const lon = position.coords.longitude;
                const accuracy = position.coords.accuracy;
                
                statusDiv.innerHTML = '✅ GPS 위치 확인 완료! 페이지를 새로고침합니다...';
                
                resultDiv.style.display = 'block';
                resultDiv.innerHTML = `
                    <strong>📍 현재 GPS 위치</strong><br>
                    위도: ${lat.toFixed(6)}<br>
                    경도: ${lon.toFixed(6)}<br>
                    정확도: ±${Math.round(accuracy)}m
                `;
                
                // URL 파라미터로 GPS 좌표 전달 후 새로고침
                const currentUrl = new URL(window.location);
                currentUrl.searchParams.set('gps_lat', lat);
                currentUrl.searchParams.set('gps_lon', lon);
                currentUrl.searchParams.set('gps_accuracy', accuracy);
                
                setTimeout(() => {
                    window.location.href = currentUrl.toString();
                }, 1500);
            },
            function(error) {
                let errorMsg = '';
                switch(error.code) {
                    case error.PERMISSION_DENIED:
                        errorMsg = '❌ 위치 접근 권한이 필요합니다<br>📱 브라우저 설정에서 위치 권한을 허용해주세요';
                        break;
                    case error.POSITION_UNAVAILABLE:
                        errorMsg = '❌ GPS 위치를 가져올 수 없습니다<br>📡 실외에서 다시 시도해주세요';
                        break;
                    case error.TIMEOUT:
                        errorMsg = '⏰ 위치 확인 시간 초과<br>🔄 다시 시도해주세요';
                        break;
                    default:
                        errorMsg = '❌ 위치 확인 중 오류 발생';
                }
                
                statusDiv.innerHTML = errorMsg;
                statusDiv.style.color = '#ffcccb';
                
                resultDiv.style.display = 'block';
                resultDiv.innerHTML = `
                    <div style="background: rgba(255,255,255,0.2); padding: 0.8rem; border-radius: 8px;">
                        💡 <strong>다른 방법:</strong><br>
                        사이드바에서 주소를 직접 입력하시거나<br>
                        빠른 지역 선택을 이용해주세요
                    </div>
                `;
            },
            options
        );
    }
    </script>
    """
    
    components.html(gps_html, height=300)

def check_gps_params():
    """URL 파라미터에서 GPS 좌표 확인 및 적용"""
    try:
        # Streamlit의 query_params 확인
        params = st.query_params
        
        if 'gps_lat' in params and 'gps_lon' in params:
            lat = float(params['gps_lat'])
            lon = float(params['gps_lon'])
            accuracy = float(params.get('gps_accuracy', 0))
            
            # 세션 상태 업데이트
            st.session_state.user_lat = lat
            st.session_state.user_lon = lon
            st.session_state.location_source = "GPS"
            st.session_state.location_updated = True
            st.session_state.map_counter += 1
            
            # 역지오코딩으로 주소 확인
            try:
                if Config.KAKAO_REST_API_KEY != "YOUR_KAKAO_REST_API_KEY":
                    headers = Config.get_kakao_headers()
                    params_reverse = {
                        "x": lon,
                        "y": lat,
                        "input_coord": "WGS84"
                    }
                    
                    response = requests.get(
                        "https://dapi.kakao.com/v2/local/geo/coord2address.json",
                        headers=headers,
                        params=params_reverse,
                        timeout=10
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        if data['documents']:
                            result = data['documents'][0]
                            if result.get('road_address'):
                                address = result['road_address']['address_name']
                            elif result.get('address'):
                                address = result['address']['address_name']
                            else:
                                address = f"GPS 위치 (위도: {lat:.4f}, 경도: {lon:.4f})"
                            
                            st.session_state.current_address = address
                        else:
                            st.session_state.current_address = f"GPS 위치 (위도: {lat:.4f}, 경도: {lon:.4f})"
                else:
                    st.session_state.current_address = f"GPS 위치 (위도: {lat:.4f}, 경도: {lon:.4f})"
            except:
                st.session_state.current_address = f"GPS 위치 (위도: {lat:.4f}, 경도: {lon:.4f})"
            
            # URL 파라미터 정리
            st.query_params.clear()
            
            return True, accuracy
    except:
        pass
    
    return False, 0

def main():
    # GPS 파라미터 확인
    gps_updated, accuracy = check_gps_params()
    
    time_info = RealTimeStatusChecker.get_current_time_info()
    
    st.markdown("<h1 class='main-header'>🚨 지금 열린 병원/약국 찾기</h1>", unsafe_allow_html=True)
    st.markdown("<p class='subtitle'>\"지금 당장 갈 수 있는 곳만 보여주기\" + \"GPS 위치 지원\"</p>", unsafe_allow_html=True)
    
    # GPS 업데이트 성공 시 알림
    if gps_updated:
        st.success(f"✅ GPS로 위치가 업데이트되었습니다! (정확도: ±{accuracy:.0f}m)")
        st.balloons()
    
    # GPS 위치 확인 버튼 추가
    add_gps_location_button()
    
    # 현재 위치 소스 표시
    if hasattr(st.session_state, 'location_source') and st.session_state.location_source == "GPS":
        st.info("🛰️ GPS로 확인된 위치를 사용하고 있습니다")
    else:
        st.info("🏠 수동으로 설정된 위치를 사용하고 있습니다")
    
    st.markdown("""
    <div class='filtered-notice'>
        ✨ <strong>업종 필터링 강화:</strong> "응급실국물떡볶이", "합정구두 종합병원" 같은 음식점/기타 업종은 자동으로 제외됩니다.
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown(f"""
    <div class='time-info'>
        <h3>🕐 현재 시간: {time_info['formatted_time']} ({time_info['day_name']}요일)</h3>
        <p>
        {'🌙 야간 시간대입니다' if time_info['is_night'] else '☀️ 일반 진료 시간입니다'} | 
        {'📅 주말입니다' if time_info['is_weekend'] else '📅 평일입니다'}
        </p>
    </div>
    """, unsafe_allow_html=True)
    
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
    
    st.markdown(f"""
    <div style='background: #f8f9fa; padding: 1rem; border-radius: 8px; border-left: 4px solid #007bff; margin: 1rem 0;'>
        <h4>📍 현재 설정된 위치</h4>
        <p><strong>주소:</strong> {st.session_state.current_address}</p>
        <p><strong>좌표:</strong> 위도 {st.session_state.user_lat:.4f}, 경도 {st.session_state.user_lon:.4f}</p>
    </div>
    """, unsafe_allow_html=True)
    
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
    
    tab1, tab2 = st.tabs(["🏥 병원 찾기", "💊 약국 찾기"])
    
    with tab1:
        st.subheader("🏥 실시간 운영 병원 (의료시설만)")
        
        hospital_radius = st.selectbox("병원 검색 반경", [3000, 5000, 7000, 10000], index=1, format_func=lambda x: f"{x/1000:.0f}km")
        
        with st.spinner("🔍 실시간 운영 상태를 확인하며 실제 의료시설만 검색 중입니다..."):
            all_hospitals = EnhancedKakaoAPI.search_hospitals_comprehensive(
                st.session_state.user_lat, 
                st.session_state.user_lon, 
                hospital_radius
            )
        
        if all_hospitals:
            hospitals, stats = filter_by_operating_status(all_hospitals, show_all)
            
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
            
            st.markdown(f"**🗺️ 실시간 운영 상태 지도**")
            hospital_map = create_map(st.session_state.user_lat, st.session_state.user_lon, hospitals)
            st_folium(hospital_map, width=700, height=500, key=f"hospital_map_{st.session_state.map_counter}")
            
            st.markdown(f"### 📋 병원 목록 ({len(hospitals)}개)")
            
            if not show_all and len(hospitals) == 0:
                st.warning("⚠️ 현재 운영 중인 병원이 없습니다. '전체 보기'를 선택하여 모든 병원을 확인하세요.")
            
            for i, hospital in enumerate(hospitals):
                with st.container():
                    st.markdown(f"""
                    <div class='facility-card'>
                        <div style='display: flex; justify-content: space-between; align-items: flex-start;'>
                            <div style='flex: 1;'>
                                <div style='display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem;'>
                                    <h4 style='margin: 0;'>{hospital['name']}</h4>
                                    <span class='facility-type-badge'>
                                        {hospital.get('facility_type', '의료시설')}
                                    </span>
                                </div>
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
        st.subheader("💊 실시간 운영 약국 (약국만)")
        
        pharmacy_radius = st.selectbox("약국 검색 반경", [1000, 2000, 3000, 5000], index=2, format_func=lambda x: f"{x/1000:.0f}km")
        
        with st.spinner("🔍 실시간 운영 상태를 확인하며 실제 약국만 검색 중입니다..."):
            all_pharmacies = EnhancedKakaoAPI.search_pharmacies_comprehensive(
                st.session_state.user_lat, 
                st.session_state.user_lon, 
                pharmacy_radius
            )
        
        if all_pharmacies:
            pharmacies, stats = filter_by_operating_status(all_pharmacies, show_all)
            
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
            
            st.markdown(f"**🗺️ 실시간 운영 상태 지도**")
            pharmacy_map = create_map(st.session_state.user_lat, st.session_state.user_lon, pharmacies=pharmacies)
            st_folium(pharmacy_map, width=700, height=500, key=f"pharmacy_map_{st.session_state.map_counter}")
            
            st.markdown(f"### 📋 약국 목록 ({len(pharmacies)}개)")
            
            if not show_all and len(pharmacies) == 0:
                st.warning("⚠️ 현재 운영 중인 약국이 없습니다. '전체 보기'를 선택하여 모든 약국을 확인하세요.")
            
            for i, pharmacy in enumerate(pharmacies):
                with st.container():
                    st.markdown(f"""
                    <div class='facility-card'>
                        <div style='display: flex; justify-content: space-between; align-items: flex-start;'>
                            <div style='flex: 1;'>
                                <div style='display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem;'>
                                    <h4 style='margin: 0;'>{pharmacy['name']}</h4>
                                    <span class='facility-type-badge'>
                                        {pharmacy.get('facility_type', '약국')}
                                    </span>
                                </div>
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
        🚨 <strong>지금 열린 병원/약국 찾기</strong> | 실시간 운영 상태 확인 + 업종 필터링<br>
        ✅ 현재 운영 중인 곳만 우선 표시 | 🌙 24시간 운영 시설 강조<br>
        🔍 <strong>필터링 강화:</strong> 음식점/기타 업종 자동 제외<br>
        🚨 <strong>응급상황:</strong> 119 | 📞 <strong>응급의료정보:</strong> 1339<br>
        ⚠️ 방문 전 전화 확인을 권장합니다
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
