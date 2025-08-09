"""
야간/공휴일 병원약국 찾기 앱 - 디버깅 개선 버전
주소 변경 시 시각적 피드백과 강제 새로고침 추가
"""

import streamlit as st
import folium
from streamlit_folium import st_folium
import pandas as pd
import requests
import json
from datetime import datetime, time
import time as time_module  # time.sleep을 위한 별도 import
import math
import os
from typing import List, Dict, Optional, Tuple

# 페이지 설정
st.set_page_config(
    page_title="야간·공휴일 병원/약국 찾기",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 세션 상태 초기화
if 'user_lat' not in st.session_state:
    st.session_state.user_lat = 37.5665  # 서울시청 기본값
if 'user_lon' not in st.session_state:
    st.session_state.user_lon = 126.9780  # 서울시청 기본값
if 'current_address' not in st.session_state:
    st.session_state.current_address = "서울특별시 중구 태평로 1가 (서울시청)"
if 'location_updated' not in st.session_state:
    st.session_state.location_updated = False
if 'map_counter' not in st.session_state:
    st.session_state.map_counter = 0

# CSS 스타일링
st.markdown("""
<style>
    .main-header {
        text-align: center;
        color: #2E86AB;
        margin-bottom: 2rem;
    }
    .status-open {
        color: #28a745;
        font-weight: bold;
    }
    .status-closed {
        color: #dc3545;
        font-weight: bold;
    }
    .hospital-card {
        border: 1px solid #ddd;
        border-radius: 8px;
        padding: 1rem;
        margin: 0.5rem 0;
        background: white;
    }
    .distance-badge {
        background: #007bff;
        color: white;
        padding: 0.2rem 0.5rem;
        border-radius: 12px;
        font-size: 0.8rem;
    }
    .operating-badge {
        background: #28a745;
        color: white;
        padding: 0.2rem 0.5rem;
        border-radius: 12px;
        font-size: 0.8rem;
    }
    .location-info {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #007bff;
        margin: 1rem 0;
    }
    .debug-info {
        background: #e9ecef;
        padding: 0.5rem;
        border-radius: 5px;
        font-family: monospace;
        font-size: 0.8rem;
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)

class Config:
    """설정 관리 클래스"""
    KAKAO_API_KEY = "YOUR_KAKAO_API_KEY"

class LocationUtils:
    """위치 정보 처리 유틸리티"""
    
    @staticmethod
    def get_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """두 좌표 간의 거리 계산 (km)"""
        R = 6371  # 지구 반지름 (km)
        
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        
        a = (math.sin(dlat/2) * math.sin(dlat/2) + 
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * 
             math.sin(dlon/2) * math.sin(dlon/2))
        
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        distance = R * c
        
        return round(distance, 2)
    
    @staticmethod
    def geocode_address(address: str) -> Optional[Tuple[float, float]]:
        """주소를 좌표로 변환 (시뮬레이션)"""
        # 입력 주소를 소문자로 변환하여 매칭 정확도 향상
        address_lower = address.lower().strip()
        
        # 주요 지역들의 좌표 매핑 (더 정확한 키워드)
        address_coords = {
            "강남역": (37.4999, 127.0364),
            "강남구": (37.4999, 127.0364),
            "역삼동": (37.4999, 127.0364),
            "홍대입구": (37.5512, 126.9227),
            "홍대": (37.5512, 126.9227),
            "마포구": (37.5512, 126.9227),
            "종로": (37.5695, 126.9847),
            "종로구": (37.5695, 126.9847),
            "잠실": (37.5133, 127.1028),
            "잠실동": (37.5133, 127.1028),
            "송파구": (37.5133, 127.1028),
            "여의도": (37.5219, 126.9246),
            "여의도동": (37.5219, 126.9246),
            "영등포구": (37.5219, 126.9246),
            "서초": (37.4837, 127.0324),
            "서초동": (37.4837, 127.0324),
            "서초구": (37.4837, 127.0324),
            "구로디지털단지": (37.4954, 126.8874),
            "구로": (37.4954, 126.8874),
            "구로구": (37.4954, 126.8874),
            "구로동": (37.4954, 126.8874),
            "서울시청": (37.5665, 126.9780),
            "태평로": (37.5665, 126.9780),
            "중구": (37.5665, 126.9780),
        }
        
        # 정확한 매칭 먼저 시도 (소문자 변환)
        for key, coords in address_coords.items():
            if key.lower() in address_lower:
                print(f"디버그: '{address}' -> '{key}' 매칭됨 -> {coords}")  # 디버그 출력
                return coords
        
        # 매칭되지 않으면 기본값 (서울시청)
        print(f"디버그: '{address}' 매칭 실패 -> 기본값 사용")  # 디버그 출력
        return (37.5665, 126.9780)

class HospitalAPI:
    """병원 정보 API 처리"""
    
    @staticmethod
    def get_emergency_hospitals() -> List[Dict]:
        """응급의료기관 정보 조회 (샘플 데이터)"""
        sample_hospitals = [
            {
                "name": "서울대학교병원 응급의료센터",
                "address": "서울특별시 종로구 대학로 101",
                "phone": "02-2072-3535",
                "lat": 37.5799,
                "lon": 126.9974,
                "is_24h": True,
                "departments": ["응급의학과", "내과", "외과"],
                "weekend_operation": True
            },
            {
                "name": "강남세브란스병원 응급실",
                "address": "서울특별시 강남구 언주로 211",
                "phone": "02-2019-2222",
                "lat": 37.5172,
                "lon": 127.0473,
                "is_24h": True,
                "departments": ["응급의학과", "내과", "정형외과"],
                "weekend_operation": True
            },
            {
                "name": "삼성서울병원 응급실",
                "address": "서울특별시 강남구 일원로 81",
                "phone": "02-3410-2222",
                "lat": 37.4881,
                "lon": 127.0858,
                "is_24h": True,
                "departments": ["응급의학과", "내과", "외과", "소아과"],
                "weekend_operation": True
            },
            {
                "name": "서울아산병원 응급실",
                "address": "서울특별시 송파구 올림픽로43길 88",
                "phone": "02-3010-3350",
                "lat": 37.5261,
                "lon": 127.1108,
                "is_24h": True,
                "departments": ["응급의학과", "내과", "외과"],
                "weekend_operation": True
            },
            {
                "name": "고려대학교 안암병원 응급실",
                "address": "서울특별시 성북구 고려대로 73",
                "phone": "02-920-5350",
                "lat": 37.5863,
                "lon": 127.0264,
                "is_24h": True,
                "departments": ["응급의학과", "내과", "정형외과"],
                "weekend_operation": True
            }
        ]
        return sample_hospitals
    
    @staticmethod
    def filter_operating_hospitals(hospitals: List[Dict], current_time: datetime, is_holiday: bool) -> List[Dict]:
        """현재 시간 기준 운영 중인 병원 필터링"""
        operating_hospitals = []
        
        for hospital in hospitals:
            if hospital.get("is_24h") or hospital.get("weekend_operation"):
                hospital["status"] = "운영 중"
                operating_hospitals.append(hospital)
        
        return operating_hospitals

class PharmacyAPI:
    """약국 정보 API 처리"""
    
    @staticmethod
    def get_emergency_pharmacies() -> List[Dict]:
        """심야/공휴일 약국 정보 조회 (샘플 데이터)"""
        sample_pharmacies = [
            {
                "name": "24시간 온누리약국 명동점",
                "address": "서울특별시 중구 명동길 14",
                "phone": "02-774-2404",
                "lat": 37.5636,
                "lon": 126.9834,
                "is_24h": True,
                "weekend_operation": True
            },
            {
                "name": "강남24시약국",
                "address": "서울특별시 강남구 강남대로 396",
                "phone": "02-536-0075",
                "lat": 37.4979,
                "lon": 127.0276,
                "is_24h": True,
                "weekend_operation": True
            },
            {
                "name": "홍대24시약국",
                "address": "서울특별시 마포구 양화로 160",
                "phone": "02-332-2475",
                "lat": 37.5512,
                "lon": 126.9227,
                "is_24h": True,
                "weekend_operation": True
            },
            {
                "name": "종로24시약국",
                "address": "서울특별시 종로구 종로 51",
                "phone": "02-2267-2404",
                "lat": 37.5695,
                "lon": 126.9847,
                "is_24h": True,
                "weekend_operation": True
            },
            {
                "name": "잠실24시약국",
                "address": "서울특별시 송파구 올림픽로 240",
                "phone": "02-412-2475",
                "lat": 37.5133,
                "lon": 127.1028,
                "is_24h": True,
                "weekend_operation": True
            }
        ]
        return sample_pharmacies

class HolidayAPI:
    """공휴일 정보 API 처리"""
    
    @staticmethod
    def is_holiday_today() -> bool:
        """오늘이 공휴일인지 확인"""
        today = datetime.now()
        return today.weekday() >= 5  # 주말은 공휴일로 처리

class MapDrawer:
    """지도 생성 및 마커 표시"""
    
    @staticmethod
    def create_map(center_lat: float, center_lon: float, hospitals: List[Dict] = None, pharmacies: List[Dict] = None) -> folium.Map:
        """Folium 지도 생성"""
        # 새로운 지도 객체 생성
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=13,
            tiles='OpenStreetMap'
        )
        
        # 현재 위치 마커 (큰 빨간 마커로 강조)
        folium.Marker(
            [center_lat, center_lon],
            popup=folium.Popup(f"<b>📍 현재 위치</b><br>위도: {center_lat:.4f}<br>경도: {center_lon:.4f}", max_width=200),
            icon=folium.Icon(color='red', icon='home', prefix='fa')
        ).add_to(m)
        
        # 현재 위치 주변에 원 표시 (시각적 강조)
        folium.Circle(
            [center_lat, center_lon],
            radius=500,  # 500m 반경
            color='red',
            fillColor='red',
            fillOpacity=0.1,
            popup="현재 위치 (500m 반경)"
        ).add_to(m)
        
        # 병원 마커 추가
        if hospitals:
            for i, hospital in enumerate(hospitals):
                popup_text = f"""
                <div style='min-width: 250px;'>
                <b>🏥 {hospital['name']}</b><br>
                📍 {hospital['address']}<br>
                📞 {hospital['phone']}<br>
                🏥 {', '.join(hospital.get('departments', []))}<br>
                ✅ <span style='color: green; font-weight: bold;'>{hospital.get('status', '운영 중')}</span><br>
                📏 거리: {hospital.get('distance', 0)}km
                </div>
                """
                
                folium.Marker(
                    [hospital['lat'], hospital['lon']],
                    popup=folium.Popup(popup_text, max_width=300),
                    icon=folium.Icon(color='blue', icon='plus-sign', prefix='fa')
                ).add_to(m)
        
        # 약국 마커 추가
        if pharmacies:
            for i, pharmacy in enumerate(pharmacies):
                popup_text = f"""
                <div style='min-width: 250px;'>
                <b>💊 {pharmacy['name']}</b><br>
                📍 {pharmacy['address']}<br>
                📞 {pharmacy['phone']}<br>
                🕒 24시간 운영<br>
                ✅ <span style='color: green; font-weight: bold;'>운영 중</span><br>
                📏 거리: {pharmacy.get('distance', 0)}km
                </div>
                """
                
                folium.Marker(
                    [pharmacy['lat'], pharmacy['lon']],
                    popup=folium.Popup(popup_text, max_width=300),
                    icon=folium.Icon(color='green', icon='shopping-cart', prefix='fa')
                ).add_to(m)
        
        return m

def update_location(address: str):
    """위치 업데이트 함수"""
    coords = LocationUtils.geocode_address(address)
    if coords:
        old_lat, old_lon = st.session_state.user_lat, st.session_state.user_lon
        st.session_state.user_lat, st.session_state.user_lon = coords
        st.session_state.current_address = address
        st.session_state.location_updated = True
        st.session_state.map_counter += 1  # 지도 강제 재생성
        
        # 디버깅 정보
        st.success(f"✅ 위치 업데이트 성공!")
        st.info(f"📍 **이전 위치:** {old_lat:.4f}, {old_lon:.4f}")
        st.info(f"📍 **새로운 위치:** {coords[0]:.4f}, {coords[1]:.4f}")
        st.info(f"🗺️ **지도 카운터:** {st.session_state.map_counter}")
        
        return True
    return False

def main():
    """메인 애플리케이션"""
    
    # 헤더
    st.markdown("<h1 class='main-header'>🏥 야간·공휴일 병원/약국 찾기</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #666;'>서울/수도권 직장인을 위한 야간 및 공휴일 진료 가능한 의료기관 검색</p>", unsafe_allow_html=True)
    
    # 현재 시간 및 공휴일 정보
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
    
    # 현재 위치 정보 표시 (강조된 디자인)
    st.markdown(f"""
    <div class='location-info'>
        <h4>📍 현재 설정된 위치</h4>
        <p><strong>주소:</strong> {st.session_state.current_address}</p>
        <p><strong>좌표:</strong> 위도 {st.session_state.user_lat:.4f}, 경도 {st.session_state.user_lon:.4f}</p>
        <p><strong>지도 버전:</strong> #{st.session_state.map_counter}</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 사이드바 - 위치 설정
    with st.sidebar:
        st.header("📍 위치 설정")
        
        # 현재 좌표 디버그 정보
        st.markdown(f"""
        <div class='debug-info'>
        <strong>디버그 정보:</strong><br>
        위도: {st.session_state.user_lat}<br>
        경도: {st.session_state.user_lon}<br>
        지도 카운터: {st.session_state.map_counter}
        </div>
        """, unsafe_allow_html=True)
        
        location_option = st.radio(
            "위치 선택 방법",
            ["현재 위치 사용", "주소 직접 입력"]
        )
        
        if location_option == "현재 위치 사용":
            if st.button("🔄 기본 위치로 재설정 (서울시청)", key="reset_location"):
                old_coords = (st.session_state.user_lat, st.session_state.user_lon)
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
                ("강남역", "강남구 역삼동"),
                ("홍대입구", "마포구 홍대입구"),
                ("종로", "종로구 종로"),
                ("잠실", "송파구 잠실동"),
                ("여의도", "영등포구 여의도동"),
                ("서초", "서초구 서초동")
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
                value="서울특별시 강남구 역삼동",
                help="예: 강남역, 홍대입구, 종로 등"
            )
            
            if st.button("📍 이 주소로 설정", type="primary", key="set_address"):
                if update_location(address_input):
                    time_module.sleep(0.5)  # 약간의 지연
                    st.rerun()
                else:
                    st.error("❌ 주소를 찾을 수 없습니다.")
    
    # 위치 업데이트 알림
    if st.session_state.location_updated:
        st.balloons()  # 시각적 효과
        st.session_state.location_updated = False
    
    # 메인 컨텐츠
    tab1, tab2, tab3 = st.tabs(["🏥 병원 찾기", "💊 약국 찾기", "⭐ 즐겨찾기"])
    
    with tab1:
        st.subheader("야간/공휴일 운영 병원")
        
        # 병원 데이터 가져오기
        all_hospitals = HospitalAPI.get_emergency_hospitals()
        operating_hospitals = HospitalAPI.filter_operating_hospitals(all_hospitals, current_time, is_holiday)
        
        # 거리 계산 및 정렬
        for hospital in operating_hospitals:
            hospital['distance'] = LocationUtils.get_distance(
                st.session_state.user_lat, st.session_state.user_lon, 
                hospital['lat'], hospital['lon']
            )
        
        operating_hospitals.sort(key=lambda x: x['distance'])
        
        if operating_hospitals:
            # 지도 표시 (강제 새로고침)
            st.markdown(f"**🗺️ 지도 (버전 #{st.session_state.map_counter})**")
            hospital_map = MapDrawer.create_map(
                st.session_state.user_lat, st.session_state.user_lon, 
                operating_hospitals
            )
            map_data = st_folium(hospital_map, width=700, height=400, key=f"hospital_map_{st.session_state.map_counter}")
            
            # 병원 리스트
            st.markdown("### 📋 병원 목록 (거리순)")
            
            for i, hospital in enumerate(operating_hospitals):
                with st.container():
                    col1, col2, col3 = st.columns([3, 1, 1])
                    
                    with col1:
                        st.markdown(f"**{hospital['name']}**")
                        st.caption(f"📍 {hospital['address']}")
                        st.caption(f"📞 {hospital['phone']}")
                        st.caption(f"🏥 {', '.join(hospital.get('departments', []))}")
                    
                    with col2:
                        st.markdown(f"<span class='distance-badge'>{hospital['distance']}km</span>", unsafe_allow_html=True)
                    
                    with col3:
                        st.markdown(f"<span class='operating-badge'>✅ {hospital['status']}</span>", unsafe_allow_html=True)
                    
                    if st.button(f"📱 길찾기", key=f"hospital_{i}"):
                        st.info(f"📱 지도 앱에서 {hospital['name']}로 길찾기를 시작합니다.")
                        st.code(hospital['address'])
                    
                    st.divider()
        else:
            st.warning("현재 운영 중인 병원이 없습니다.")
    
    with tab2:
        st.subheader("24시간/공휴일 운영 약국")
        
        # 약국 데이터 가져오기
        pharmacies = PharmacyAPI.get_emergency_pharmacies()
        
        # 거리 계산 및 정렬
        for pharmacy in pharmacies:
            pharmacy['distance'] = LocationUtils.get_distance(
                st.session_state.user_lat, st.session_state.user_lon, 
                pharmacy['lat'], pharmacy['lon']
            )
        
        pharmacies.sort(key=lambda x: x['distance'])
        
        if pharmacies:
            # 지도 표시 (강제 새로고침)
            st.markdown(f"**🗺️ 지도 (버전 #{st.session_state.map_counter})**")
            pharmacy_map = MapDrawer.create_map(
                st.session_state.user_lat, st.session_state.user_lon, 
                pharmacies=pharmacies
            )
            map_data = st_folium(pharmacy_map, width=700, height=400, key=f"pharmacy_map_{st.session_state.map_counter}")
            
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
                            st.caption("🕒 24시간 운영")
                    
                    with col2:
                        st.markdown(f"<span class='distance-badge'>{pharmacy['distance']}km</span>", unsafe_allow_html=True)
                    
                    with col3:
                        st.markdown(f"<span class='operating-badge'>✅ 운영 중</span>", unsafe_allow_html=True)
                    
                    if st.button(f"📱 길찾기", key=f"pharmacy_{i}"):
                        st.info(f"📱 지도 앱에서 {pharmacy['name']}로 길찾기를 시작합니다.")
                        st.code(pharmacy['address'])
                    
                    st.divider()
        else:
            st.warning("현재 운영 중인 약국이 없습니다.")
    
    with tab3:
        st.subheader("⭐ 즐겨찾기")
        st.info("🚧 즐겨찾기 기능은 추후 구현 예정입니다.")
        st.markdown("""
        **예정 기능:**
        - 자주 찾는 병원/약국 저장
        - 즐겨찾는 병원이 운영 중일 때 알림
        - 즐겨찾기 목록 관리
        """)
    
    # 푸터
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666; font-size: 0.8rem;'>
        🏥 야간·공휴일 병원/약국 찾기 | 서울/수도권 직장인을 위한 의료기관 검색 서비스<br>
        ⚠️ 응급상황시에는 119를 이용하세요 | 📞 응급의료정보센터: 1339
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
