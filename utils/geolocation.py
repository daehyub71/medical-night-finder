"""
위치 정보 처리 유틸리티
GPS 좌표, 주소 변환, 거리 계산 등의 기능 제공
"""

import math
from typing import Tuple, List, Dict, Optional
import re
from config import Config


class LocationUtils:
    """위치 정보 처리 유틸리티 클래스"""
    
    @staticmethod
    def get_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        두 좌표 간의 거리 계산 (Haversine 공식 사용)
        
        Args:
            lat1 (float): 첫 번째 지점의 위도
            lon1 (float): 첫 번째 지점의 경도
            lat2 (float): 두 번째 지점의 위도
            lon2 (float): 두 번째 지점의 경도
            
        Returns:
            float: 거리 (km)
        """
        # 지구 반지름 (km)
        R = 6371.0
        
        # 위도, 경도를 라디안으로 변환
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)
        
        # 위도, 경도 차이
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        # Haversine 공식
        a = (math.sin(dlat / 2) ** 2 + 
             math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        distance = R * c
        return round(distance, 2)
    
    @staticmethod
    def get_distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        두 좌표 간의 거리 계산 (미터 단위)
        
        Args:
            lat1, lon1, lat2, lon2: 좌표
            
        Returns:
            float: 거리 (m)
        """
        distance_km = LocationUtils.get_distance(lat1, lon1, lat2, lon2)
        return distance_km * 1000
    
    @staticmethod
    def is_within_radius(center_lat: float, center_lon: float,
                        target_lat: float, target_lon: float, 
                        radius_km: float) -> bool:
        """
        특정 반경 내에 있는지 확인
        
        Args:
            center_lat (float): 중심점 위도
            center_lon (float): 중심점 경도
            target_lat (float): 대상점 위도
            target_lon (float): 대상점 경도
            radius_km (float): 반경 (km)
            
        Returns:
            bool: 반경 내 포함 여부
        """
        distance = LocationUtils.get_distance(center_lat, center_lon, target_lat, target_lon)
        return distance <= radius_km
    
    @staticmethod
    def filter_by_distance(facilities: List[Dict], center_lat: float, center_lon: float,
                          max_distance: float = None) -> List[Dict]:
        """
        거리 기준으로 시설 목록 필터링 및 정렬
        
        Args:
            facilities (List[Dict]): 시설 목록
            center_lat (float): 중심점 위도
            center_lon (float): 중심점 경도
            max_distance (float): 최대 거리 (km, 옵션)
            
        Returns:
            List[Dict]: 거리순으로 정렬된 시설 목록
        """
        # 거리 계산 및 추가
        for facility in facilities:
            if facility.get('lat') and facility.get('lon'):
                distance = LocationUtils.get_distance(
                    center_lat, center_lon,
                    facility['lat'], facility['lon']
                )
                facility['distance'] = distance
            else:
                facility['distance'] = float('inf')  # 좌표 없는 경우 무한대
        
        # 최대 거리 필터링
        if max_distance:
            facilities = [f for f in facilities if f['distance'] <= max_distance]
        
        # 거리순 정렬
        facilities.sort(key=lambda x: x['distance'])
        
        return facilities
    
    @staticmethod
    def get_bounding_box(lat: float, lon: float, radius_km: float) -> Dict[str, float]:
        """
        중심점과 반경으로부터 경계 상자 계산
        
        Args:
            lat (float): 중심점 위도
            lon (float): 중심점 경도
            radius_km (float): 반경 (km)
            
        Returns:
            Dict: 경계 상자 좌표 {'north', 'south', 'east', 'west'}
        """
        # 1도당 거리 (대략적)
        km_per_lat_degree = 111.0
        km_per_lon_degree = 111.0 * math.cos(math.radians(lat))
        
        # 위도, 경도 변화량 계산
        lat_change = radius_km / km_per_lat_degree
        lon_change = radius_km / km_per_lon_degree
        
        return {
            'north': lat + lat_change,
            'south': lat - lat_change,
            'east': lon + lon_change,
            'west': lon - lon_change
        }
    
    @staticmethod
    def validate_coordinates(lat: float, lon: float) -> bool:
        """
        좌표 유효성 검사
        
        Args:
            lat (float): 위도
            lon (float): 경도
            
        Returns:
            bool: 좌표 유효성
        """
        return (-90 <= lat <= 90) and (-180 <= lon <= 180)
    
    @staticmethod
    def normalize_address(address: str) -> str:
        """
        주소 정규화 (공백, 특수문자 정리)
        
        Args:
            address (str): 원본 주소
            
        Returns:
            str: 정규화된 주소
        """
        if not address:
            return ""
        
        # 연속된 공백을 하나로 변경
        address = re.sub(r'\s+', ' ', address.strip())
        
        # 주소 구분자 정규화
        address = address.replace('도 ', '도').replace('시 ', '시').replace('군 ', '군')
        address = address.replace('구 ', '구').replace('동 ', '동').replace('로 ', '로')
        
        return address
    
    @staticmethod
    def extract_region_info(address: str) -> Dict[str, str]:
        """
        주소에서 지역 정보 추출
        
        Args:
            address (str): 주소
            
        Returns:
            Dict: 지역 정보 {'sido', 'sigungu', 'dong'}
        """
        region_info = {
            'sido': '',
            'sigungu': '', 
            'dong': ''
        }
        
        if not address:
            return region_info
        
        # 시도 추출
        sido_pattern = r'(서울특별시|부산광역시|대구광역시|인천광역시|광주광역시|대전광역시|울산광역시|세종특별자치시|경기도|강원도|충청북도|충청남도|전라북도|전라남도|경상북도|경상남도|제주특별자치도)'
        sido_match = re.search(sido_pattern, address)
        if sido_match:
            region_info['sido'] = sido_match.group(1)
        
        # 시군구 추출
        sigungu_pattern = r'(\w+시|\w+군|\w+구)'
        sigungu_matches = re.findall(sigungu_pattern, address)
        if sigungu_matches:
            # 첫 번째가 시도에 포함되지 않은 경우 시군구로 간주
            for match in sigungu_matches:
                if match not in region_info['sido']:
                    region_info['sigungu'] = match
                    break
        
        # 동 추출
        dong_pattern = r'(\w+동|\w+읍|\w+면)'
        dong_match = re.search(dong_pattern, address)
        if dong_match:
            region_info['dong'] = dong_match.group(1)
        
        return region_info
    
    @staticmethod
    def get_center_point(coordinates: List[Tuple[float, float]]) -> Tuple[float, float]:
        """
        여러 좌표의 중심점 계산
        
        Args:
            coordinates (List[Tuple[float, float]]): 좌표 리스트 [(lat, lon), ...]
            
        Returns:
            Tuple[float, float]: 중심점 (lat, lon)
        """
        if not coordinates:
            return Config.DEFAULT_LAT, Config.DEFAULT_LON
        
        total_lat = sum(coord[0] for coord in coordinates)
        total_lon = sum(coord[1] for coord in coordinates)
        
        center_lat = total_lat / len(coordinates)
        center_lon = total_lon / len(coordinates)
        
        return center_lat, center_lon
    
    @staticmethod
    def calculate_zoom_level(distance_km: float) -> int:
        """
        거리에 따른 적절한 지도 줌 레벨 계산
        
        Args:
            distance_km (float): 거리 (km)
            
        Returns:
            int: 줌 레벨 (1-18)
        """
        if distance_km <= 1:
            return 15
        elif distance_km <= 2:
            return 14
        elif distance_km <= 5:
            return 13
        elif distance_km <= 10:
            return 12
        elif distance_km <= 20:
            return 11
        elif distance_km <= 50:
            return 10
        else:
            return 9
    
    @staticmethod
    def format_distance(distance_km: float) -> str:
        """
        거리를 사용자 친화적 형태로 포맷팅
        
        Args:
            distance_km (float): 거리 (km)
            
        Returns:
            str: 포맷팅된 거리 문자열
        """
        if distance_km < 1:
            meters = int(distance_km * 1000)
            return f"{meters}m"
        else:
            return f"{distance_km:.1f}km"
    
    @staticmethod
    def get_walking_time(distance_km: float, speed_kmh: float = 4.0) -> int:
        """
        보행 시간 계산
        
        Args:
            distance_km (float): 거리 (km)
            speed_kmh (float): 보행 속도 (km/h, 기본 4km/h)
            
        Returns:
            int: 예상 보행 시간 (분)
        """
        time_hours = distance_km / speed_kmh
        time_minutes = int(time_hours * 60)
        return max(1, time_minutes)  # 최소 1분
    
    @staticmethod
    def get_driving_time(distance_km: float, speed_kmh: float = 30.0) -> int:
        """
        차량 이동 시간 계산
        
        Args:
            distance_km (float): 거리 (km)
            speed_kmh (float): 평균 속도 (km/h, 기본 30km/h - 시내 기준)
            
        Returns:
            int: 예상 이동 시간 (분)
        """
        time_hours = distance_km / speed_kmh
        time_minutes = int(time_hours * 60)
        return max(1, time_minutes)  # 최소 1분


class RegionFilter:
    """지역 기반 필터링 유틸리티"""
    
    SEOUL_DISTRICTS = [
        "종로구", "중구", "용산구", "성동구", "광진구", "동대문구", "중랑구",
        "성북구", "강북구", "도봉구", "노원구", "은평구", "서대문구", "마포구",
        "양천구", "강서구", "구로구", "금천구", "영등포구", "동작구", "관악구",
        "서초구", "강남구", "송파구", "강동구"
    ]
    
    GYEONGGI_CITIES = [
        "수원시", "성남시", "고양시", "용인시", "부천시", "안산시", "안양시",
        "남양주시", "화성시", "평택시", "의정부시", "시흥시", "파주시", "광명시",
        "김포시", "군포시", "광주시", "이천시", "양주시", "오산시", "구리시",
        "안성시", "포천시", "의왕시", "하남시", "여주시", "양평군", "동두천시",
        "과천시", "가평군", "연천군"
    ]
    
    @classmethod
    def is_seoul_area(cls, address: str) -> bool:
        """서울 지역 여부 확인"""
        return "서울특별시" in address or any(district in address for district in cls.SEOUL_DISTRICTS)
    
    @classmethod
    def is_gyeonggi_area(cls, address: str) -> bool:
        """경기도 지역 여부 확인"""
        return "경기도" in address or any(city in address for city in cls.GYEONGGI_CITIES)
    
    @classmethod
    def is_capital_area(cls, address: str) -> bool:
        """수도권 지역 여부 확인"""
        return cls.is_seoul_area(address) or cls.is_gyeonggi_area(address) or "인천광역시" in address
    
    @classmethod
    def filter_by_region(cls, facilities: List[Dict], target_region: str = "수도권") -> List[Dict]:
        """
        지역별 시설 필터링
        
        Args:
            facilities (List[Dict]): 시설 목록
            target_region (str): 대상 지역 ("서울", "경기", "수도권")
            
        Returns:
            List[Dict]: 필터링된 시설 목록
        """
        filtered = []
        
        for facility in facilities:
            address = facility.get('address', '')
            
            if target_region == "서울" and cls.is_seoul_area(address):
                filtered.append(facility)
            elif target_region == "경기" and cls.is_gyeonggi_area(address):
                filtered.append(facility)
            elif target_region == "수도권" and cls.is_capital_area(address):
                filtered.append(facility)
        
        return filtered