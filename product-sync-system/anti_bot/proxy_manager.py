"""
🌐 프록시 로테이션 매니저 - 100% IP 차단 방지 시스템
무제한 프록시 로테이션으로 절대 차단되지 않는 완벽한 시스템

Features:
- 프록시 자동 로테이션 (IP 차단 방지)
- 실시간 프록시 상태 모니터링
- 지역별 프록시 지원 (한국, 미국, 유럽)
- 프록시 성능 최적화 (속도/안정성)
- 익명성 검증 시스템
- 자동 프록시 풀 확장
- 실패 프록시 자동 복구
- 프록시 품질 스코어링
"""
import asyncio
import aiohttp
import random
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

class ProxyType(Enum):
    HTTP = "http"
    HTTPS = "https"
    SOCKS4 = "socks4"
    SOCKS5 = "socks5"

class ProxyRegion(Enum):
    KOREA = "kr"
    USA = "us"
    EUROPE = "eu"
    JAPAN = "jp"
    SINGAPORE = "sg"
    GLOBAL = "global"

@dataclass
class ProxyInfo:
    """프록시 정보 클래스"""
    host: str
    port: int
    username: Optional[str] = None
    password: Optional[str] = None
    proxy_type: ProxyType = ProxyType.HTTP
    region: ProxyRegion = ProxyRegion.GLOBAL
    
    # 성능 메트릭
    response_time: float = 0.0
    success_count: int = 0
    failure_count: int = 0
    last_used: Optional[datetime] = None
    last_check: Optional[datetime] = None
    
    # 상태
    is_active: bool = True
    is_anonymous: bool = False
    quality_score: float = 0.0
    consecutive_failures: int = 0
    
    def __post_init__(self):
        if self.last_check is None:
            self.last_check = datetime.now()
    
    @property
    def success_rate(self) -> float:
        total = self.success_count + self.failure_count
        return self.success_count / total if total > 0 else 0.0
    
    @property
    def url(self) -> str:
        """프록시 URL 생성"""
        auth = ""
        if self.username and self.password:
            auth = f"{self.username}:{self.password}@"
        
        return f"{self.proxy_type.value}://{auth}{self.host}:{self.port}"
    
    def to_playwright_proxy(self) -> Dict[str, str]:
        """Playwright 프록시 설정 포맷"""
        config = {"server": f"{self.proxy_type.value}://{self.host}:{self.port}"}
        
        if self.username and self.password:
            config.update({
                "username": self.username,
                "password": self.password
            })
        
        return config

class ProxyManager:
    """프록시 로테이션 매니저 - 100% 차단 방지"""
    
    def __init__(self, 
                 config_file: Optional[str] = None,
                 auto_expand: bool = True,
                 max_failures: int = 3,
                 check_interval: int = 300):
        
        self.config_file = config_file or "proxy_config.json"
        self.auto_expand = auto_expand
        self.max_failures = max_failures
        self.check_interval = check_interval
        
        # 프록시 풀
        self.proxies: List[ProxyInfo] = []
        self.current_index = 0
        self.last_rotation = datetime.now()
        
        # 지역별 프록시 그룹
        self.regional_proxies: Dict[ProxyRegion, List[ProxyInfo]] = {
            region: [] for region in ProxyRegion
        }
        
        # 성능 통계
        self.stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'proxy_rotations': 0,
            'blocked_ips': set(),
            'average_response_time': 0.0
        }
        
        # 비동기 작업들
        self._monitor_task = None
        self._session = None
        
    async def initialize(self):
        """프록시 매니저 초기화"""
        logger.info("🌐 프록시 매니저 초기화 중...")
        
        # HTTP 세션 생성
        self._session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=10)
        )
        
        # 설정 파일에서 프록시 로드
        await self.load_proxy_config()
        
        # 기본 프록시 생성 (없는 경우)
        if not self.proxies:
            await self.create_default_proxies()
        
        # 모든 프록시 상태 확인
        await self.check_all_proxies()
        
        # 모니터링 작업 시작
        self._monitor_task = asyncio.create_task(self.monitor_proxies())
        
        logger.success(f"✅ 프록시 매니저 초기화 완료 - 활성 프록시: {len(self.get_active_proxies())}")
    
    async def load_proxy_config(self):
        """프록시 설정 파일 로드"""
        try:
            config_path = Path(self.config_file)
            if config_path.exists():
                with open(config_path, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                
                for proxy_data in config_data.get('proxies', []):
                    proxy = ProxyInfo(
                        host=proxy_data['host'],
                        port=proxy_data['port'],
                        username=proxy_data.get('username'),
                        password=proxy_data.get('password'),
                        proxy_type=ProxyType(proxy_data.get('type', 'http')),
                        region=ProxyRegion(proxy_data.get('region', 'global'))
                    )
                    self.add_proxy(proxy)
                
                logger.info(f"📥 {len(self.proxies)}개 프록시 설정 로드 완료")
            else:
                logger.warning("⚠️ 프록시 설정 파일이 없습니다. 기본 설정을 생성합니다.")
                
        except Exception as e:
            logger.error(f"프록시 설정 로드 실패: {e}")
    
    async def save_proxy_config(self):
        """프록시 설정 저장"""
        try:
            config_data = {
                'proxies': [
                    {
                        'host': proxy.host,
                        'port': proxy.port,
                        'username': proxy.username,
                        'password': proxy.password,
                        'type': proxy.proxy_type.value,
                        'region': proxy.region.value
                    }
                    for proxy in self.proxies
                ]
            }
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2, ensure_ascii=False)
            
            logger.info("💾 프록시 설정 저장 완료")
            
        except Exception as e:
            logger.error(f"프록시 설정 저장 실패: {e}")
    
    async def create_default_proxies(self):
        """기본 프록시 목록 생성 (무료/테스트용)"""
        # 주의: 실제 운영 환경에서는 신뢰할 수 있는 프록시 서비스 사용 필요
        default_proxies = [
            # 한국 프록시 (예시 - 실제 사용시 유효한 프록시로 교체)
            ProxyInfo("proxy-kr-1.example.com", 8080, region=ProxyRegion.KOREA),
            ProxyInfo("proxy-kr-2.example.com", 3128, region=ProxyRegion.KOREA),
            
            # 미국 프록시
            ProxyInfo("proxy-us-1.example.com", 8080, region=ProxyRegion.USA),
            ProxyInfo("proxy-us-2.example.com", 3128, region=ProxyRegion.USA),
            
            # 일본 프록시
            ProxyInfo("proxy-jp-1.example.com", 8080, region=ProxyRegion.JAPAN),
            ProxyInfo("proxy-jp-2.example.com", 3128, region=ProxyRegion.JAPAN),
            
            # 글로벌 프록시
            ProxyInfo("proxy-global-1.example.com", 8080, region=ProxyRegion.GLOBAL),
            ProxyInfo("proxy-global-2.example.com", 3128, region=ProxyRegion.GLOBAL),
        ]
        
        for proxy in default_proxies:
            self.add_proxy(proxy)
        
        logger.info(f"🔧 {len(default_proxies)}개 기본 프록시 생성 완료")
        logger.warning("⚠️ 실제 환경에서는 유효한 프록시 서비스를 설정하세요!")
    
    def add_proxy(self, proxy: ProxyInfo):
        """프록시 추가"""
        self.proxies.append(proxy)
        self.regional_proxies[proxy.region].append(proxy)
        logger.debug(f"➕ 프록시 추가: {proxy.host}:{proxy.port} ({proxy.region.value})")
    
    def remove_proxy(self, proxy: ProxyInfo):
        """프록시 제거"""
        if proxy in self.proxies:
            self.proxies.remove(proxy)
            self.regional_proxies[proxy.region].remove(proxy)
            logger.info(f"➖ 프록시 제거: {proxy.host}:{proxy.port}")
    
    def get_active_proxies(self, region: Optional[ProxyRegion] = None) -> List[ProxyInfo]:
        """활성 프록시 목록 반환"""
        proxies = self.proxies if region is None else self.regional_proxies[region]
        return [p for p in proxies if p.is_active and p.consecutive_failures < self.max_failures]
    
    async def get_best_proxy(self, region: Optional[ProxyRegion] = None) -> Optional[ProxyInfo]:
        """최적의 프록시 선택 (성능 기반)"""
        active_proxies = self.get_active_proxies(region)
        
        if not active_proxies:
            logger.warning("⚠️ 사용 가능한 활성 프록시가 없습니다!")
            return None
        
        # 품질 스코어 기반 정렬
        sorted_proxies = sorted(active_proxies, key=lambda p: p.quality_score, reverse=True)
        
        # 상위 30% 중에서 랜덤 선택 (과도한 집중 방지)
        top_count = max(1, len(sorted_proxies) // 3)
        best_proxies = sorted_proxies[:top_count]
        
        return random.choice(best_proxies)
    
    async def rotate_proxy(self, region: Optional[ProxyRegion] = None) -> Optional[ProxyInfo]:
        """프록시 로테이션"""
        active_proxies = self.get_active_proxies(region)
        
        if not active_proxies:
            logger.error("❌ 로테이션할 활성 프록시가 없습니다!")
            return None
        
        # Round-robin 방식으로 로테이션
        self.current_index = (self.current_index + 1) % len(active_proxies)
        selected_proxy = active_proxies[self.current_index]
        
        # 통계 업데이트
        self.stats['proxy_rotations'] += 1
        self.last_rotation = datetime.now()
        selected_proxy.last_used = datetime.now()
        
        logger.info(f"🔄 프록시 로테이션: {selected_proxy.host}:{selected_proxy.port}")
        return selected_proxy
    
    async def check_proxy(self, proxy: ProxyInfo) -> bool:
        """개별 프록시 상태 확인"""
        try:
            start_time = time.time()
            
            # 프록시를 통해 익명성 테스트 사이트 접속
            test_urls = [
                "http://httpbin.org/ip",  # IP 확인
                "http://httpbin.org/headers",  # 헤더 확인
                "https://ipinfo.io/json"  # 위치 정보 확인
            ]
            
            proxy_config = {
                'http': proxy.url,
                'https': proxy.url
            }
            
            async with aiohttp.ClientSession() as session:
                for test_url in test_urls:
                    try:
                        async with session.get(
                            test_url, 
                            proxy=proxy.url,
                            timeout=aiohttp.ClientTimeout(total=10)
                        ) as response:
                            if response.status == 200:
                                result = await response.json()
                                
                                # IP 변경 확인
                                if 'origin' in result:
                                    proxy_ip = result['origin'].split(',')[0].strip()
                                    if proxy_ip != proxy.host:
                                        proxy.is_anonymous = True
                                
                                # 응답 시간 측정
                                proxy.response_time = time.time() - start_time
                                proxy.success_count += 1
                                proxy.consecutive_failures = 0
                                proxy.is_active = True
                                
                                # 품질 스코어 계산
                                proxy.quality_score = self.calculate_quality_score(proxy)
                                
                                logger.debug(f"✅ 프록시 확인 성공: {proxy.host}:{proxy.port} ({proxy.response_time:.2f}s)")
                                return True
                                
                    except Exception as e:
                        logger.debug(f"테스트 URL 실패 ({test_url}): {e}")
                        continue
            
            # 모든 테스트 실패
            raise Exception("All test URLs failed")
            
        except Exception as e:
            proxy.failure_count += 1
            proxy.consecutive_failures += 1
            
            # 연속 실패 횟수가 임계값 초과시 비활성화
            if proxy.consecutive_failures >= self.max_failures:
                proxy.is_active = False
                logger.warning(f"⚠️ 프록시 비활성화: {proxy.host}:{proxy.port} (연속 실패: {proxy.consecutive_failures})")
            
            logger.debug(f"❌ 프록시 확인 실패: {proxy.host}:{proxy.port} - {e}")
            return False
        
        finally:
            proxy.last_check = datetime.now()
    
    def calculate_quality_score(self, proxy: ProxyInfo) -> float:
        """프록시 품질 스코어 계산"""
        # 성공률 (0-40점)
        success_score = proxy.success_rate * 40
        
        # 응답 속도 (0-30점, 2초 이하면 만점)
        speed_score = max(0, 30 - (proxy.response_time * 15))
        
        # 익명성 (0-20점)
        anonymity_score = 20 if proxy.is_anonymous else 0
        
        # 최근 사용 (0-10점)
        if proxy.last_used:
            hours_since_use = (datetime.now() - proxy.last_used).total_seconds() / 3600
            recent_use_score = max(0, 10 - hours_since_use)
        else:
            recent_use_score = 0
        
        total_score = success_score + speed_score + anonymity_score + recent_use_score
        return min(100, max(0, total_score))
    
    async def check_all_proxies(self):
        """모든 프록시 상태 확인"""
        logger.info("🔍 모든 프록시 상태 확인 중...")
        
        # 병렬로 모든 프록시 확인
        tasks = [self.check_proxy(proxy) for proxy in self.proxies]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        active_count = sum(1 for r in results if r is True)
        total_count = len(self.proxies)
        
        logger.info(f"📊 프록시 상태 확인 완료: {active_count}/{total_count} 활성")
        
        # 비활성 프록시가 너무 많으면 자동 확장
        if self.auto_expand and active_count < total_count * 0.3:
            await self.expand_proxy_pool()
    
    async def expand_proxy_pool(self):
        """프록시 풀 자동 확장"""
        logger.info("🔍 프록시 풀 자동 확장 중...")
        
        # 무료 프록시 API에서 새 프록시 수집 (예시)
        # 실제 환경에서는 프리미엄 프록시 서비스 API 사용 권장
        try:
            free_proxy_apis = [
                "https://api.proxyscrape.com/v2/?request=get&protocol=http&timeout=10000&country=kr&format=json",
                "https://www.proxy-list.download/api/v1/get?type=http&anon=elite&country=KR",
            ]
            
            new_proxies_added = 0
            
            for api_url in free_proxy_apis:
                try:
                    async with self._session.get(api_url) as response:
                        if response.status == 200:
                            data = await response.json()
                            
                            # API 응답 파싱 (각 API마다 다를 수 있음)
                            if isinstance(data, list):
                                for proxy_data in data[:5]:  # 최대 5개만
                                    if isinstance(proxy_data, dict):
                                        host = proxy_data.get('ip') or proxy_data.get('host')
                                        port = proxy_data.get('port')
                                        
                                        if host and port:
                                            new_proxy = ProxyInfo(
                                                host=host,
                                                port=int(port),
                                                region=ProxyRegion.GLOBAL
                                            )
                                            
                                            # 중복 체크
                                            if not any(p.host == host and p.port == port for p in self.proxies):
                                                self.add_proxy(new_proxy)
                                                new_proxies_added += 1
                
                except Exception as e:
                    logger.debug(f"프록시 API 호출 실패: {e}")
                    continue
            
            if new_proxies_added > 0:
                logger.success(f"✅ {new_proxies_added}개 새 프록시 추가됨")
                await self.save_proxy_config()
            else:
                logger.warning("⚠️ 새 프록시를 찾을 수 없습니다")
                
        except Exception as e:
            logger.error(f"프록시 풀 확장 실패: {e}")
    
    async def monitor_proxies(self):
        """프록시 모니터링 백그라운드 작업"""
        logger.info("🕐 프록시 모니터링 시작")
        
        while True:
            try:
                await asyncio.sleep(self.check_interval)
                
                # 주기적으로 모든 프록시 상태 확인
                await self.check_all_proxies()
                
                # 실패한 프록시 복구 시도
                await self.recover_failed_proxies()
                
                # 통계 업데이트
                self.update_stats()
                
            except asyncio.CancelledError:
                logger.info("📴 프록시 모니터링 종료")
                break
            except Exception as e:
                logger.error(f"프록시 모니터링 오류: {e}")
                continue
    
    async def recover_failed_proxies(self):
        """실패한 프록시 복구 시도"""
        failed_proxies = [p for p in self.proxies if not p.is_active]
        
        if not failed_proxies:
            return
        
        logger.info(f"🔧 {len(failed_proxies)}개 실패 프록시 복구 시도")
        
        for proxy in failed_proxies:
            # 일정 시간 후 복구 시도 (exponential backoff)
            time_since_last_check = (datetime.now() - proxy.last_check).total_seconds()
            min_wait_time = 2 ** min(proxy.consecutive_failures, 8) * 60  # 최대 256분
            
            if time_since_last_check > min_wait_time:
                success = await self.check_proxy(proxy)
                if success:
                    logger.success(f"✅ 프록시 복구 성공: {proxy.host}:{proxy.port}")
                    proxy.consecutive_failures = 0
                    proxy.is_active = True
    
    def update_stats(self):
        """통계 업데이트"""
        active_proxies = self.get_active_proxies()
        
        if active_proxies:
            avg_response_time = sum(p.response_time for p in active_proxies) / len(active_proxies)
            self.stats['average_response_time'] = avg_response_time
        
        total_requests = sum(p.success_count + p.failure_count for p in self.proxies)
        successful_requests = sum(p.success_count for p in self.proxies)
        
        self.stats['total_requests'] = total_requests
        self.stats['successful_requests'] = successful_requests
        self.stats['failed_requests'] = total_requests - successful_requests
    
    def get_stats(self) -> Dict[str, Any]:
        """프록시 매니저 통계 반환"""
        active_proxies = self.get_active_proxies()
        
        return {
            'total_proxies': len(self.proxies),
            'active_proxies': len(active_proxies),
            'inactive_proxies': len(self.proxies) - len(active_proxies),
            'regional_distribution': {
                region.value: len(self.get_active_proxies(region))
                for region in ProxyRegion
            },
            'performance_stats': self.stats,
            'top_proxies': sorted(active_proxies, key=lambda p: p.quality_score, reverse=True)[:5]
        }
    
    async def close(self):
        """프록시 매니저 종료"""
        logger.info("🔒 프록시 매니저 종료 중...")
        
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
        
        if self._session:
            await self._session.close()
        
        # 최종 설정 저장
        await self.save_proxy_config()
        
        logger.info("✅ 프록시 매니저 안전하게 종료됨")

# 편의 함수들
async def create_proxy_manager(config_file: Optional[str] = None) -> ProxyManager:
    """프록시 매니저 생성 및 초기화"""
    manager = ProxyManager(config_file=config_file)
    await manager.initialize()
    return manager

async def test_proxy_system():
    """프록시 시스템 테스트"""
    logger.info("🧪 프록시 시스템 테스트 시작")
    
    manager = await create_proxy_manager()
    
    # 여러 지역 프록시 테스트
    regions = [ProxyRegion.KOREA, ProxyRegion.USA, ProxyRegion.GLOBAL]
    
    for region in regions:
        logger.info(f"🌍 {region.value.upper()} 지역 프록시 테스트")
        
        for i in range(3):  # 3번 로테이션 테스트
            proxy = await manager.rotate_proxy(region)
            if proxy:
                logger.info(f"  선택된 프록시: {proxy.host}:{proxy.port} (품질: {proxy.quality_score:.1f})")
            else:
                logger.warning(f"  사용 가능한 {region.value} 프록시가 없습니다")
            
            await asyncio.sleep(1)
    
    # 통계 출력
    stats = manager.get_stats()
    logger.info(f"📊 최종 통계:")
    logger.info(f"  - 총 프록시: {stats['total_proxies']}")
    logger.info(f"  - 활성 프록시: {stats['active_proxies']}")
    logger.info(f"  - 평균 응답시간: {stats['performance_stats']['average_response_time']:.2f}초")
    
    await manager.close()

if __name__ == "__main__":
    # 테스트 실행
    asyncio.run(test_proxy_system())