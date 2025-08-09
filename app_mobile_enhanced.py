"""
야간/공휴일 병원약국 찾기 앱 - 모바일 GPS 위치 지원
"지금 당장 갈 수 있는 곳만 보여주기" + "실제 의료시설만 표시" + "모바일 GPS 위치"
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

# 기존 코드 import (Config, MedicalFacilityFilter, RealTimeStatusChecker, LocationUtils, EnhancedKakaoAPI 등)
# ... [기존 클래스들을 모두 포함] ...

# 모바일 GPS 위치 컴포넌트
def get_mobile_location_component():
    """모바일에서 GPS 위치를 가져오는 HTML/JavaScript 컴포넌트"""
    
    return """
    <div id="mobile-location" style="
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 15px;
        text-align: center;
        margin: 1rem 0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    ">
        <h3 style="margin: 0 0 1rem 0;">📱 내 위치로 병원/약국 찾기</h3>
        
        <button id="get-gps-btn" onclick="getGPSLocation()" style="
            background: white;
            color: #667eea;
            border: none;
            padding: 0.8rem 1.5rem;
            border-radius: 25px;
            cursor: pointer;
            font-weight: bold;
            font-size: 1rem;
            margin: 0.5rem;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            transition: all 0.3s ease;
        " onmouseover="this.style.transform='scale(1.05)'" onmouseout="this.style.transform='scale(1)'">
            🌍 현재 위치 찾기
        </button>
        
        <div id="gps-status" style="
            margin-top: 1rem; 
            font-size: 0.9rem; 
            opacity: 0.9;
        ">
            📍 정확한 위치로 주변 의료시설을 찾아드립니다
        </div>
        
        <div id="gps-result" style="
            background: rgba(255,255,255,0.15);
            border-radius: 10px;
            padding: 1rem;
            margin-top: 1rem;
            display: none;
            backdrop-filter: blur(10px);
        "></div>
    </div>

    <script>
    function getGPSLocation() {
        const statusDiv = document.getElementById('gps-status');
        const resultDiv = document.getElementById('gps-result');
        const button = document.getElementById('get-gps-btn');
        
        if (!navigator.geolocation) {
            statusDiv.innerHTML = '❌ 이 브라우저는 GPS 위치 서비스를 지원하지 않습니다';
            statusDiv.style.color = '#ffcccb';
            return;
        }
        
        statusDiv.innerHTML = '🔍 GPS로 정확한 위치를 확인하는 중...';
        button.style.opacity = '0.6';
        button.disabled = true;
        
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
                
                statusDiv.innerHTML = '✅ GPS 위치 확인 완료!';
                resultDiv.style.display = 'block';
                resultDiv.innerHTML = `
                    <div style="text-align: left;">
                        <strong>📍 현재 GPS 위치</strong><br>
                        위도: ${lat.toFixed(6)}<br>
                        경도: ${lon.toFixed(6)}<br>
                        정확도: ±${Math.round(accuracy)}m<br>
                        <div style="margin-top: 0.5rem; font-size: 0.8rem; opacity: 0.8;">
                            ⏰ ${new Date().toLocaleString()}
                        </div>
                    </div>
                `;
                
                // Streamlit에 위치 전달
                window.parent.postMessage({
                    type: 'GPS_LOCATION_UPDATE',
                    data: {
                        lat: lat,
                        lon: lon,
                        accuracy: accuracy,
                        timestamp: new Date().toISOString()
                    }
                }, '*');
                
                button.innerHTML = '🔄 위치 새로고침';
                button.style.opacity = '1';
                button.disabled = false;
            },
            function(error) {
                button.style.opacity = '1';
                button.disabled = false;
                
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
                
                // 오류 시 수동 입력 안내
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
    
    // 자동 GPS 체크 (모바일에서만)
    if (window.innerWidth <= 768 && navigator.geolocation) {
        setTimeout(function() {
            const autoDiv = document.createElement('div');
            autoDiv.innerHTML = '📱 모바일에서 더 정확한 서비스를 위해 GPS 위치를 허용해주세요';
            autoDiv.style.cssText = `
                background: rgba(255,255,255,0.2);
                padding: 0.8rem;
                border-radius: 8px;
                margin-top: 1rem;
                font-size: 0.85rem;
                border-left: 3px solid white;
            `;
            document.getElementById('mobile-location').appendChild(autoDiv);
        }, 2000);
    }
    </script>
    """

def handle_gps_location_update(location_data):
    """GPS에서 받은 위치 정보 처리"""
    if location_data and 'lat' in location_data and 'lon' in location_data:
        st.session_state.user_lat = location_data['lat']
        st.session_state.user_lon = location_data['lon']
        st.session_state.location_accuracy = location_data.get('accuracy', 0)
        st.session_state.location_source = "GPS"
        st.session_state.location_updated = True
        st.session_state.map_counter += 1
        
        # 역지오코딩으로 주소 확인
        address = reverse_geocode_with_kakao(location_data['lat'], location_data['lon'])
        if address:
            st.session_state.current_address = address
        
        return True
    return False

def reverse_geocode_with_kakao(lat: float, lon: float) -> Optional[str]:
    """GPS 좌표를 주소로 변환"""
    if Config.KAKAO_REST_API_KEY == "YOUR_KAKAO_REST_API_KEY":
        return f"GPS 위치 (위도: {lat:.4f}, 경도: {lon:.4f})"
    
    try:
        headers = Config.get_kakao_headers()
        params = {
            "x": lon,
            "y": lat,
            "input_coord": "WGS84"
        }
        
        response = requests.get(
            "https://dapi.kakao.com/v2/local/geo/coord2address.json",
            headers=headers,
            params=params,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            
            if data['documents']:
                result = data['documents'][0]
                if result.get('road_address'):
                    address = result['road_address']['address_name']
                    building = result['road_address'].get('building_name', '')
                    if building:
                        address += f" ({building})"
                elif result.get('address'):
                    address = result['address']['address_name']
                else:
                    address = f"GPS 위치 (위도: {lat:.4f}, 경도: {lon:.4f})"
                
                return address
        
        return f"GPS 위치 (위도: {lat:.4f}, 경도: {lon:.4f})"
        
    except Exception as e:
        st.error(f"주소 변환 오류: {e}")
        return f"GPS 위치 (위도: {lat:.4f}, 경도: {lon:.4f})"

# 메인 함수 수정 (기존 main 함수에 GPS 기능 추가)
def main():
    # JavaScript 메시지 처리
    if 'GPS_LOCATION_UPDATE' in str(st.query_params):
        # URL 파라미터에서 GPS 데이터 처리 (실제로는 JavaScript postMessage 사용)
        pass
    
    time_info = RealTimeStatusChecker.get_current_time_info()
    
    st.markdown("<h1 class='main-header'>🚨 지금 열린 병원/약국 찾기</h1>", unsafe_allow_html=True)
    st.markdown("<p class='subtitle'>\"지금 당장 갈 수 있는 곳만 보여주기\" + \"모바일 GPS 위치 지원\"</p>", unsafe_allow_html=True)
    
    # 모바일 GPS 위치 컴포넌트 추가
    st.markdown("### 📱 정확한 위치로 검색하기")
    
    mobile_location_html = get_mobile_location_component()
    components.html(mobile_location_html, height=350)
    
    # GPS 데이터 처리 (JavaScript postMessage 수신)
    # 실제 구현에서는 Streamlit의 session_state를 통해 처리
    
    # 현재 위치 정보 표시
    col1, col2, col3 = st.columns(3)
    
    with col1:
        location_source = getattr(st.session_state, 'location_source', '수동')
        if location_source == 'GPS':
            st.success("🛰️ GPS 위치 사용 중")
        else:
            st.info("🏠 수동 입력 위치")
    
    with col2:
        accuracy = getattr(st.session_state, 'location_accuracy', 0)
        if accuracy > 0:
            st.metric("정확도", f"±{accuracy:.0f}m")
        else:
            st.metric("위도", f"{st.session_state.user_lat:.4f}")
    
    with col3:
        st.metric("경도", f"{st.session_state.user_lon:.4f}")
    
    # 나머지는 기존 main 함수와 동일...
    # [기존 main 함수의 나머지 부분을 여기에 포함]

if __name__ == "__main__":
    main()
