"""
즉시 사용 가능한 GPS 기능 추가 패치
기존 app_enhanced_filtered.py에 추가할 코드
"""

import streamlit.components.v1 as components

def add_gps_location_button():
    """기존 앱에 GPS 버튼 추가 (즉시 적용 가능)"""
    
    gps_html = """
    <div style="text-align: center; margin: 1rem 0;">
        <button onclick="getLocationAndReload()" style="
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 1rem 2rem;
            border-radius: 25px;
            cursor: pointer;
            font-size: 1.1rem;
            font-weight: bold;
            box-shadow: 0 4px 15px rgba(0,0,0,0.2);
            transition: all 0.3s ease;
        " onmouseover="this.style.transform='scale(1.05)'" onmouseout="this.style.transform='scale(1)'">
            📍 GPS로 내 위치 찾기
        </button>
        
        <div id="location-status" style="margin-top: 1rem; font-size: 0.9rem; color: #666;">
            클릭하면 현재 위치로 자동 이동합니다
        </div>
    </div>

    <script>
    function getLocationAndReload() {
        const statusDiv = document.getElementById('location-status');
        
        if (!navigator.geolocation) {
            statusDiv.innerHTML = '❌ GPS를 지원하지 않는 브라우저입니다';
            statusDiv.style.color = 'red';
            return;
        }
        
        statusDiv.innerHTML = '🔍 GPS로 위치 확인 중...';
        statusDiv.style.color = '#667eea';
        
        navigator.geolocation.getCurrentPosition(
            function(position) {
                const lat = position.coords.latitude;
                const lon = position.coords.longitude;
                
                statusDiv.innerHTML = `✅ 위치 확인 완료! 페이지를 새로고침합니다...`;
                statusDiv.style.color = 'green';
                
                // URL에 GPS 좌표 추가하여 페이지 새로고침
                const newUrl = `${window.location.origin}${window.location.pathname}?gps_lat=${lat}&gps_lon=${lon}`;
                setTimeout(() => {
                    window.location.href = newUrl;
                }, 1000);
            },
            function(error) {
                let errorMsg = '';
                switch(error.code) {
                    case error.PERMISSION_DENIED:
                        errorMsg = '❌ 위치 권한을 허용해주세요';
                        break;
                    case error.POSITION_UNAVAILABLE:
                        errorMsg = '❌ GPS 신호를 받을 수 없습니다';
                        break;
                    case error.TIMEOUT:
                        errorMsg = '⏰ 시간 초과. 다시 시도해주세요';
                        break;
                    default:
                        errorMsg = '❌ 위치 확인 실패';
                }
                statusDiv.innerHTML = errorMsg;
                statusDiv.style.color = 'red';
            },
            {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 60000
            }
        );
    }
    </script>
    """
    
    components.html(gps_html, height=150)

def check_gps_params():
    """URL 파라미터에서 GPS 좌표 확인"""
    
    # Streamlit의 query_params 사용 (최신 버전)
    try:
        params = st.query_params
        if 'gps_lat' in params and 'gps_lon' in params:
            lat = float(params['gps_lat'])
            lon = float(params['gps_lon'])
            
            # 세션 상태 업데이트
            st.session_state.user_lat = lat
            st.session_state.user_lon = lon
            st.session_state.location_source = "GPS"
            st.session_state.location_updated = True
            st.session_state.map_counter += 1
            
            # 주소 확인
            address = reverse_geocode_with_kakao(lat, lon)
            if address:
                st.session_state.current_address = address
            else:
                st.session_state.current_address = f"GPS 위치 (위도: {lat:.4f}, 경도: {lon:.4f})"
            
            st.success(f"✅ GPS 위치로 업데이트되었습니다!")
            st.balloons()
            
            return True
    except:
        pass
    
    return False

# 기존 main 함수에 추가할 코드
def main_with_gps():
    """기존 main 함수 시작 부분에 추가"""
    
    # GPS 파라미터 확인
    if check_gps_params():
        # GPS로 위치가 업데이트된 경우 URL 정리
        st.query_params.clear()
    
    # 기존 헤더 아래에 GPS 버튼 추가
    st.markdown("<h1 class='main-header'>🚨 지금 열린 병원/약국 찾기</h1>", unsafe_allow_html=True)
    st.markdown("<p class='subtitle'>\"지금 당장 갈 수 있는 곳만 보여주기\" + \"GPS 위치 지원\"</p>", unsafe_allow_html=True)
    
    # GPS 위치 버튼 추가
    add_gps_location_button()
    
    # 현재 위치 소스 표시
    if hasattr(st.session_state, 'location_source') and st.session_state.location_source == "GPS":
        st.info("🛰️ GPS로 확인된 위치를 사용하고 있습니다")
    
    # ... 나머지 기존 main 함수 코드 ...

# 역지오코딩 함수 (간단 버전)
def reverse_geocode_with_kakao(lat: float, lon: float) -> str:
    """GPS 좌표를 주소로 변환 (기존 config 사용)"""
    if not hasattr(st.session_state, 'KAKAO_API_KEY'):
        return f"GPS 위치 (위도: {lat:.4f}, 경도: {lon:.4f})"
    
    try:
        headers = {
            "Authorization": f"KakaoAK {Config.KAKAO_REST_API_KEY}",
            "KA": "sdk/1.0 os/web origin/localhost"
        }
        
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
                    return result['road_address']['address_name']
                elif result.get('address'):
                    return result['address']['address_name']
        
    except Exception as e:
        print(f"주소 변환 오류: {e}")
    
    return f"GPS 위치 (위도: {lat:.4f}, 경도: {lon:.4f})"
