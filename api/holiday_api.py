"""
공휴일 정보 API 처리 모듈
행정안전부 특일정보 API 연동
"""

import requests
import json
from typing import List, Dict, Optional, Set
from datetime import datetime, date, timedelta
from config import Config, APIConfig
import calendar


class HolidayAPI:
    """공휴일 정보 API 처리 클래스"""
    
    def __init__(self):
        self.base_url = Config.HOLIDAY_API_URL
        self.service_key = Config.PUBLIC_DATA_SERVICE_KEY
        self.timeout = APIConfig.REQUEST_TIMEOUT
        self._holiday_cache = {}  # 연도별 공휴일 캐시
    
    def get_holidays(self, year: int) -> List[Dict]:
        """
        특정 연도의 공휴일 정보 조회
        
        Args:
            year (int): 조회할 연도
            
        Returns:
            List[Dict]: 공휴일 정보 리스트
        """
        # 캐시 확인
        if year in self._holiday_cache:
            return self._holiday_cache[year]
        
        url = f"{self.base_url}{Config.HOLIDAY_ENDPOINT}"
        params = {
            "serviceKey": self.service_key,
            "solYear": str(year),
            "_type": "json",
            "numOfRows": 100
        }
        
        try:
            response = requests.get(url, params=params, timeout=self.timeout)
            
            if response.status_code == 200:
                data = response.json()
                items = data.get("response", {}).get("body", {}).get("items", {})
                
                if items:
                    item_list = items.get("item", [])
                    # 단일 결과일 경우 리스트로 변환
                    if isinstance(item_list, dict):
                        item_list = [item_list]
                    
                    holidays = []
                    for item in item_list:
                        holiday = self._parse_holiday_data(item)
                        if holiday:
                            holidays.append(holiday)
                    
                    # 캐시에 저장
                    self._holiday_cache[year] = holidays
                    return holidays
            
        except requests.exceptions.RequestException as e:
            print(f"공휴일 API 호출 오류: {e}")
        except (KeyError, ValueError, json.JSONDecodeError) as e:
            print(f"응답 데이터 파싱 오류: {e}")
        
        # API 호출 실패시 기본 공휴일 반환
        holidays = self._get_default_holidays(year)
        self._holiday_cache[year] = holidays
        return holidays
    
    def _parse_holiday_data(self, item: Dict) -> Optional[Dict]:
        """
        API 응답 데이터를 표준 형식으로 변환
        
        Args:
            item (Dict): API 응답 아이템
            
        Returns:
            Dict: 표준화된 공휴일 정보
        """
        try:
            date_str = item.get("locdate", "")
            if len(date_str) == 8:
                year = int(date_str[:4])
                month = int(date_str[4:6])
                day = int(date_str[6:8])
                holiday_date = date(year, month, day)
                
                holiday = {
                    "date": holiday_date,
                    "date_str": holiday_date.strftime("%Y-%m-%d"),
                    "name": item.get("dateName", ""),
                    "is_holiday": item.get("isHoliday", "Y") == "Y",
                    "year": year,
                    "month": month,
                    "day": day,
                    "weekday": holiday_date.weekday(),  # 0=월요일, 6=일요일
                    "weekday_name": ["월", "화", "수", "목", "금", "토", "일"][holiday_date.weekday()]
                }
                
                return holiday
        
        except (ValueError, TypeError, KeyError) as e:
            print(f"공휴일 데이터 파싱 오류: {e}")
        
        return None
    
    def _get_default_holidays(self, year: int) -> List[Dict]:
        """
        기본 공휴일 데이터 (API 호출 실패시 사용)
        
        Args:
            year (int): 연도
            
        Returns:
            List[Dict]: 기본 공휴일 리스트
        """
        default_holidays = [
            (1, 1, "신정"),
            (3, 1, "삼일절"),
            (5, 5, "어린이날"),
            (6, 6, "현충일"),
            (8, 15, "광복절"),
            (10, 3, "개천절"),
            (10, 9, "한글날"),
            (12, 25, "크리스마스")
        ]
        
        holidays = []
        for month, day, name in default_holidays:
            try:
                holiday_date = date(year, month, day)
                holiday = {
                    "date": holiday_date,
                    "date_str": holiday_date.strftime("%Y-%m-%d"),
                    "name": name,
                    "is_holiday": True,
                    "year": year,
                    "month": month,
                    "day": day,
                    "weekday": holiday_date.weekday(),
                    "weekday_name": ["월", "화", "수", "목", "금", "토", "일"][holiday_date.weekday()]
                }
                holidays.append(holiday)
            except ValueError:
                continue  # 잘못된 날짜는 무시
        
        return holidays
    
    def is_holiday(self, check_date: date) -> bool:
        """
        특정 날짜가 공휴일인지 확인
        
        Args:
            check_date (date): 확인할 날짜
            
        Returns:
            bool: 공휴일 여부
        """
        # 주말 확인 (토요일=5, 일요일=6)
        if check_date.weekday() >= 5:
            return True
        
        # 공휴일 확인
        holidays = self.get_holidays(check_date.year)
        holiday_dates = {holiday["date"] for holiday in holidays if holiday["is_holiday"]}
        
        return check_date in holiday_dates
    
    def is_holiday_today(self) -> bool:
        """
        오늘이 공휴일인지 확인
        
        Returns:
            bool: 오늘이 공휴일인지 여부
        """
        return self.is_holiday(date.today())
    
    def get_next_holiday(self, from_date: date = None) -> Optional[Dict]:
        """
        다음 공휴일 정보 조회
        
        Args:
            from_date (date): 기준 날짜 (기본: 오늘)
            
        Returns:
            Dict: 다음 공휴일 정보 또는 None
        """
        if from_date is None:
            from_date = date.today()
        
        # 현재 연도와 다음 연도의 공휴일 조회
        current_year_holidays = self.get_holidays(from_date.year)
        next_year_holidays = self.get_holidays(from_date.year + 1)
        
        all_holidays = current_year_holidays + next_year_holidays
        
        # 기준 날짜 이후의 공휴일 중 가장 가까운 것 찾기
        future_holidays = [
            holiday for holiday in all_holidays
            if holiday["date"] > from_date and holiday["is_holiday"]
        ]
        
        if future_holidays:
            # 날짜순 정렬
            future_holidays.sort(key=lambda x: x["date"])
            next_holiday = future_holidays[0]
            
            # D-day 계산
            days_until = (next_holiday["date"] - from_date).days
            next_holiday["days_until"] = days_until
            
            return next_holiday
        
        return None
    
    def get_weekend_and_holidays_in_month(self, year: int, month: int) -> List[Dict]:
        """
        특정 월의 주말 및 공휴일 정보 조회
        
        Args:
            year (int): 연도
            month (int): 월
            
        Returns:
            List[Dict]: 주말 및 공휴일 정보 리스트
        """
        # 해당 월의 모든 날짜 생성
        _, last_day = calendar.monthrange(year, month)
        month_dates = [date(year, month, day) for day in range(1, last_day + 1)]
        
        # 공휴일 정보 조회
        holidays = self.get_holidays(year)
        holiday_dates = {holiday["date"]: holiday for holiday in holidays if holiday["is_holiday"]}
        
        weekend_and_holidays = []
        for check_date in month_dates:
            is_weekend = check_date.weekday() >= 5
            is_public_holiday = check_date in holiday_dates
            
            if is_weekend or is_public_holiday:
                day_info = {
                    "date": check_date,
                    "date_str": check_date.strftime("%Y-%m-%d"),
                    "day": check_date.day,
                    "weekday": check_date.weekday(),
                    "weekday_name": ["월", "화", "수", "목", "금", "토", "일"][check_date.weekday()],
                    "is_weekend": is_weekend,
                    "is_public_holiday": is_public_holiday,
                    "holiday_name": holiday_dates[check_date]["name"] if is_public_holiday else None
                }
                weekend_and_holidays.append(day_info)
        
        return weekend_and_holidays
    
    def get_current_month_holidays(self) -> List[Dict]:
        """
        이번 달의 주말 및 공휴일 정보 조회
        
        Returns:
            List[Dict]: 이번 달 주말 및 공휴일 리스트
        """
        today = date.today()
        return self.get_weekend_and_holidays_in_month(today.year, today.month)
    
    def get_holiday_schedule(self, start_date: date, end_date: date) -> List[Dict]:
        """
        특정 기간의 공휴일 일정 조회
        
        Args:
            start_date (date): 시작 날짜
            end_date (date): 종료 날짜
            
        Returns:
            List[Dict]: 기간 내 공휴일 리스트
        """
        holidays = []
        
        # 연도별로 공휴일 조회
        for year in range(start_date.year, end_date.year + 1):
            year_holidays = self.get_holidays(year)
            holidays.extend(year_holidays)
        
        # 기간 내 공휴일 필터링
        period_holidays = [
            holiday for holiday in holidays
            if start_date <= holiday["date"] <= end_date and holiday["is_holiday"]
        ]
        
        # 날짜순 정렬
        period_holidays.sort(key=lambda x: x["date"])
        
        return period_holidays
    
    def is_long_weekend(self, check_date: date) -> Dict:
        """
        연휴 여부 확인
        
        Args:
            check_date (date): 확인할 날짜
            
        Returns:
            Dict: 연휴 정보
        """
        # 앞뒤 3일씩 확인
        start_check = check_date - timedelta(days=3)
        end_check = check_date + timedelta(days=3)
        
        consecutive_holidays = []
        current_date = start_check
        
        while current_date <= end_check:
            if self.is_holiday(current_date):
                consecutive_holidays.append(current_date)
            else:
                if len(consecutive_holidays) >= 3:  # 3일 이상 연휴
                    break
                consecutive_holidays = []
            current_date += timedelta(days=1)
        
        is_long_weekend = len(consecutive_holidays) >= 3 and check_date in consecutive_holidays
        
        return {
            "is_long_weekend": is_long_weekend,
            "consecutive_days": len(consecutive_holidays) if is_long_weekend else 0,
            "holiday_period": consecutive_holidays if is_long_weekend else []
        }


# 싱글톤 인스턴스
holiday_api = HolidayAPI()


def is_holiday_today() -> bool:
    """
    편의 함수: 오늘이 공휴일인지 확인
    
    Returns:
        bool: 오늘이 공휴일인지 여부
    """
    return holiday_api.is_holiday_today()


def is_holiday(check_date: date) -> bool:
    """
    편의 함수: 특정 날짜가 공휴일인지 확인
    
    Args:
        check_date (date): 확인할 날짜
        
    Returns:
        bool: 공휴일 여부
    """
    return holiday_api.is_holiday(check_date)


def get_next_holiday() -> Optional[Dict]:
    """
    편의 함수: 다음 공휴일 정보 조회
    
    Returns:
        Dict: 다음 공휴일 정보 또는 None
    """
    return holiday_api.get_next_holiday()


def get_this_month_holidays() -> List[Dict]:
    """
    편의 함수: 이번 달 주말 및 공휴일 조회
    
    Returns:
        List[Dict]: 이번 달 주말 및 공휴일 리스트
    """
    return holiday_api.get_current_month_holidays()