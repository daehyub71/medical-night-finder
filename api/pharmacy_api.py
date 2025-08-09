"""
심야약국 정보 API 처리 모듈
공공보건의료포털 심야약국정보서비스 연동
"""

import requests
import json
from typing import List, Dict, Optional
from datetime import datetime, time
from config import Config, APIConfig


class PharmacyAPI:
    """심야약국 정보 API 처리 클래스"""
    
    def __init__(self):
        self.base_url = Config.PHARMACY_API_URL
        self.service_key = Config.PUBLIC_DATA_SERVICE_KEY
        self.timeout = APIConfig.REQUEST_TIMEOUT
    
    def get_night_pharmacies(self, region: str = "서울특별시",
                           stage1: str = None, stage2: str = None) -> List[Dict]:
        """
        심야약국 목록 조회
        
        Args:
            region (str): 시도명 (기본: 서울특별시)
            stage1 (str): 시군구명 (옵션)
            stage2 (str): 읍면동명 (옵션)
            
        Returns:
            List[Dict]: 심야약국 정보 리스트
        """
        url = f"{self.base_url}{Config.PHARMACY_LIST_ENDPOINT}"
        params = {
            "serviceKey": self.service_key,
            "Q0": region,  # 시도명
            "pageNo": 1,
            "numOfRows": 100,
            "_type": "json"
        }
        
        if stage1:
            params["Q1"] = stage1  # 시군구명
        if stage2:
            params["Q2"] = stage2  # 읍면동명
        
        try:
            response = requests.get(url, params=params, timeout=self.timeout)
            
            if response.status_code == 200:
                data = response.json()
                items = data.get("response", {}).get("body", {}).get("items", {}).get("item", [])
                
                # 단일 결과일 경우 리스트로 변환
                if isinstance(items, dict):
                    items = [items]
                
                pharmacies = []
                for item in items:
                    pharmacy = self._parse_pharmacy_data(item)
                    if pharmacy:
                        pharmacies.append(pharmacy)
                
                return pharmacies
            
        except requests.exceptions.RequestException as e:
            print(f"심야약국 API 호출 오류: {e}")
        except (KeyError, ValueError, json.JSONDecodeError) as e:
            print(f"응답 데이터 파싱 오류: {e}")
        
        # API 호출 실패시 샘플 데이터 반환
        return self._get_sample_pharmacies()
    
    def _parse_pharmacy_data(self, item: Dict) -> Optional[Dict]:
        """
        API 응답 데이터를 표준 형식으로 변환
        
        Args:
            item (Dict): API 응답 아이템
            
        Returns:
            Dict: 표준화된 약국 정보
        """
        try:
            pharmacy = {
                "id": item.get("hpid", ""),
                "name": item.get("dutyName", ""),
                "address": item.get("dutyAddr", ""),
                "phone": item.get("dutyTel1", ""),
                "lat": float(item.get("wgs84Lat", 0)) if item.get("wgs84Lat") else None,
                "lon": float(item.get("wgs84Lon", 0)) if item.get("wgs84Lon") else None,
                
                # 운영 정보
                "is_night_pharmacy": True,  # 심야약국
                "is_24h": self._check_24h_operation(item),
                "weekend_operation": self._check_weekend_operation(item),
                "night_operation": True,  # 심야약국이므로 야간 운영
                
                # 운영시간
                "operating_hours": self._parse_operating_hours(item),
                
                # 기타 정보
                "pharmacy_type": item.get("dutyDivNam", ""),
                "services": self._parse_services(item),
                
                # 업데이트 시간
                "updated_at": datetime.now().isoformat()
            }
            
            return pharmacy
            
        except (KeyError, ValueError, TypeError) as e:
            print(f"약국 데이터 파싱 오류: {e}")
            return None
    
    def _check_24h_operation(self, item: Dict) -> bool:
        """24시간 운영 여부 확인"""
        # 월요일 운영시간으로 24시간 운영 확인
        mon_start = item.get("dutyTime1s", "")
        mon_end = item.get("dutyTime1c", "")
        
        return mon_start == "0000" and mon_end == "2400"
    
    def _check_weekend_operation(self, item: Dict) -> bool:
        """주말 운영 여부 확인"""
        sat_start = item.get("dutyTime7s", "")
        sat_end = item.get("dutyTime7c", "")
        sun_start = item.get("dutyTime8s", "")
        sun_end = item.get("dutyTime8c", "")
        
        # 토요일 또는 일요일에 운영시간이 있으면 주말 운영
        return bool(sat_start and sat_end) or bool(sun_start and sun_end)
    
    def _parse_operating_hours(self, item: Dict) -> Dict[str, str]:
        """운영시간 파싱"""
        days = ["월", "화", "수", "목", "금", "토", "일"]
        hours = {}
        
        for i, day in enumerate(days, 1):
            start_key = f"dutyTime{i}s"
            end_key = f"dutyTime{i}c"
            
            start_time = item.get(start_key, "")
            end_time = item.get(end_key, "")
            
            if start_time and end_time:
                try:
                    if start_time == "0000" and end_time == "2400":
                        hours[day] = "24시간"
                    else:
                        start_formatted = f"{start_time[:2]}:{start_time[2:]}"
                        end_formatted = f"{end_time[:2]}:{end_time[2:]}"
                        hours[day] = f"{start_formatted} - {end_formatted}"
                except (ValueError, IndexError):
                    hours[day] = "시간 정보 없음"
            else:
                hours[day] = "휴무"
        
        return hours
    
    def _parse_services(self, item: Dict) -> List[str]:
        """약국 서비스 파싱"""
        services = ["일반의약품", "전문의약품"]
        
        # 심야약국 서비스 추가
        services.append("심야 운영")
        
        # 24시간 운영인 경우
        if self._check_24h_operation(item):
            services.append("24시간 운영")
        
        # 주말 운영인 경우
        if self._check_weekend_operation(item):
            services.append("주말 운영")
        
        return services
    
    def _get_sample_pharmacies(self) -> List[Dict]:
        """샘플 약국 데이터 (API 호출 실패시 사용)"""
        return [
            {
                "id": "P1100001",
                "name": "24시간 온누리약국",
                "address": "서울특별시 중구 명동길 14",
                "phone": "02-774-2404",
                "lat": 37.5636,
                "lon": 126.9834,
                "is_night_pharmacy": True,
                "is_24h": True,
                "weekend_operation": True,
                "night_operation": True,
                "operating_hours": {
                    "월": "24시간", "화": "24시간", "수": "24시간",
                    "목": "24시간", "금": "24시간", "토": "24시간", "일": "24시간"
                },
                "pharmacy_type": "24시간 약국",
                "services": ["일반의약품", "전문의약품", "24시간 운영", "주말 운영"],
                "updated_at": datetime.now().isoformat()
            },
            {
                "id": "P1100002",
                "name": "강남24시약국",
                "address": "서울특별시 강남구 강남대로 396",
                "phone": "02-536-0075",
                "lat": 37.4979,
                "lon": 127.0276,
                "is_night_pharmacy": True,
                "is_24h": True,
                "weekend_operation": True,
                "night_operation": True,
                "operating_hours": {
                    "월": "24시간", "화": "24시간", "수": "24시간",
                    "목": "24시간", "금": "24시간", "토": "24시간", "일": "24시간"
                },
                "pharmacy_type": "24시간 약국",
                "services": ["일반의약품", "전문의약품", "24시간 운영", "주말 운영"],
                "updated_at": datetime.now().isoformat()
            },
            {
                "id": "P1100003",
                "name": "홍대24시약국",
                "address": "서울특별시 마포구 양화로 160",
                "phone": "02-332-2475",
                "lat": 37.5512,
                "lon": 126.9227,
                "is_night_pharmacy": True,
                "is_24h": True,
                "weekend_operation": True,
                "night_operation": True,
                "operating_hours": {
                    "월": "24시간", "화": "24시간", "수": "24시간",
                    "목": "24시간", "금": "24시간", "토": "24시간", "일": "24시간"
                },
                "pharmacy_type": "24시간 약국",
                "services": ["일반의약품", "전문의약품", "24시간 운영", "주말 운영"],
                "updated_at": datetime.now().isoformat()
            },
            {
                "id": "P1100004",
                "name": "종로24시약국",
                "address": "서울특별시 종로구 종로 51",
                "phone": "02-2267-2404",
                "lat": 37.5695,
                "lon": 126.9847,
                "is_night_pharmacy": True,
                "is_24h": True,
                "weekend_operation": True,
                "night_operation": True,
                "operating_hours": {
                    "월": "24시간", "화": "24시간", "수": "24시간",
                    "목": "24시간", "금": "24시간", "토": "24시간", "일": "24시간"
                },
                "pharmacy_type": "24시간 약국",
                "services": ["일반의약품", "전문의약품", "24시간 운영", "주말 운영"],
                "updated_at": datetime.now().isoformat()
            },
            {
                "id": "P1100005",
                "name": "이대24시온누리약국",
                "address": "서울특별시 서대문구 이화여대길 52",
                "phone": "02-364-2475",
                "lat": 37.5579,
                "lon": 126.9466,
                "is_night_pharmacy": True,
                "is_24h": True,
                "weekend_operation": True,
                "night_operation": True,
                "operating_hours": {
                    "월": "24시간", "화": "24시간", "수": "24시간",
                    "목": "24시간", "금": "24시간", "토": "24시간", "일": "24시간"
                },
                "pharmacy_type": "24시간 약국",
                "services": ["일반의약품", "전문의약품", "24시간 운영", "주말 운영"],
                "updated_at": datetime.now().isoformat()
            },
            {
                "id": "P1100006",
                "name": "잠실24시약국",
                "address": "서울특별시 송파구 올림픽로 240",
                "phone": "02-415-2404",
                "lat": 37.5125,
                "lon": 127.1025,
                "is_night_pharmacy": True,
                "is_24h": False,
                "weekend_operation": True,
                "night_operation": True,
                "operating_hours": {
                    "월": "09:00 - 02:00", "화": "09:00 - 02:00", "수": "09:00 - 02:00",
                    "목": "09:00 - 02:00", "금": "09:00 - 03:00", "토": "09:00 - 03:00", "일": "10:00 - 24:00"
                },
                "pharmacy_type": "심야 약국",
                "services": ["일반의약품", "전문의약품", "심야 운영", "주말 운영"],
                "updated_at": datetime.now().isoformat()
            }
        ]
    
    def filter_operating_pharmacies(self, pharmacies: List[Dict],
                                  current_time: datetime = None,
                                  is_holiday: bool = False) -> List[Dict]:
        """
        현재 시간 기준 운영 중인 약국 필터링
        
        Args:
            pharmacies (List[Dict]): 약국 리스트
            current_time (datetime): 현재 시간 (기본: 현재)
            is_holiday (bool): 공휴일 여부
            
        Returns:
            List[Dict]: 운영 중인 약국 리스트
        """
        if current_time is None:
            current_time = datetime.now()
        
        operating_pharmacies = []
        
        for pharmacy in pharmacies:
            is_operating = False
            status_msg = "휴무"
            
            # 24시간 운영 약국
            if pharmacy.get("is_24h"):
                is_operating = True
                status_msg = "24시간 운영"
            
            # 주말/공휴일 운영 확인
            elif (current_time.weekday() >= 5 or is_holiday):
                if pharmacy.get("weekend_operation"):
                    is_operating = self._check_weekend_hours(pharmacy, current_time)
                    if is_operating:
                        status_msg = "주말/공휴일 운영"
            
            # 야간 시간 (18:00~06:00) 운영 확인
            elif (current_time.time() >= time(18, 0) or 
                  current_time.time() <= time(6, 0)):
                if pharmacy.get("night_operation"):
                    is_operating = self._check_night_hours(pharmacy, current_time)
                    if is_operating:
                        status_msg = "심야 운영"
            
            # 일반 운영시간 확인
            else:
                is_operating = self._check_regular_hours(pharmacy, current_time)
                if is_operating:
                    status_msg = "운영 중"
            
            if is_operating:
                pharmacy_copy = pharmacy.copy()
                pharmacy_copy["status"] = status_msg
                pharmacy_copy["is_currently_open"] = True
                operating_pharmacies.append(pharmacy_copy)
        
        return operating_pharmacies
    
    def _check_weekend_hours(self, pharmacy: Dict, current_time: datetime) -> bool:
        """주말 운영시간 확인"""
        weekday = current_time.weekday()
        operating_hours = pharmacy.get("operating_hours", {})
        
        if weekday == 5:  # 토요일
            hours = operating_hours.get("토", "")
        elif weekday == 6:  # 일요일
            hours = operating_hours.get("일", "")
        else:
            return False
        
        return self._check_current_time_in_hours(current_time.time(), hours)
    
    def _check_night_hours(self, pharmacy: Dict, current_time: datetime) -> bool:
        """야간 운영시간 확인"""
        weekday = current_time.weekday()
        days = ["월", "화", "수", "목", "금", "토", "일"]
        day_name = days[weekday]
        
        operating_hours = pharmacy.get("operating_hours", {})
        hours = operating_hours.get(day_name, "")
        
        return self._check_current_time_in_hours(current_time.time(), hours)
    
    def _check_regular_hours(self, pharmacy: Dict, current_time: datetime) -> bool:
        """일반 운영시간 확인"""
        weekday = current_time.weekday()
        days = ["월", "화", "수", "목", "금", "토", "일"]
        day_name = days[weekday]
        
        operating_hours = pharmacy.get("operating_hours", {})
        hours = operating_hours.get(day_name, "")
        
        return self._check_current_time_in_hours(current_time.time(), hours)
    
    def _check_current_time_in_hours(self, current_time: time, hours_str: str) -> bool:
        """
        현재 시간이 운영시간 내인지 확인
        
        Args:
            current_time (time): 현재 시간
            hours_str (str): 운영시간 문자열
            
        Returns:
            bool: 운영시간 내 여부
        """
        try:
            if "24시간" in hours_str:
                return True
            
            if hours_str == "휴무" or not hours_str:
                return False
            
            if " - " in hours_str:
                start_str, end_str = hours_str.split(" - ")
                start_time = time(*map(int, start_str.split(":")))
                end_time = time(*map(int, end_str.split(":")))
                
                # 자정을 넘어가는 경우 (예: 20:00 - 02:00)
                if end_time < start_time:
                    return current_time >= start_time or current_time <= end_time
                else:
                    return start_time <= current_time <= end_time
            
        except (ValueError, AttributeError):
            pass
        
        return False


# 싱글톤 인스턴스
pharmacy_api = PharmacyAPI()


def get_night_pharmacies_nearby(region: str = "서울특별시") -> List[Dict]:
    """
    편의 함수: 심야약국 조회
    
    Args:
        region (str): 지역명
        
    Returns:
        List[Dict]: 약국 리스트
    """
    return pharmacy_api.get_night_pharmacies(region)


def get_operating_pharmacies_now(region: str = "서울특별시",
                               is_holiday: bool = False) -> List[Dict]:
    """
    편의 함수: 현재 운영 중인 약국 조회
    
    Args:
        region (str): 지역명
        is_holiday (bool): 공휴일 여부
        
    Returns:
        List[Dict]: 운영 중인 약국 리스트
    """
    pharmacies = pharmacy_api.get_night_pharmacies(region)
    return pharmacy_api.filter_operating_pharmacies(
        pharmacies,
        datetime.now(),
        is_holiday
    )