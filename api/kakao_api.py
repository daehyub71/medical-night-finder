"""
카카오 로컬 API 처리 모듈
주소 검색, 좌표 변환, 키워드 검색 기능 제공
"""

import requests
import json
from typing import List, Dict, Optional, Tuple
import time
from config import Config, APIConfig


class KakaoAPI:
    """카카오 로컬 API 처리 클래스"""
    
    def __init__(self):
        self.base_url = Config.KAKAO_LOCAL_API_URL
        self.headers = APIConfig.get_kakao_headers()
        self.timeout = APIConfig.REQUEST_TIMEOUT
    
    def geocode_address(self, address: str) -> Optional[Tuple[float, float]]:
        """
        주소를 좌표로 변환
        
        Args:
            address (str): 변환할 주소
            
        Returns:
            Tuple[float, float]: (위도, 경도) 또는 None
        """
        url = f"{self.base_url}/search/address.json"
        params = {"query": address}
        
        try:
            response = requests.get(
                url, 
                headers=self.headers, 
                params=params,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('documents'):
                    result = data['documents'][0]
                    lat = float(result['y'])
                    lon = float(result['x'])
                    return (lat, lon)
            
        except requests.exceptions.RequestException as e:
            print(f"카카오 API 호출 오류: {e}")
        except (KeyError, ValueError, IndexError) as e:
            print(f"응답 데이터 파싱 오류: {e}")
        
        return None
    
    def reverse_geocode(self, lat: float, lon: float) -> Optional[str]:
        """
        좌표를 주소로 변환
        
        Args:
            lat (float): 위도
            lon (float): 경도
            
        Returns:
            str: 주소 또는 None
        """
        url = f"{self.base_url}/geo/coord2address.json"
        params = {
            "x": lon,
            "y": lat,
            "input_coord": "WGS84"
        }
        
        try:
            response = requests.get(
                url,
                headers=self.headers,
                params=params,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('documents'):
                    # 도로명 주소 우선, 없으면 지번 주소
                    result = data['documents'][0]
                    if result.get('road_address'):
                        return result['road_address']['address_name']
                    elif result.get('address'):
                        return result['address']['address_name']
            
        except requests.exceptions.RequestException as e:
            print(f"카카오 역지오코딩 API 호출 오류: {e}")
        except (KeyError, ValueError, IndexError) as e:
            print(f"응답 데이터 파싱 오류: {e}")
        
        return None
    
    def search_keyword(self, keyword: str, lat: float = None, lon: float = None, 
                      radius: int = 2000, category: str = None) -> List[Dict]:
        """
        키워드로 장소 검색
        
        Args:
            keyword (str): 검색 키워드
            lat (float): 중심 위도 (옵션)
            lon (float): 중심 경도 (옵션)
            radius (int): 검색 반경 (미터, 기본 2km)
            category (str): 카테고리 코드 (옵션)
            
        Returns:
            List[Dict]: 검색 결과 리스트
        """
        url = f"{self.base_url}/search/keyword.json"
        params = {
            "query": keyword,
            "size": 15  # 최대 15개까지
        }
        
        # 위치 기반 검색
        if lat and lon:
            params.update({
                "x": lon,
                "y": lat,
                "radius": radius,
                "sort": "distance"  # 거리순 정렬
            })
        
        # 카테고리 필터
        if category:
            params["category_group_code"] = category
        
        try:
            response = requests.get(
                url,
                headers=self.headers,
                params=params,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                data = response.json()
                places = []
                
                for doc in data.get('documents', []):
                    place = {
                        'name': doc.get('place_name', ''),
                        'address': doc.get('address_name', ''),
                        'road_address': doc.get('road_address_name', ''),
                        'phone': doc.get('phone', ''),
                        'lat': float(doc.get('y', 0)),
                        'lon': float(doc.get('x', 0)),
                        'category': doc.get('category_name', ''),
                        'place_url': doc.get('place_url', ''),
                        'distance': doc.get('distance', '')
                    }
                    places.append(place)
                
                return places
            
        except requests.exceptions.RequestException as e:
            print(f"카카오 키워드 검색 API 호출 오류: {e}")
        except (KeyError, ValueError) as e:
            print(f"응답 데이터 파싱 오류: {e}")
        
        return []
    
    def search_hospitals_nearby(self, lat: float, lon: float, radius: int = 5000) -> List[Dict]:
        """
        주변 병원 검색
        
        Args:
            lat (float): 중심 위도
            lon (float): 중심 경도  
            radius (int): 검색 반경 (미터, 기본 5km)
            
        Returns:
            List[Dict]: 병원 검색 결과
        """
        return self.search_keyword(
            keyword="병원",
            lat=lat,
            lon=lon,
            radius=radius,
            category="HP8"  # 병원 카테고리
        )
    
    def search_pharmacies_nearby(self, lat: float, lon: float, radius: int = 3000) -> List[Dict]:
        """
        주변 약국 검색
        
        Args:
            lat (float): 중심 위도
            lon (float): 중심 경도
            radius (int): 검색 반경 (미터, 기본 3km)
            
        Returns:
            List[Dict]: 약국 검색 결과
        """
        return self.search_keyword(
            keyword="약국",
            lat=lat,
            lon=lon,
            radius=radius,
            category="PM9"  # 약국 카테고리
        )
    
    def get_address_suggestions(self, query: str) -> List[Dict]:
        """
        주소 자동완성 검색
        
        Args:
            query (str): 검색어
            
        Returns:
            List[Dict]: 주소 후보 리스트
        """
        url = f"{self.base_url}/search/address.json"
        params = {
            "query": query,
            "analyze_type": "similar",  # 유사도 순 정렬
            "size": 10
        }
        
        try:
            response = requests.get(
                url,
                headers=self.headers,
                params=params,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                data = response.json()
                suggestions = []
                
                for doc in data.get('documents', []):
                    suggestion = {
                        'address': doc.get('address_name', ''),
                        'road_address': doc.get('road_address_name', ''),
                        'lat': float(doc.get('y', 0)),
                        'lon': float(doc.get('x', 0)),
                        'region_1depth': doc.get('address', {}).get('region_1depth_name', ''),
                        'region_2depth': doc.get('address', {}).get('region_2depth_name', ''),
                        'region_3depth': doc.get('address', {}).get('region_3depth_name', '')
                    }
                    suggestions.append(suggestion)
                
                return suggestions
            
        except requests.exceptions.RequestException as e:
            print(f"카카오 주소 자동완성 API 호출 오류: {e}")
        except (KeyError, ValueError) as e:
            print(f"응답 데이터 파싱 오류: {e}")
        
        return []
    
    def validate_api_key(self) -> bool:
        """
        API 키 유효성 검사
        
        Returns:
            bool: API 키 유효 여부
        """
        # 간단한 검색으로 API 키 테스트
        test_result = self.geocode_address("서울특별시 중구 태평로 1가")
        return test_result is not None


# 싱글톤 인스턴스
kakao_api = KakaoAPI()


def get_location_from_address(address: str) -> Optional[Tuple[float, float]]:
    """
    편의 함수: 주소를 좌표로 변환
    
    Args:
        address (str): 주소
        
    Returns:
        Tuple[float, float]: (위도, 경도) 또는 None
    """
    return kakao_api.geocode_address(address)


def get_address_from_location(lat: float, lon: float) -> Optional[str]:
    """
    편의 함수: 좌표를 주소로 변환
    
    Args:
        lat (float): 위도
        lon (float): 경도
        
    Returns:
        str: 주소 또는 None
    """
    return kakao_api.reverse_geocode(lat, lon)


def search_nearby_medical_facilities(lat: float, lon: float) -> Dict[str, List[Dict]]:
    """
    편의 함수: 주변 의료시설 통합 검색
    
    Args:
        lat (float): 위도
        lon (float): 경도
        
    Returns:
        Dict[str, List[Dict]]: {'hospitals': [], 'pharmacies': []}
    """
    hospitals = kakao_api.search_hospitals_nearby(lat, lon)
    pharmacies = kakao_api.search_pharmacies_nearby(lat, lon)
    
    return {
        'hospitals': hospitals,
        'pharmacies': pharmacies
    }