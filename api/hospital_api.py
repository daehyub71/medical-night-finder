"""
응급의료기관 정보 API 처리 모듈
공공보건의료포털 응급의료기관정보조회서비스 연동
"""

import requests
import json
from typing import List, Dict, Optional
from datetime import datetime, time, timedelta
import xml.etree.ElementTree as ET
from config import Config, APIConfig
import time as time_module


class HospitalAPI:
    """응급의료기관 정보 API 처리 클래스"""
    
    def __init__(self):
        self.base_url = Config.HOSPITAL_API_URL
        self.service_key = Config.PUBLIC_DATA_SERVICE_KEY
        self.timeout = APIConfig.REQUEST_TIMEOUT
    
    def get_emergency_hospitals(self, region: str = "서울특별시", 
                              stage1: str = None, stage2: str = None) -> List[Dict]:
        """
        응급의료기관 목록 조회
        
        Args:
            region (str): 시도명 (기본: 서울특별시)
            stage1 (str): 시군구명 (옵션)
            stage2 (str): 읍면동명 (옵션)
            
        Returns:
            List[Dict]: 응급의료기관 정보 리스트
        """
        url = f"{self.base_url}{Config.HOSPITAL_LIST_ENDPOINT}"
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
                
                hospitals = []
                for item in items:
                    hospital = self._parse_hospital_data(item)
                    if hospital:
                        hospitals.append(hospital)
                
                return hospitals
            
        except requests.exceptions.RequestException as e:
            print(f"응급의료기관 API 호출 오류: {e}")
        except (KeyError, ValueError, json.JSONDecodeError) as e:
            print(f"응답 데이터 파싱 오류: {e}")
        
        # API 호출 실패시 샘플 데이터 반환
        return self._get_sample_hospitals()
    
    def get_hospital_detail(self, hospital_id: str) -> Optional[Dict]:
        """
        응급의료기관 상세 정보 조회
        
        Args:
            hospital_id (str): 응급의료기관 ID
            
        Returns:
            Dict: 상세 정보 또는 None
        """
        url = f"{self.base_url}{Config.HOSPITAL_DETAIL_ENDPOINT}"
        params = {
            "serviceKey": self.service_key,
            "HPID": hospital_id,
            "_type": "json"
        }
        
        try:
            response = requests.get(url, params=params, timeout=self.timeout)
            
            if response.status_code == 200:
                data = response.json()
                items = data.get("response", {}).get("body", {}).get("items", {}).get("item", [])
                
                if items:
                    if isinstance(items, list):
                        return self._parse_hospital_detail(items[0])
                    else:
                        return self._parse_hospital_detail(items)
            
        except requests.exceptions.RequestException as e:
            print(f"병원 상세정보 API 호출 오류: {e}")
        except (KeyError, ValueError, json.JSONDecodeError) as e:
            print(f"응답 데이터 파싱 오류: {e}")
        
        return None
    
    def _parse_hospital_data(self, item: Dict) -> Optional[Dict]:
        """
        API 응답 데이터를 표준 형식으로 변환
        
        Args:
            item (Dict): API 응답 아이템
            
        Returns:
            Dict: 표준화된 병원 정보
        """
        try:
            hospital = {
                "id": item.get("hpid", ""),
                "name": item.get("dutyName", ""),
                "address": item.get("dutyAddr", ""),
                "phone": item.get("dutyTel1", ""),
                "lat": float(item.get("wgs84Lat", 0)) if item.get("wgs84Lat") else None,
                "lon": float(item.get("wgs84Lon", 0)) if item.get("wgs84Lon") else None,
                
                # 운영 정보
                "is_emergency": True,  # 응급의료기관
                "is_24h": self._check_24h_operation(item),
                "weekend_operation": self._check_weekend_operation(item),
                "night_operation": self._check_night_operation(item),
                
                # 진료과목
                "departments": self._parse_departments(item),
                
                # 운영시간
                "operating_hours": self._parse_operating_hours(item),
                
                # 기타 정보
                "emergency_room": item.get("dutyEryn", "N") == "Y",
                "trauma_center": item.get("dutyTryn", "N") == "Y",
                "institution_type": item.get("dutyDivNam", ""),
                
                # 업데이트 시간
                "updated_at": datetime.now().isoformat()
            }
            
            return hospital
            
        except (KeyError, ValueError, TypeError) as e:
            print(f"병원 데이터 파싱 오류: {e}")
            return None
    
    def _parse_hospital_detail(self, item: Dict) -> Dict:
        """
        병원 상세 정보 파싱
        
        Args:
            item (Dict): API 응답 아이템
            
        Returns:
            Dict: 상세 정보
        """
        detail = {
            "emergency_contact": item.get("dutyTel3", ""),  # 응급실 연락처
            "bed_count": {
                "emergency": item.get("hvec", 0),  # 응급실 병상수
                "intensive_care": item.get("hvic", 0),  # 중환자실 병상수
                "general": item.get("hvgc", 0)  # 일반병상수
            },
            "medical_equipment": {
                "ct": item.get("hvct", "N") == "Y",
                "mri": item.get("hvmri", "N") == "Y",
                "ventilator": item.get("hvvent", "N") == "Y"
            },
            "specialties": self._parse_specialties(item)
        }
        
        return detail
    
    def _check_24h_operation(self, item: Dict) -> bool:
        """24시간 운영 여부 확인"""
        # 응급실이 있으면 24시간 운영으로 간주
        emergency_room = item.get("dutyEryn", "N") == "Y"
        
        # 또는 운영시간이 24시간인지 확인
        mon_start = item.get("dutyTime1s", "")
        mon_end = item.get("dutyTime1c", "")
        
        if mon_start == "0000" and mon_end == "2400":
            return True
        
        return emergency_room
    
    def _check_weekend_operation(self, item: Dict) -> bool:
        """주말 운영 여부 확인"""
        sat_start = item.get("dutyTime7s", "")
        sat_end = item.get("dutyTime7c", "")
        sun_start = item.get("dutyTime8s", "")
        sun_end = item.get("dutyTime8c", "")
        
        # 토요일 또는 일요일에 운영시간이 있으면 주말 운영
        weekend_operation = bool(sat_start and sat_end) or bool(sun_start and sun_end)
        
        # 응급실이 있으면 주말에도 운영
        emergency_room = item.get("dutyEryn", "N") == "Y"
        
        return weekend_operation or emergency_room
    
    def _check_night_operation(self, item: Dict) -> bool:
        """야간 운영 여부 확인"""
        # 24시간 운영이면 야간 운영
        if self._check_24h_operation(item):
            return True
        
        # 평일 운영시간 확인 (18:00 이후 또는 06:00 이전)
        for day in range(1, 6):  # 월~금
            start_key = f"dutyTime{day}s"
            end_key = f"dutyTime{day}c"
            
            start_time = item.get(start_key, "")
            end_time = item.get(end_key, "")
            
            if start_time and end_time:
                try:
                    start_hour = int(start_time[:2])
                    end_hour = int(end_time[:2])
                    
                    # 18시 이후까지 운영하거나 6시 이전부터 운영
                    if end_hour >= 18 or start_hour <= 6:
                        return True
                except (ValueError, IndexError):
                    continue
        
        return False
    
    def _parse_departments(self, item: Dict) -> List[str]:
        """진료과목 파싱"""
        departments = []
        
        # 주요 진료과목 매핑
        dept_mapping = {
            "dutyDiv1": "내과",
            "dutyDiv2": "신경과", 
            "dutyDiv3": "정신건강의학과",
            "dutyDiv4": "외과",
            "dutyDiv5": "정형외과",
            "dutyDiv6": "신경외과",
            "dutyDiv7": "흉부외과",
            "dutyDiv8": "성형외과",
            "dutyDiv9": "마취통증의학과",
            "dutyDiv10": "산부인과",
            "dutyDiv11": "소아과",
            "dutyDiv12": "안과",
            "dutyDiv13": "이비인후과",
            "dutyDiv14": "피부과",
            "dutyDiv15": "비뇨의학과",
            "dutyDiv16": "영상의학과",
            "dutyDiv17": "방사선종양학과",
            "dutyDiv18": "병리과",
            "dutyDiv19": "진단검사의학과",
            "dutyDiv20": "결핵과",
            "dutyDiv21": "재활의학과",
            "dutyDiv22": "핵의학과",
            "dutyDiv23": "가정의학과",
            "dutyDiv24": "응급의학과",
            "dutyDiv25": "직업환경의학과",
            "dutyDiv26": "예방의학과",
            "dutyDiv27": "치과",
            "dutyDiv28": "구강악안면외과"
        }
        
        for key, dept_name in dept_mapping.items():
            if item.get(key) == "Y":
                departments.append(dept_name)
        
        # 응급실이 있으면 응급의학과 추가
        if item.get("dutyEryn") == "Y" and "응급의학과" not in departments:
            departments.append("응급의학과")
        
        return departments
    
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
                    start_formatted = f"{start_time[:2]}:{start_time[2:]}"
                    end_formatted = f"{end_time[:2]}:{end_time[2:]}"
                    hours[day] = f"{start_formatted} - {end_formatted}"
                except (ValueError, IndexError):
                    hours[day] = "시간 정보 없음"
            else:
                hours[day] = "휴무"
        
        return hours
    
    def _parse_specialties(self, item: Dict) -> List[str]:
        """전문 진료분야 파싱"""
        specialties = []
        
        # 전문분야 매핑 (예시)
        specialty_keys = [
            "dgidIdName",  # 진료과목
            "dutyDivName"  # 진료분야
        ]
        
        for key in specialty_keys:
            value = item.get(key, "")
            if value and value not in specialties:
                specialties.append(value)
        
        return specialties
    
    def _get_sample_hospitals(self) -> List[Dict]:
        """샘플 병원 데이터 (API 호출 실패시 사용)"""
        return [
            {
                "id": "A1100001",
                "name": "서울대학교병원 응급의료센터",
                "address": "서울특별시 종로구 대학로 101",
                "phone": "02-2072-3535",
                "lat": 37.5799,
                "lon": 126.9974,
                "is_emergency": True,
                "is_24h": True,
                "weekend_operation": True,
                "night_operation": True,
                "departments": ["응급의학과", "내과", "외과", "신경외과"],
                "operating_hours": {
                    "월": "24시간", "화": "24시간", "수": "24시간", 
                    "목": "24시간", "금": "24시간", "토": "24시간", "일": "24시간"
                },
                "emergency_room": True,
                "trauma_center": True,
                "institution_type": "상급종합병원",
                "updated_at": datetime.now().isoformat()
            },
            {
                "id": "A1100002", 
                "name": "강남세브란스병원 응급실",
                "address": "서울특별시 강남구 언주로 211",
                "phone": "02-2019-2222",
                "lat": 37.5172,
                "lon": 127.0473,
                "is_emergency": True,
                "is_24h": True,
                "weekend_operation": True,
                "night_operation": True,
                "departments": ["응급의학과", "내과", "정형외과", "신경과"],
                "operating_hours": {
                    "월": "24시간", "화": "24시간", "수": "24시간",
                    "목": "24시간", "금": "24시간", "토": "24시간", "일": "24시간"
                },
                "emergency_room": True,
                "trauma_center": False,
                "institution_type": "상급종합병원",
                "updated_at": datetime.now().isoformat()
            },
            {
                "id": "A1100003",
                "name": "삼성서울병원 응급실", 
                "address": "서울특별시 강남구 일원로 81",
                "phone": "02-3410-2222",
                "lat": 37.4881,
                "lon": 127.0858,
                "is_emergency": True,
                "is_24h": True,
                "weekend_operation": True,
                "night_operation": True,
                "departments": ["응급의학과", "내과", "외과", "소아과"],
                "operating_hours": {
                    "월": "24시간", "화": "24시간", "수": "24시간",
                    "목": "24시간", "금": "24시간", "토": "24시간", "일": "24시간"
                },
                "emergency_room": True,
                "trauma_center": True,
                "institution_type": "상급종합병원",
                "updated_at": datetime.now().isoformat()
            }
        ]
    
    def filter_operating_hospitals(self, hospitals: List[Dict], 
                                 current_time: datetime = None, 
                                 is_holiday: bool = False) -> List[Dict]:
        """
        현재 시간 기준 운영 중인 병원 필터링
        
        Args:
            hospitals (List[Dict]): 병원 리스트
            current_time (datetime): 현재 시간 (기본: 현재)
            is_holiday (bool): 공휴일 여부
            
        Returns:
            List[Dict]: 운영 중인 병원 리스트
        """
        if current_time is None:
            current_time = datetime.now()
        
        operating_hospitals = []
        
        for hospital in hospitals:
            is_operating = False
            status_msg = "휴무"
            
            # 24시간 운영 병원
            if hospital.get("is_24h"):
                is_operating = True
                status_msg = "24시간 운영"
            
            # 응급실이 있는 병원은 24시간 운영으로 간주
            elif hospital.get("emergency_room"):
                is_operating = True
                status_msg = "응급실 운영"
            
            # 주말/공휴일 운영 확인
            elif (current_time.weekday() >= 5 or is_holiday):
                if hospital.get("weekend_operation"):
                    is_operating = True
                    status_msg = "주말/공휴일 운영"
            
            # 야간 시간 (18:00~06:00) 운영 확인
            elif (current_time.time() >= time(18, 0) or 
                  current_time.time() <= time(6, 0)):
                if hospital.get("night_operation"):
                    is_operating = True
                    status_msg = "야간 운영"
            
            # 일반 진료시간 확인
            else:
                weekday = current_time.weekday()
                days = ["월", "화", "수", "목", "금", "토", "일"]
                day_name = days[weekday]
                
                operating_hours = hospital.get("operating_hours", {})
                day_hours = operating_hours.get(day_name, "")
                
                if day_hours and day_hours != "휴무":
                    is_operating = self._check_current_time_in_hours(
                        current_time.time(), day_hours
                    )
                    if is_operating:
                        status_msg = "진료 중"
            
            if is_operating:
                hospital_copy = hospital.copy()
                hospital_copy["status"] = status_msg
                hospital_copy["is_currently_open"] = True
                operating_hospitals.append(hospital_copy)
        
        return operating_hospitals
    
    def _check_current_time_in_hours(self, current_time: time, hours_str: str) -> bool:
        """
        현재 시간이 운영시간 내인지 확인
        
        Args:
            current_time (time): 현재 시간
            hours_str (str): 운영시간 문자열 (예: "09:00 - 18:00")
            
        Returns:
            bool: 운영시간 내 여부
        """
        try:
            if "24시간" in hours_str:
                return True
            
            if " - " in hours_str:
                start_str, end_str = hours_str.split(" - ")
                start_time = time(*map(int, start_str.split(":")))
                end_time = time(*map(int, end_str.split(":")))
                
                # 시간이 자정을 넘어가는 경우 처리
                if end_time < start_time:
                    return current_time >= start_time or current_time <= end_time
                else:
                    return start_time <= current_time <= end_time
            
        except (ValueError, AttributeError):
            pass
        
        return False


# 싱글톤 인스턴스
hospital_api = HospitalAPI()


def get_emergency_hospitals_nearby(region: str = "서울특별시") -> List[Dict]:
    """
    편의 함수: 응급의료기관 조회
    
    Args:
        region (str): 지역명
        
    Returns:
        List[Dict]: 병원 리스트
    """
    return hospital_api.get_emergency_hospitals(region)


def get_operating_hospitals_now(region: str = "서울특별시", 
                               is_holiday: bool = False) -> List[Dict]:
    """
    편의 함수: 현재 운영 중인 병원 조회
    
    Args:
        region (str): 지역명
        is_holiday (bool): 공휴일 여부
        
    Returns:
        List[Dict]: 운영 중인 병원 리스트
    """
    hospitals = hospital_api.get_emergency_hospitals(region)
    return hospital_api.filter_operating_hospitals(
        hospitals, 
        datetime.now(), 
        is_holiday
    )