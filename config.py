"""
설정 파일 - API 키 및 환경 설정
"""

import os
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()

class Config:
    """애플리케이션 설정"""
    
    # 카카오 API 설정
    KAKAO_API_KEY = os.getenv('KAKAO_API_KEY', 'YOUR_KAKAO_API_KEY')
    KAKAO_LOCAL_API_URL = "https://dapi.kakao.com/v2/local"
    
    # 공공데이터 API 설정
    PUBLIC_DATA_SERVICE_KEY = os.getenv('PUBLIC_DATA_SERVICE_KEY', 'YOUR_SERVICE_KEY')
    
    # 응급의료기관 정보 API
    HOSPITAL_API_URL = "http://apis.data.go.kr/B552657/ErmctInfoInqireService"
    HOSPITAL_LIST_ENDPOINT = "/getEgytListInfoInqire"
    HOSPITAL_DETAIL_ENDPOINT = "/getEgytBassInfoInqire"
    
    # 약국 정보 API  
    PHARMACY_API_URL = "http://apis.data.go.kr/B552657/ErmctInfoInqireService"
    PHARMACY_LIST_ENDPOINT = "/getParmacyListInfoInqire"
    
    # 공휴일 정보 API
    HOLIDAY_API_URL = "http://apis.data.go.kr/B090041/openapi/service/SpcdeInfoService"
    HOLIDAY_ENDPOINT = "/getRestDeInfo"
    
    # 지도 설정
    DEFAULT_LAT = 37.5665  # 서울시청 위도
    DEFAULT_LON = 126.9780  # 서울시청 경도
    DEFAULT_ZOOM = 13
    
    # 검색 반경 설정 (km)
    SEARCH_RADIUS = 10
    
    # 캐시 설정
    CACHE_DURATION_HOURS = 6  # 6시간마다 데이터 갱신
    
    # 운영시간 설정
    NIGHT_START_HOUR = 18  # 야간 시작 시간
    NIGHT_END_HOUR = 6     # 야간 종료 시간
    
    # 페이징 설정
    ITEMS_PER_PAGE = 20
    
    # 오류 메시지
    ERROR_MESSAGES = {
        'location_not_found': '위치를 찾을 수 없습니다.',
        'api_error': 'API 호출 중 오류가 발생했습니다.',
        'no_results': '검색 결과가 없습니다.',
        'network_error': '네트워크 연결을 확인해주세요.'
    }
    
    # 성공 메시지
    SUCCESS_MESSAGES = {
        'location_found': '위치가 설정되었습니다.',
        'data_updated': '데이터가 업데이트되었습니다.',
        'search_complete': '검색이 완료되었습니다.'
    }

class APIConfig:
    """API 관련 설정"""
    
    # API 요청 타임아웃 (초)
    REQUEST_TIMEOUT = 10
    
    # API 재시도 횟수
    MAX_RETRIES = 3
    
    # 요청 간격 (초)
    REQUEST_INTERVAL = 0.1
    
    # 카카오 API 헤더
    @staticmethod
    def get_kakao_headers():
        return {
            "Authorization": f"KakaoAK {Config.KAKAO_API_KEY}",
            "Content-Type": "application/json"
        }
    
    # 공공데이터 API 공통 파라미터
    @staticmethod
    def get_public_api_params():
        return {
            "serviceKey": Config.PUBLIC_DATA_SERVICE_KEY,
            "_type": "json"
        }

class DatabaseConfig:
    """데이터베이스 설정 (SQLite)"""
    
    DB_PATH = "data/medical_finder.db"
    
    # 테이블 스키마
    HOSPITAL_TABLE_SCHEMA = """
    CREATE TABLE IF NOT EXISTS hospitals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        address TEXT,
        phone TEXT,
        lat REAL,
        lon REAL,
        is_24h BOOLEAN,
        departments TEXT,
        weekend_operation BOOLEAN,
        night_operation BOOLEAN,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """
    
    PHARMACY_TABLE_SCHEMA = """
    CREATE TABLE IF NOT EXISTS pharmacies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        address TEXT,
        phone TEXT,
        lat REAL,
        lon REAL,
        is_24h BOOLEAN,
        weekend_operation BOOLEAN,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """
    
    FAVORITES_TABLE_SCHEMA = """
    CREATE TABLE IF NOT EXISTS favorites (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        facility_type TEXT CHECK(facility_type IN ('hospital', 'pharmacy')),
        facility_id INTEGER,
        facility_name TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """

class CacheConfig:
    """캐시 설정"""
    
    CACHE_DIR = "data/cache"
    
    # 캐시 파일명
    HOSPITAL_CACHE_FILE = "hospitals_cache.json"
    PHARMACY_CACHE_FILE = "pharmacies_cache.json"
    HOLIDAY_CACHE_FILE = "holidays_cache.json"
    
    # 캐시 만료 시간 (초)
    CACHE_EXPIRY = 6 * 60 * 60  # 6시간

# 환경별 설정
class DevelopmentConfig(Config):
    """개발 환경 설정"""
    DEBUG = True
    TESTING = False

class ProductionConfig(Config):
    """운영 환경 설정"""
    DEBUG = False
    TESTING = False

class TestingConfig(Config):
    """테스트 환경 설정"""
    DEBUG = True
    TESTING = True

# 환경 설정 선택
config_map = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig
}

def get_config():
    """현재 환경에 맞는 설정 반환"""
    env = os.getenv('FLASK_ENV', 'development')
    return config_map.get(env, DevelopmentConfig)