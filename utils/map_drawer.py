"""
Folium 지도 생성 및 마커 표시 유틸리티
병원, 약국 위치 표시 및 인터랙티브 지도 생성
"""

import folium
from folium import plugins
from typing import List, Dict, Optional, Tuple
from utils.geolocation import LocationUtils
from config import Config


class MapDrawer:
    """지도 생성 및 마커 표시 클래스"""
    
    def __init__(self):
        self.default_lat = Config.DEFAULT_LAT
        self.default_lon = Config.DEFAULT_LON
        self.default_zoom = Config.DEFAULT_ZOOM
    
    def create_base_map(self, center_lat: float, center_lon: float, 
                       zoom_start: int = None, map_style: str = "OpenStreetMap") -> folium.Map:
        """
        기본 지도 생성
        
        Args:
            center_lat (float): 중심점 위도
            center_lon (float): 중심점 경도
            zoom_start (int): 줌 레벨 (옵션)
            map_style (str): 지도 스타일
            
        Returns:
            folium.Map: 생성된 지도 객체
        """
        if zoom_start is None:
            zoom_start = self.default_zoom
        
        # 지도 스타일 옵션
        tiles_options = {
            "OpenStreetMap": "OpenStreetMap",
            "CartoDB": "CartoDB positron",
            "CartoDB_Dark": "CartoDB dark_matter",
            "Stamen_Terrain": "Stamen Terrain",
            "Stamen_Toner": "Stamen Toner"
        }
        
        tiles = tiles_options.get(map_style, "OpenStreetMap")
        
        # 지도 생성
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=zoom_start,
            tiles=tiles,
            prefer_canvas=True  # 성능 향상
        )
        
        # 전체 화면 버튼 추가
        plugins.Fullscreen(
            position='topright',
            title='전체 화면',
            title_cancel='전체 화면 해제',
            force_separate_button=True
        ).add_to(m)
        
        return m
    
    def add_user_location_marker(self, m: folium.Map, lat: float, lon: float,
                               popup_text: str = "현재 위치") -> folium.Map:
        """
        사용자 위치 마커 추가
        
        Args:
            m (folium.Map): 지도 객체
            lat (float): 위도
            lon (float): 경도
            popup_text (str): 팝업 텍스트
            
        Returns:
            folium.Map: 마커가 추가된 지도
        """
        folium.Marker(
            [lat, lon],
            popup=folium.Popup(popup_text, max_width=200),
            icon=folium.Icon(color='red', icon='home', prefix='fa'),
            tooltip="현재 위치"
        ).add_to(m)
        
        # 현재 위치 주변에 원형 반경 표시
        folium.Circle(
            location=[lat, lon],
            radius=1000,  # 1km 반경
            color='red',
            fillColor='red',
            fillOpacity=0.1,
            popup='1km 반경'
        ).add_to(m)
        
        return m
    
    def add_hospital_markers(self, m: folium.Map, hospitals: List[Dict],
                           user_lat: float = None, user_lon: float = None) -> folium.Map:
        """
        병원 마커들 추가
        
        Args:
            m (folium.Map): 지도 객체
            hospitals (List[Dict]): 병원 정보 리스트
            user_lat (float): 사용자 위도 (거리 계산용)
            user_lon (float): 사용자 경도 (거리 계산용)
            
        Returns:
            folium.Map: 마커가 추가된 지도
        """
        for i, hospital in enumerate(hospitals):
            if not hospital.get('lat') or not hospital.get('lon'):
                continue
            
            # 거리 계산
            distance_text = ""
            if user_lat and user_lon:
                distance = LocationUtils.get_distance(
                    user_lat, user_lon, hospital['lat'], hospital['lon']
                )
                distance_text = f"<br>📍 거리: {LocationUtils.format_distance(distance)}"
                walking_time = LocationUtils.get_walking_time(distance)
                distance_text += f" (도보 약 {walking_time}분)"
            
            # 운영 상태 표시
            status = hospital.get('status', '정보 없음')
            status_color = 'green' if '운영' in status else 'orange'
            
            # 진료과목 표시
            departments = hospital.get('departments', [])
            dept_text = ', '.join(departments[:3])  # 최대 3개까지만 표시
            if len(departments) > 3:
                dept_text += f" 외 {len(departments) - 3}개"
            
            # 팝업 내용 생성
            popup_html = f"""
            <div style="width: 250px;">
                <h4 style="margin: 0; color: #2E86AB;">{hospital.get('name', '병원명 없음')}</h4>
                <hr style="margin: 5px 0;">
                <p style="margin: 2px 0;"><b>📍 주소:</b><br>{hospital.get('address', '주소 정보 없음')}</p>
                <p style="margin: 2px 0;"><b>📞 전화:</b> {hospital.get('phone', '전화번호 없음')}</p>
                <p style="margin: 2px 0;"><b>🏥 진료과:</b><br>{dept_text if dept_text else '정보 없음'}</p>
                <p style="margin: 2px 0;"><b>⏰ 상태:</b> <span style="color: {status_color}; font-weight: bold;">{status}</span></p>
                {distance_text}
                <br>
                <div style="text-align: center; margin-top: 10px;">
                    <a href="tel:{hospital.get('phone', '')}" style="background: #007bff; color: white; padding: 5px 10px; text-decoration: none; border-radius: 3px; margin: 2px;">📞 전화</a>
                    <a href="https://map.kakao.com/link/to/{hospital.get('name', '')},{hospital.get('lat')},{hospital.get('lon')}" target="_blank" style="background: #28a745; color: white; padding: 5px 10px; text-decoration: none; border-radius: 3px; margin: 2px;">🗺 길찾기</a>
                </div>
            </div>
            """
            
            # 아이콘 설정 (운영 상태에 따라)
            if hospital.get('emergency_room'):
                icon_color = 'red'
                icon = 'plus-sign'
            elif '24시간' in status:
                icon_color = 'green'
                icon = 'plus-sign'
            elif '운영' in status:
                icon_color = 'blue'
                icon = 'plus-sign'
            else:
                icon_color = 'gray'
                icon = 'plus-sign'
            
            # 마커 추가
            folium.Marker(
                [hospital['lat'], hospital['lon']],
                popup=folium.Popup(popup_html, max_width=300),
                icon=folium.Icon(color=icon_color, icon=icon, prefix='fa'),
                tooltip=f"{hospital.get('name', '')} - {status}"
            ).add_to(m)
        
        return m
    
    def add_pharmacy_markers(self, m: folium.Map, pharmacies: List[Dict],
                           user_lat: float = None, user_lon: float = None) -> folium.Map:
        """
        약국 마커들 추가
        
        Args:
            m (folium.Map): 지도 객체
            pharmacies (List[Dict]): 약국 정보 리스트
            user_lat (float): 사용자 위도 (거리 계산용)
            user_lon (float): 사용자 경도 (거리 계산용)
            
        Returns:
            folium.Map: 마커가 추가된 지도
        """
        for i, pharmacy in enumerate(pharmacies):
            if not pharmacy.get('lat') or not pharmacy.get('lon'):
                continue
            
            # 거리 계산
            distance_text = ""
            if user_lat and user_lon:
                distance = LocationUtils.get_distance(
                    user_lat, user_lon, pharmacy['lat'], pharmacy['lon']
                )
                distance_text = f"<br>📍 거리: {LocationUtils.format_distance(distance)}"
                walking_time = LocationUtils.get_walking_time(distance)
                distance_text += f" (도보 약 {walking_time}분)"
            
            # 운영 상태 표시
            status = pharmacy.get('status', '정보 없음')
            status_color = 'green' if '운영' in status else 'orange'
            
            # 서비스 정보 표시
            services = pharmacy.get('services', [])
            service_text = ', '.join(services[:3])  # 최대 3개까지만 표시
            if len(services) > 3:
                service_text += f" 외 {len(services) - 3}개"
            
            # 팝업 내용 생성
            popup_html = f"""
            <div style="width: 250px;">
                <h4 style="margin: 0; color: #28a745;">{pharmacy.get('name', '약국명 없음')}</h4>
                <hr style="margin: 5px 0;">
                <p style="margin: 2px 0;"><b>📍 주소:</b><br>{pharmacy.get('address', '주소 정보 없음')}</p>
                <p style="margin: 2px 0;"><b>📞 전화:</b> {pharmacy.get('phone', '전화번호 없음')}</p>
                <p style="margin: 2px 0;"><b>💊 서비스:</b><br>{service_text if service_text else '정보 없음'}</p>
                <p style="margin: 2px 0;"><b>⏰ 상태:</b> <span style="color: {status_color}; font-weight: bold;">{status}</span></p>
                {distance_text}
                <br>
                <div style="text-align: center; margin-top: 10px;">
                    <a href="tel:{pharmacy.get('phone', '')}" style="background: #007bff; color: white; padding: 5px 10px; text-decoration: none; border-radius: 3px; margin: 2px;">📞 전화</a>
                    <a href="https://map.kakao.com/link/to/{pharmacy.get('name', '')},{pharmacy.get('lat')},{pharmacy.get('lon')}" target="_blank" style="background: #28a745; color: white; padding: 5px 10px; text-decoration: none; border-radius: 3px; margin: 2px;">🗺 길찾기</a>
                </div>
            </div>
            """
            
            # 아이콘 설정 (운영 상태에 따라)
            if pharmacy.get('is_24h'):
                icon_color = 'green'
                icon = 'medkit'
            elif '운영' in status:
                icon_color = 'blue'
                icon = 'medkit'
            else:
                icon_color = 'gray'
                icon = 'medkit'
            
            # 마커 추가
            folium.Marker(
                [pharmacy['lat'], pharmacy['lon']],
                popup=folium.Popup(popup_html, max_width=300),
                icon=folium.Icon(color=icon_color, icon=icon, prefix='fa'),
                tooltip=f"{pharmacy.get('name', '')} - {status}"
            ).add_to(m)
        
        return m
    
    def create_medical_map(self, center_lat: float, center_lon: float,
                          hospitals: List[Dict] = None, pharmacies: List[Dict] = None,
                          zoom_start: int = None, show_user_location: bool = True) -> folium.Map:
        """
        의료시설 통합 지도 생성
        
        Args:
            center_lat (float): 중심점 위도
            center_lon (float): 중심점 경도
            hospitals (List[Dict]): 병원 정보 리스트
            pharmacies (List[Dict]): 약국 정보 리스트
            zoom_start (int): 줌 레벨
            show_user_location (bool): 사용자 위치 표시 여부
            
        Returns:
            folium.Map: 생성된 지도
        """
        # 기본 지도 생성
        m = self.create_base_map(center_lat, center_lon, zoom_start)
        
        # 사용자 위치 마커 추가
        if show_user_location:
            self.add_user_location_marker(m, center_lat, center_lon)
        
        # 병원 마커 추가
        if hospitals:
            self.add_hospital_markers(m, hospitals, center_lat, center_lon)
        
        # 약국 마커 추가
        if pharmacies:
            self.add_pharmacy_markers(m, pharmacies, center_lat, center_lon)
        
        # 범례 추가
        self._add_legend(m, hospitals, pharmacies)
        
        # 지도 범위 자동 조정
        if hospitals or pharmacies:
            self._fit_map_bounds(m, center_lat, center_lon, hospitals, pharmacies)
        
        return m
    
    def _add_legend(self, m: folium.Map, hospitals: List[Dict] = None, 
                   pharmacies: List[Dict] = None) -> None:
        """
        지도 범례 추가
        
        Args:
            m (folium.Map): 지도 객체
            hospitals (List[Dict]): 병원 정보
            pharmacies (List[Dict]): 약국 정보
        """
        legend_html = '''
        <div style="position: fixed; 
                    bottom: 50px; left: 50px; width: 200px; height: auto; 
                    background-color: white; border:2px solid grey; z-index:9999; 
                    font-size:14px; padding: 10px">
        <h4 style="margin-top:0; color: #333;">🗺 지도 범례</h4>
        '''
        
        if hospitals:
            legend_html += '''
            <p><i class="fa fa-plus-sign" style="color:red"></i> 응급실 병원 (24시간)</p>
            <p><i class="fa fa-plus-sign" style="color:green"></i> 24시간 운영 병원</p>
            <p><i class="fa fa-plus-sign" style="color:blue"></i> 운영 중인 병원</p>
            '''
        
        if pharmacies:
            legend_html += '''
            <p><i class="fa fa-medkit" style="color:green"></i> 24시간 약국</p>
            <p><i class="fa fa-medkit" style="color:blue"></i> 운영 중인 약국</p>
            '''
        
        legend_html += '''
        <p><i class="fa fa-home" style="color:red"></i> 현재 위치</p>
        </div>
        '''
        
        m.get_root().html.add_child(folium.Element(legend_html))
    
    def _fit_map_bounds(self, m: folium.Map, center_lat: float, center_lon: float,
                       hospitals: List[Dict] = None, pharmacies: List[Dict] = None) -> None:
        """
        모든 마커가 보이도록 지도 범위 조정
        
        Args:
            m (folium.Map): 지도 객체
            center_lat (float): 중심점 위도
            center_lon (float): 중심점 경도
            hospitals (List[Dict]): 병원 정보
            pharmacies (List[Dict]): 약국 정보
        """
        coords = [(center_lat, center_lon)]
        
        # 병원 좌표 수집
        if hospitals:
            for hospital in hospitals:
                if hospital.get('lat') and hospital.get('lon'):
                    coords.append((hospital['lat'], hospital['lon']))
        
        # 약국 좌표 수집
        if pharmacies:
            for pharmacy in pharmacies:
                if pharmacy.get('lat') and pharmacy.get('lon'):
                    coords.append((pharmacy['lat'], pharmacy['lon']))
        
        # 좌표가 2개 이상일 때만 범위 조정
        if len(coords) > 1:
            m.fit_bounds(coords, padding=(20, 20))
    
    def add_search_radius_circle(self, m: folium.Map, center_lat: float, center_lon: float,
                               radius_km: float = 5.0) -> folium.Map:
        """
        검색 반경 원 추가
        
        Args:
            m (folium.Map): 지도 객체
            center_lat (float): 중심점 위도
            center_lon (float): 중심점 경도
            radius_km (float): 반경 (km)
            
        Returns:
            folium.Map: 원이 추가된 지도
        """
        folium.Circle(
            location=[center_lat, center_lon],
            radius=radius_km * 1000,  # km to meters
            color='blue',
            fillColor='blue',
            fillOpacity=0.1,
            popup=f'검색 반경 {radius_km}km',
            tooltip=f'검색 반경: {radius_km}km'
        ).add_to(m)
        
        return m
    
    def add_marker_cluster(self, m: folium.Map, facilities: List[Dict], 
                          facility_type: str = "hospital") -> folium.Map:
        """
        마커 클러스터 추가 (많은 마커가 있을 때 사용)
        
        Args:
            m (folium.Map): 지도 객체
            facilities (List[Dict]): 시설 정보 리스트
            facility_type (str): 시설 타입 ("hospital" 또는 "pharmacy")
            
        Returns:
            folium.Map: 클러스터가 추가된 지도
        """
        # 마커 클러스터 생성
        marker_cluster = plugins.MarkerCluster(
            name=f"{facility_type}_cluster",
            overlay=True,
            control=True
        )
        
        for facility in facilities:
            if not facility.get('lat') or not facility.get('lon'):
                continue
            
            # 시설 타입에 따른 아이콘 설정
            if facility_type == "hospital":
                icon = folium.Icon(color='blue', icon='plus-sign', prefix='fa')
                color = "#2E86AB"
            else:  # pharmacy
                icon = folium.Icon(color='green', icon='medkit', prefix='fa')
                color = "#28a745"
            
            # 간단한 팝업 생성
            popup_html = f"""
            <div style="width: 200px;">
                <h4 style="margin: 0; color: {color};">{facility.get('name', '')}</h4>
                <p style="margin: 2px 0;">{facility.get('address', '')}</p>
                <p style="margin: 2px 0;">📞 {facility.get('phone', '')}</p>
            </div>
            """
            
            # 클러스터에 마커 추가
            folium.Marker(
                [facility['lat'], facility['lon']],
                popup=folium.Popup(popup_html, max_width=250),
                icon=icon,
                tooltip=facility.get('name', '')
            ).add_to(marker_cluster)
        
        # 클러스터를 지도에 추가
        marker_cluster.add_to(m)
        
        return m


# 싱글톤 인스턴스
map_drawer = MapDrawer()


def create_medical_facility_map(center_lat: float, center_lon: float,
                               hospitals: List[Dict] = None, pharmacies: List[Dict] = None,
                               zoom_start: int = 13) -> folium.Map:
    """
    편의 함수: 의료시설 지도 생성
    
    Args:
        center_lat (float): 중심점 위도
        center_lon (float): 중심점 경도
        hospitals (List[Dict]): 병원 정보
        pharmacies (List[Dict]): 약국 정보
        zoom_start (int): 줌 레벨
        
    Returns:
        folium.Map: 생성된 지도
    """
    return map_drawer.create_medical_map(
        center_lat, center_lon, hospitals, pharmacies, zoom_start
    )