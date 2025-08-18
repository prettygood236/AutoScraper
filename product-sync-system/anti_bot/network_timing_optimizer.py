"""
⚡ 네트워크 타이밍 최적화 시스템 - 100% 인간적인 네트워크 패턴
실제 사용자의 네트워크 행동과 구별불가능한 완벽한 타이밍 시뮬레이션

Features:
- 인간적인 요청 간격 및 패턴
- 네트워크 환경별 지연 시뮬레이션
- DNS 캐싱 및 TCP 연결 최적화
- 대역폭 제한 및 속도 조절
- 시간대별/요일별 트래픽 패턴
- 서버 응답 기반 적응형 타이밍
- 지터, 패킷로스 등 실제 네트워크 불안정성
- 브라우저별 네트워크 동작 차이 모방
"""
import asyncio
import random
import time
import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
import statistics
import logging

logger = logging.getLogger(__name__)

class NetworkType(Enum):
    """네트워크 타입"""
    FIBER = "fiber"      # 광랜 (매우 빠름)
    CABLE = "cable"      # 케이블 인터넷
    DSL = "dsl"          # ADSL/VDSL
    WIFI_5G = "wifi_5g"  # 5GHz WiFi
    WIFI_2G = "wifi_2g"  # 2.4GHz WiFi
    LTE = "lte"          # 4G LTE
    3G = "3g"            # 3G 모바일
    SATELLITE = "satellite"  # 위성 인터넷

class ActivityType(Enum):
    """활동 타입"""
    BROWSING = "browsing"      # 일반 브라우징
    SHOPPING = "shopping"      # 쇼핑
    SEARCHING = "searching"    # 검색
    READING = "reading"        # 글 읽기
    FORM_FILLING = "form_filling"  # 폼 작성
    IDLE = "idle"              # 대기

@dataclass
class NetworkProfile:
    """네트워크 프로필"""
    network_type: NetworkType
    download_mbps: float
    upload_mbps: float
    latency_ms: int
    jitter_ms: int
    packet_loss_rate: float
    
    # 연결 특성
    max_connections: int = 6
    connection_timeout: float = 30.0
    keep_alive_timeout: float = 300.0
    
    # DNS 특성
    dns_cache_size: int = 1000
    dns_lookup_time: float = 50.0

@dataclass
class RequestTiming:
    """요청 타이밍 정보"""
    url: str
    method: str = "GET"
    start_time: float = 0.0
    end_time: float = 0.0
    
    # 네트워크 세부 타이밍
    dns_lookup_time: float = 0.0
    tcp_connect_time: float = 0.0
    ssl_handshake_time: float = 0.0
    request_send_time: float = 0.0
    response_wait_time: float = 0.0
    response_receive_time: float = 0.0
    
    # 메타데이터
    response_size: int = 0
    response_status: int = 200
    was_cached: bool = False
    
    @property
    def total_time(self) -> float:
        return self.end_time - self.start_time if self.end_time > 0 else 0.0

class NetworkTimingOptimizer:
    """네트워크 타이밍 최적화 시스템"""
    
    def __init__(self, 
                 network_type: NetworkType = NetworkType.WIFI_5G,
                 activity_type: ActivityType = ActivityType.BROWSING,
                 human_factor: float = 1.0):
        
        self.network_type = network_type
        self.activity_type = activity_type
        self.human_factor = human_factor  # 0.5-2.0 (느림-빠름)
        
        # 네트워크 프로필
        self.network_profile = self.create_network_profile()
        
        # 상태 관리
        self.last_request_time: float = 0.0
        self.request_history: List[RequestTiming] = []
        self.dns_cache: Dict[str, float] = {}  # domain -> cache_time
        self.tcp_connections: Dict[str, float] = {}  # host -> connection_time
        
        # 현재 세션 정보
        self.session_start_time = time.time()
        self.current_domain = ""
        self.page_load_count = 0
        self.consecutive_requests = 0
        
        # 적응형 타이밍 상태
        self.server_response_times: List[float] = []
        self.detected_rate_limiting = False
        self.last_error_time = 0.0
        
        # 통계
        self.stats = {
            'total_requests': 0,
            'cache_hits': 0,
            'connection_reuses': 0,
            'timeouts': 0,
            'rate_limit_detections': 0,
            'average_request_interval': 0.0
        }
        
    def create_network_profile(self) -> NetworkProfile:
        """네트워크 타입별 프로필 생성"""
        profiles = {
            NetworkType.FIBER: NetworkProfile(
                network_type=NetworkType.FIBER,
                download_mbps=random.uniform(500, 1000),
                upload_mbps=random.uniform(100, 500),
                latency_ms=random.randint(1, 5),
                jitter_ms=random.randint(0, 2),
                packet_loss_rate=0.001,
                max_connections=8,
                dns_lookup_time=random.uniform(5, 15)
            ),
            
            NetworkType.CABLE: NetworkProfile(
                network_type=NetworkType.CABLE,
                download_mbps=random.uniform(100, 400),
                upload_mbps=random.uniform(20, 50),
                latency_ms=random.randint(10, 30),
                jitter_ms=random.randint(1, 5),
                packet_loss_rate=0.005,
                max_connections=6,
                dns_lookup_time=random.uniform(10, 30)
            ),
            
            NetworkType.WIFI_5G: NetworkProfile(
                network_type=NetworkType.WIFI_5G,
                download_mbps=random.uniform(50, 200),
                upload_mbps=random.uniform(10, 50),
                latency_ms=random.randint(5, 15),
                jitter_ms=random.randint(2, 8),
                packet_loss_rate=0.01,
                max_connections=6,
                dns_lookup_time=random.uniform(15, 40)
            ),
            
            NetworkType.WIFI_2G: NetworkProfile(
                network_type=NetworkType.WIFI_2G,
                download_mbps=random.uniform(20, 80),
                upload_mbps=random.uniform(5, 20),
                latency_ms=random.randint(10, 25),
                jitter_ms=random.randint(3, 10),
                packet_loss_rate=0.02,
                max_connections=4,
                dns_lookup_time=random.uniform(20, 60)
            ),
            
            NetworkType.LTE: NetworkProfile(
                network_type=NetworkType.LTE,
                download_mbps=random.uniform(20, 100),
                upload_mbps=random.uniform(5, 30),
                latency_ms=random.randint(20, 80),
                jitter_ms=random.randint(5, 20),
                packet_loss_rate=0.03,
                max_connections=4,
                dns_lookup_time=random.uniform(50, 150)
            ),
            
            NetworkType.3G: NetworkProfile(
                network_type=NetworkType.3G,
                download_mbps=random.uniform(1, 10),
                upload_mbps=random.uniform(0.5, 3),
                latency_ms=random.randint(100, 500),
                jitter_ms=random.randint(10, 50),
                packet_loss_rate=0.05,
                max_connections=2,
                dns_lookup_time=random.uniform(100, 500)
            )
        }
        
        profile = profiles.get(self.network_type, profiles[NetworkType.WIFI_5G])
        logger.info(f"⚡ 네트워크 프로필 생성: {self.network_type.value} - {profile.download_mbps:.1f}Mbps")
        return profile
    
    async def calculate_request_delay(self, url: str, method: str = "GET") -> float:
        """요청 전 지연시간 계산"""
        now = time.time()
        
        # 기본 인간적 지연 (활동 타입별)
        base_delay = self.get_base_delay_for_activity()
        
        # 연속 요청 패널티
        if self.last_request_time > 0:
            time_since_last = now - self.last_request_time
            if time_since_last < 0.5:  # 0.5초 이내 연속 요청
                self.consecutive_requests += 1
                # 연속 요청시 점진적으로 지연 증가
                penalty = min(self.consecutive_requests * 0.5, 5.0)
                base_delay += penalty
            else:
                self.consecutive_requests = 0
        
        # 시간대별 조정
        time_factor = self.get_time_of_day_factor()
        base_delay *= time_factor
        
        # 인간 팩터 적용
        base_delay *= self.human_factor
        
        # 서버 응답시간 기반 적응형 조정
        if self.server_response_times:
            avg_response_time = statistics.mean(self.server_response_times[-10:])
            if avg_response_time > 2.0:  # 서버가 느리면 더 느리게 요청
                base_delay *= 1.5
            elif avg_response_time > 5.0:  # 매우 느리면 대폭 지연
                base_delay *= 3.0
        
        # Rate limiting 감지시 추가 지연
        if self.detected_rate_limiting:
            base_delay += random.uniform(10, 30)
            self.detected_rate_limiting = False
        
        # 지터 추가 (자연스러운 변동)
        jitter = random.uniform(-base_delay * 0.2, base_delay * 0.3)
        final_delay = max(0.1, base_delay + jitter)
        
        logger.debug(f"⏱️ 요청 지연 계산: {final_delay:.2f}초 (기본: {base_delay:.2f}초)")
        return final_delay
    
    def get_base_delay_for_activity(self) -> float:
        """활동 타입별 기본 지연시간"""
        delays = {
            ActivityType.BROWSING: random.uniform(1.0, 3.0),
            ActivityType.SHOPPING: random.uniform(2.0, 5.0),
            ActivityType.SEARCHING: random.uniform(0.5, 1.5),
            ActivityType.READING: random.uniform(5.0, 15.0),
            ActivityType.FORM_FILLING: random.uniform(3.0, 8.0),
            ActivityType.IDLE: random.uniform(10.0, 30.0)
        }
        
        return delays.get(self.activity_type, 2.0)
    
    def get_time_of_day_factor(self) -> float:
        """시간대별 트래픽 패턴 팩터"""
        now = datetime.now()
        hour = now.hour
        
        # 한국 시간 기준 트래픽 패턴
        if 2 <= hour <= 6:  # 새벽 (매우 느림)
            return random.uniform(2.0, 4.0)
        elif 7 <= hour <= 9:  # 출근시간 (보통)
            return random.uniform(0.8, 1.2)
        elif 10 <= hour <= 17:  # 업무시간 (빠름)
            return random.uniform(0.5, 0.8)
        elif 18 <= hour <= 22:  # 저녁시간 (매우 활발)
            return random.uniform(0.3, 0.7)
        else:  # 밤시간 (느림)
            return random.uniform(1.5, 2.5)
    
    async def simulate_dns_lookup(self, domain: str) -> float:
        """DNS 조회 시뮬레이션"""
        now = time.time()
        
        # DNS 캐시 확인
        if domain in self.dns_cache:
            cache_age = now - self.dns_cache[domain]
            if cache_age < 300:  # 5분 캐시
                return random.uniform(0.001, 0.005)  # 캐시 히트
        
        # DNS 조회 시뮬레이션
        lookup_time = self.network_profile.dns_lookup_time / 1000.0  # ms to seconds
        jitter = random.uniform(-lookup_time * 0.3, lookup_time * 0.5)
        total_time = max(0.001, lookup_time + jitter)
        
        # 캐시에 저장
        self.dns_cache[domain] = now
        
        # 캐시 크기 관리
        if len(self.dns_cache) > self.network_profile.dns_cache_size:
            oldest_domain = min(self.dns_cache.keys(), key=lambda k: self.dns_cache[k])
            del self.dns_cache[oldest_domain]
        
        logger.debug(f"🔍 DNS 조회: {domain} ({total_time*1000:.1f}ms)")
        return total_time
    
    async def simulate_tcp_connection(self, host: str, port: int = 443) -> float:
        """TCP 연결 시뮬레이션"""
        now = time.time()
        connection_key = f"{host}:{port}"
        
        # 기존 연결 재사용 확인
        if connection_key in self.tcp_connections:
            connection_age = now - self.tcp_connections[connection_key]
            if connection_age < self.network_profile.keep_alive_timeout:
                self.stats['connection_reuses'] += 1
                return random.uniform(0.001, 0.010)  # 연결 재사용
        
        # 새 TCP 연결
        base_latency = self.network_profile.latency_ms / 1000.0
        jitter = self.network_profile.jitter_ms / 1000.0 * random.uniform(-1, 1)
        
        # TCP 3-way handshake (RTT * 1.5)
        connection_time = (base_latency + jitter) * 1.5
        
        # 패킷 로스 시뮬레이션
        if random.random() < self.network_profile.packet_loss_rate:
            connection_time *= random.uniform(2, 5)  # 재전송 지연
        
        # 연결 저장
        self.tcp_connections[connection_key] = now
        
        # 최대 연결 수 관리
        if len(self.tcp_connections) > self.network_profile.max_connections:
            oldest_connection = min(self.tcp_connections.keys(), 
                                  key=lambda k: self.tcp_connections[k])
            del self.tcp_connections[oldest_connection]
        
        logger.debug(f"🔗 TCP 연결: {connection_key} ({connection_time*1000:.1f}ms)")
        return connection_time
    
    async def simulate_ssl_handshake(self, host: str) -> float:
        """SSL 핸드셰이크 시뮬레이션"""
        # SSL 핸드셰이크는 보통 2-3 RTT
        base_latency = self.network_profile.latency_ms / 1000.0
        jitter = self.network_profile.jitter_ms / 1000.0 * random.uniform(-1, 1)
        
        handshake_time = (base_latency + jitter) * random.uniform(2.0, 3.5)
        
        # 일부 호스트는 느린 SSL 처리
        if random.random() < 0.1:
            handshake_time *= random.uniform(2, 4)
        
        logger.debug(f"🔐 SSL 핸드셰이크: {host} ({handshake_time*1000:.1f}ms)")
        return handshake_time
    
    async def simulate_request_send(self, data_size: int = 0) -> float:
        """요청 전송 시뮬레이션"""
        # 기본 HTTP 헤더 크기 + 데이터
        total_size = 500 + data_size  # bytes
        
        # 업로드 속도 기반 계산
        upload_bps = self.network_profile.upload_mbps * 1024 * 1024 / 8
        send_time = total_size / upload_bps
        
        # 최소 시간과 지터
        send_time = max(0.001, send_time)
        jitter = send_time * random.uniform(-0.2, 0.3)
        
        return send_time + jitter
    
    async def simulate_response_receive(self, response_size: int) -> float:
        """응답 수신 시뮬레이션"""
        if response_size <= 0:
            response_size = random.randint(1024, 50*1024)  # 1KB-50KB
        
        # 다운로드 속도 기반 계산
        download_bps = self.network_profile.download_mbps * 1024 * 1024 / 8
        receive_time = response_size / download_bps
        
        # TCP slow start 시뮬레이션 (첫 부분은 느리게)
        if response_size > 10*1024:  # 10KB 이상
            slow_start_factor = random.uniform(1.2, 2.0)
            receive_time *= slow_start_factor
        
        # 네트워크 지터와 혼잡
        jitter = receive_time * random.uniform(-0.1, 0.4)
        total_time = max(0.001, receive_time + jitter)
        
        # 패킷 로스로 인한 재전송
        if random.random() < self.network_profile.packet_loss_rate:
            total_time *= random.uniform(1.5, 3.0)
        
        return total_time
    
    async def execute_request_with_timing(self, 
                                        url: str, 
                                        method: str = "GET",
                                        data_size: int = 0,
                                        expected_response_size: int = 0) -> RequestTiming:
        """타이밍 시뮬레이션과 함께 요청 실행"""
        
        timing = RequestTiming(url=url, method=method)
        timing.start_time = time.time()
        
        # URL 파싱
        from urllib.parse import urlparse
        parsed = urlparse(url)
        host = parsed.netloc
        domain = host.split(':')[0]
        port = 443 if parsed.scheme == 'https' else 80
        
        try:
            # 1. DNS 조회
            timing.dns_lookup_time = await self.simulate_dns_lookup(domain)
            await asyncio.sleep(timing.dns_lookup_time)
            
            # 2. TCP 연결
            timing.tcp_connect_time = await self.simulate_tcp_connection(host, port)
            await asyncio.sleep(timing.tcp_connect_time)
            
            # 3. SSL 핸드셰이크 (HTTPS만)
            if parsed.scheme == 'https':
                timing.ssl_handshake_time = await self.simulate_ssl_handshake(host)
                await asyncio.sleep(timing.ssl_handshake_time)
            
            # 4. 요청 전송
            timing.request_send_time = await self.simulate_request_send(data_size)
            await asyncio.sleep(timing.request_send_time)
            
            # 5. 서버 처리 대기 (실제 서버 응답시간 시뮬레이션)
            server_processing_time = random.uniform(0.1, 2.0)
            timing.response_wait_time = server_processing_time
            await asyncio.sleep(server_processing_time)
            
            # 6. 응답 수신
            response_size = expected_response_size or random.randint(1024, 100*1024)
            timing.response_receive_time = await self.simulate_response_receive(response_size)
            await asyncio.sleep(timing.response_receive_time)
            
            timing.response_size = response_size
            timing.response_status = 200
            
        except Exception as e:
            logger.error(f"요청 실행 실패: {e}")
            timing.response_status = 500
        
        timing.end_time = time.time()
        
        # 통계 업데이트
        self.request_history.append(timing)
        self.server_response_times.append(timing.response_wait_time)
        self.last_request_time = timing.end_time
        self.stats['total_requests'] += 1
        
        # 히스토리 크기 제한
        if len(self.request_history) > 100:
            self.request_history.pop(0)
        if len(self.server_response_times) > 50:
            self.server_response_times.pop(0)
        
        logger.info(f"🌐 요청 완료: {url} ({timing.total_time*1000:.1f}ms)")
        return timing
    
    async def wait_for_human_like_delay(self, url: str, method: str = "GET") -> float:
        """인간적인 지연 대기"""
        delay = await self.calculate_request_delay(url, method)
        await asyncio.sleep(delay)
        return delay
    
    def detect_rate_limiting(self, response_status: int, response_headers: Dict[str, str] = None) -> bool:
        """Rate limiting 감지"""
        # HTTP 상태 코드 기반 감지
        if response_status in [429, 503, 509]:
            self.detected_rate_limiting = True
            self.stats['rate_limit_detections'] += 1
            logger.warning(f"⚠️ Rate limiting 감지: HTTP {response_status}")
            return True
        
        # 헤더 기반 감지
        if response_headers:
            rate_limit_headers = [
                'x-ratelimit-remaining',
                'x-rate-limit-remaining',
                'ratelimit-remaining'
            ]
            
            for header in rate_limit_headers:
                if header in response_headers:
                    remaining = response_headers[header]
                    try:
                        if int(remaining) < 10:  # 10개 미만 남음
                            self.detected_rate_limiting = True
                            logger.warning(f"⚠️ Rate limit 경고: {remaining}개 남음")
                            return True
                    except:
                        pass
        
        return False
    
    def adapt_to_server_performance(self, response_time: float):
        """서버 성능에 따른 적응"""
        if response_time > 5.0:
            # 서버가 매우 느림 - 요청 간격 늘리기
            self.human_factor *= 1.2
        elif response_time < 0.5:
            # 서버가 빠름 - 요청 간격 약간 줄이기
            self.human_factor *= 0.95
        
        # 극값 제한
        self.human_factor = max(0.3, min(3.0, self.human_factor))
    
    def change_activity_type(self, activity_type: ActivityType):
        """활동 타입 변경"""
        old_type = self.activity_type
        self.activity_type = activity_type
        logger.info(f"🔄 활동 타입 변경: {old_type.value} → {activity_type.value}")
    
    def simulate_network_change(self, network_type: Optional[NetworkType] = None):
        """네트워크 환경 변경 (WiFi ↔ 모바일 등)"""
        if network_type:
            self.network_type = network_type
        else:
            # 랜덤 네트워크 변경
            networks = [NetworkType.WIFI_5G, NetworkType.WIFI_2G, NetworkType.LTE]
            self.network_type = random.choice(networks)
        
        self.network_profile = self.create_network_profile()
        
        # 연결 캐시 초기화 (네트워크 변경시)
        self.tcp_connections.clear()
        self.dns_cache.clear()
        
        logger.info(f"📶 네트워크 변경: {self.network_type.value}")
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """성능 통계 반환"""
        if not self.request_history:
            return {}
        
        # 최근 요청들의 통계
        recent_requests = self.request_history[-20:]
        total_times = [r.total_time for r in recent_requests]
        dns_times = [r.dns_lookup_time for r in recent_requests]
        connect_times = [r.tcp_connect_time for r in recent_requests]
        
        intervals = []
        for i in range(1, len(recent_requests)):
            interval = recent_requests[i].start_time - recent_requests[i-1].end_time
            intervals.append(interval)
        
        return {
            'network_profile': {
                'type': self.network_type.value,
                'download_mbps': self.network_profile.download_mbps,
                'latency_ms': self.network_profile.latency_ms
            },
            'timing_stats': {
                'avg_total_time': statistics.mean(total_times) if total_times else 0,
                'avg_dns_time': statistics.mean(dns_times) if dns_times else 0,
                'avg_connect_time': statistics.mean(connect_times) if connect_times else 0,
                'avg_request_interval': statistics.mean(intervals) if intervals else 0
            },
            'session_stats': self.stats,
            'adaptive_settings': {
                'human_factor': self.human_factor,
                'activity_type': self.activity_type.value,
                'consecutive_requests': self.consecutive_requests
            }
        }
    
    def reset_session(self):
        """세션 리셋"""
        logger.info("🔄 네트워크 세션 리셋")
        
        self.session_start_time = time.time()
        self.page_load_count = 0
        self.consecutive_requests = 0
        self.last_request_time = 0.0
        self.detected_rate_limiting = False
        
        # 연결 캐시는 유지 (실제 브라우저처럼)
        # self.tcp_connections.clear()
        # self.dns_cache.clear()

# 편의 함수들
async def create_network_timing_optimizer(network_type: NetworkType = NetworkType.WIFI_5G,
                                        activity_type: ActivityType = ActivityType.BROWSING) -> NetworkTimingOptimizer:
    """네트워크 타이밍 최적화 시스템 생성"""
    return NetworkTimingOptimizer(network_type=network_type, activity_type=activity_type)

async def test_network_timing():
    """네트워크 타이밍 테스트"""
    logger.info("🧪 네트워크 타이밍 최적화 테스트 시작")
    
    optimizer = await create_network_timing_optimizer(
        network_type=NetworkType.WIFI_5G,
        activity_type=ActivityType.SHOPPING
    )
    
    test_urls = [
        "https://mmm-hankook.co.kr",
        "https://mmm-hankook.co.kr/products",
        "https://mmm-hankook.co.kr/product/12345",
        "https://mmm-hankook.co.kr/cart",
        "https://mmm-hankook.co.kr/checkout"
    ]
    
    logger.info("🛒 쇼핑 시나리오 시뮬레이션...")
    
    for i, url in enumerate(test_urls):
        logger.info(f"\n📋 단계 {i+1}: {url}")
        
        # 인간적 지연 대기
        delay = await optimizer.wait_for_human_like_delay(url)
        logger.info(f"  ⏱️ 지연 시간: {delay:.2f}초")
        
        # 요청 실행 시뮬레이션
        timing = await optimizer.execute_request_with_timing(
            url=url,
            expected_response_size=random.randint(10*1024, 500*1024)
        )
        
        # 상세 타이밍 출력
        logger.info(f"  📊 타이밍 분석:")
        logger.info(f"    DNS 조회: {timing.dns_lookup_time*1000:.1f}ms")
        logger.info(f"    TCP 연결: {timing.tcp_connect_time*1000:.1f}ms") 
        logger.info(f"    SSL 핸드셰이크: {timing.ssl_handshake_time*1000:.1f}ms")
        logger.info(f"    요청 전송: {timing.request_send_time*1000:.1f}ms")
        logger.info(f"    응답 대기: {timing.response_wait_time*1000:.1f}ms")
        logger.info(f"    응답 수신: {timing.response_receive_time*1000:.1f}ms")
        logger.info(f"    총 시간: {timing.total_time*1000:.1f}ms")
        
        # 서버 성능에 따른 적응
        optimizer.adapt_to_server_performance(timing.response_wait_time)
    
    # 활동 타입 변경 테스트
    logger.info("\n🔄 활동 타입 변경: 읽기 모드")
    optimizer.change_activity_type(ActivityType.READING)
    
    # 긴 지연 테스트
    delay = await optimizer.wait_for_human_like_delay("https://blog.example.com/article")
    logger.info(f"📖 읽기 모드 지연: {delay:.2f}초")
    
    # 최종 통계
    stats = optimizer.get_performance_stats()
    logger.info(f"\n📊 최종 성능 통계:")
    for category, data in stats.items():
        logger.info(f"  {category}: {data}")

if __name__ == "__main__":
    # 테스트 실행
    asyncio.run(test_network_timing())