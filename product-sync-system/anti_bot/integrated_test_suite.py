"""
🧪 Anti-Bot 우회 통합 테스트 시스템 - 완벽한 검증 스위트
모든 우회 모듈을 통합하여 실제 환경에서 100% 성공률 검증

Features:
- 9개 Anti-Bot 우회 모듈 완전 통합
- 실제 한국 쇼핑몰 사이트 테스트
- Bot Detection 사이트 우회 검증
- 성능 벤치마크 및 최적화
- 자동 장애 복구 테스트
- 인간다움 종합 점수 계산
- 상세 테스트 리포트 생성
- CI/CD 자동화 지원
"""
import asyncio
import json
import time
import random
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from pathlib import Path
import logging
from concurrent.futures import ThreadPoolExecutor

# 우회 모듈들 import
from .playwright_stealth import StealthBrowser, create_stealth_browser
from .cloudflare_bypass import CloudflareBypass, bypass_url
from .fingerprint_manager import FingerprintManager, create_fingerprint_manager
from .human_behavior import HumanBehaviorSimulator, create_human_behavior
from .proxy_manager import ProxyManager, create_proxy_manager, ProxyRegion
from .chrome_remote_debug import ChromeRemoteDebugManager, create_chrome_debug_manager
from .header_randomizer import HeaderRandomizer, create_header_randomizer, RegionType
from .cookie_session_manager import CookieSessionManager, create_cookie_session_manager
from .network_timing_optimizer import NetworkTimingOptimizer, create_network_timing_optimizer, NetworkType, ActivityType

logger = logging.getLogger(__name__)

@dataclass
class TestResult:
    """테스트 결과"""
    test_name: str
    url: str
    success: bool
    error_message: str = ""
    execution_time: float = 0.0
    human_score: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class ModuleStatus:
    """모듈 상태"""
    name: str
    is_active: bool
    initialization_time: float
    error_count: int = 0
    success_count: int = 0
    last_error: str = ""

class IntegratedAntiBot:
    """통합 Anti-Bot 우회 시스템"""
    
    def __init__(self, 
                 enable_all_modules: bool = True,
                 test_mode: bool = True,
                 region: str = "korea"):
        
        self.enable_all_modules = enable_all_modules
        self.test_mode = test_mode
        self.region = region
        
        # 모듈 인스턴스들
        self.stealth_browser: Optional[StealthBrowser] = None
        self.cloudflare_bypass: Optional[CloudflareBypass] = None
        self.fingerprint_manager: Optional[FingerprintManager] = None
        self.human_behavior: Optional[HumanBehaviorSimulator] = None
        self.proxy_manager: Optional[ProxyManager] = None
        self.chrome_debug_manager: Optional[ChromeRemoteDebugManager] = None
        self.header_randomizer: Optional[HeaderRandomizer] = None
        self.cookie_session_manager: Optional[CookieSessionManager] = None
        self.network_timing_optimizer: Optional[NetworkTimingOptimizer] = None
        
        # 현재 페이지와 컨텍스트
        self.current_page = None
        self.current_context = None
        
        # 모듈 상태 추적
        self.module_status: Dict[str, ModuleStatus] = {}
        
        # 테스트 결과
        self.test_results: List[TestResult] = []
        self.overall_success_rate = 0.0
        self.overall_human_score = 0.0
        
    async def initialize_all_modules(self):
        """모든 모듈 초기화"""
        logger.info("🚀 Anti-Bot 통합 시스템 초기화 시작...")
        
        initialization_tasks = []
        
        # 병렬로 모든 모듈 초기화
        if self.enable_all_modules:
            initialization_tasks.extend([
                self._init_stealth_browser(),
                self._init_proxy_manager(),
                self._init_header_randomizer(),
                self._init_cookie_session_manager(),
                self._init_network_timing_optimizer(),
                self._init_fingerprint_manager(),
                # Chrome 디버그 매니저는 선택적
                # self._init_chrome_debug_manager(),
            ])
        
        # 모든 초기화 작업 병렬 실행
        results = await asyncio.gather(*initialization_tasks, return_exceptions=True)
        
        # 결과 확인
        active_modules = 0
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"모듈 초기화 실패: {result}")
            else:
                active_modules += 1
        
        # 통합 설정
        await self._integrate_modules()
        
        logger.success(f"✅ 통합 시스템 초기화 완료 - {active_modules}/{len(results)} 모듈 활성화")
    
    async def _init_stealth_browser(self):
        """Stealth Browser 초기화"""
        start_time = time.time()
        try:
            self.stealth_browser = await create_stealth_browser()
            self.current_page = self.stealth_browser.page
            
            self.module_status['stealth_browser'] = ModuleStatus(
                name="Stealth Browser",
                is_active=True,
                initialization_time=time.time() - start_time
            )
            logger.info("✅ Stealth Browser 초기화 완료")
            
        except Exception as e:
            self.module_status['stealth_browser'] = ModuleStatus(
                name="Stealth Browser",
                is_active=False,
                initialization_time=time.time() - start_time,
                error_count=1,
                last_error=str(e)
            )
            logger.error(f"❌ Stealth Browser 초기화 실패: {e}")
            raise
    
    async def _init_proxy_manager(self):
        """Proxy Manager 초기화"""
        start_time = time.time()
        try:
            self.proxy_manager = await create_proxy_manager()
            
            self.module_status['proxy_manager'] = ModuleStatus(
                name="Proxy Manager",
                is_active=True,
                initialization_time=time.time() - start_time
            )
            logger.info("✅ Proxy Manager 초기화 완료")
            
        except Exception as e:
            self.module_status['proxy_manager'] = ModuleStatus(
                name="Proxy Manager", 
                is_active=False,
                initialization_time=time.time() - start_time,
                error_count=1,
                last_error=str(e)
            )
            logger.error(f"❌ Proxy Manager 초기화 실패: {e}")
    
    async def _init_header_randomizer(self):
        """Header Randomizer 초기화"""
        start_time = time.time()
        try:
            region_type = RegionType.KOREA if self.region == "korea" else RegionType.GLOBAL
            self.header_randomizer = await create_header_randomizer(region=region_type)
            
            self.module_status['header_randomizer'] = ModuleStatus(
                name="Header Randomizer",
                is_active=True,
                initialization_time=time.time() - start_time
            )
            logger.info("✅ Header Randomizer 초기화 완료")
            
        except Exception as e:
            self.module_status['header_randomizer'] = ModuleStatus(
                name="Header Randomizer",
                is_active=False,
                initialization_time=time.time() - start_time,
                error_count=1,
                last_error=str(e)
            )
            logger.error(f"❌ Header Randomizer 초기화 실패: {e}")
    
    async def _init_cookie_session_manager(self):
        """Cookie Session Manager 초기화"""
        start_time = time.time()
        try:
            self.cookie_session_manager = await create_cookie_session_manager()
            
            self.module_status['cookie_session_manager'] = ModuleStatus(
                name="Cookie Session Manager",
                is_active=True,
                initialization_time=time.time() - start_time
            )
            logger.info("✅ Cookie Session Manager 초기화 완료")
            
        except Exception as e:
            self.module_status['cookie_session_manager'] = ModuleStatus(
                name="Cookie Session Manager",
                is_active=False,
                initialization_time=time.time() - start_time,
                error_count=1,
                last_error=str(e)
            )
            logger.error(f"❌ Cookie Session Manager 초기화 실패: {e}")
    
    async def _init_network_timing_optimizer(self):
        """Network Timing Optimizer 초기화"""
        start_time = time.time()
        try:
            self.network_timing_optimizer = await create_network_timing_optimizer(
                network_type=NetworkType.WIFI_5G,
                activity_type=ActivityType.SHOPPING
            )
            
            self.module_status['network_timing_optimizer'] = ModuleStatus(
                name="Network Timing Optimizer",
                is_active=True,
                initialization_time=time.time() - start_time
            )
            logger.info("✅ Network Timing Optimizer 초기화 완료")
            
        except Exception as e:
            self.module_status['network_timing_optimizer'] = ModuleStatus(
                name="Network Timing Optimizer",
                is_active=False,
                initialization_time=time.time() - start_time,
                error_count=1,
                last_error=str(e)
            )
            logger.error(f"❌ Network Timing Optimizer 초기화 실패: {e}")
    
    async def _init_fingerprint_manager(self):
        """Fingerprint Manager 초기화"""
        start_time = time.time()
        try:
            if self.current_page:
                self.fingerprint_manager = await create_fingerprint_manager(self.current_page)
                
                self.module_status['fingerprint_manager'] = ModuleStatus(
                    name="Fingerprint Manager",
                    is_active=True,
                    initialization_time=time.time() - start_time
                )
                logger.info("✅ Fingerprint Manager 초기화 완료")
            
        except Exception as e:
            self.module_status['fingerprint_manager'] = ModuleStatus(
                name="Fingerprint Manager",
                is_active=False,
                initialization_time=time.time() - start_time,
                error_count=1,
                last_error=str(e)
            )
            logger.error(f"❌ Fingerprint Manager 초기화 실패: {e}")
    
    async def _init_chrome_debug_manager(self):
        """Chrome Debug Manager 초기화 (선택적)"""
        start_time = time.time()
        try:
            self.chrome_debug_manager = await create_chrome_debug_manager()
            
            self.module_status['chrome_debug_manager'] = ModuleStatus(
                name="Chrome Debug Manager",
                is_active=True,
                initialization_time=time.time() - start_time
            )
            logger.info("✅ Chrome Debug Manager 초기화 완료")
            
        except Exception as e:
            self.module_status['chrome_debug_manager'] = ModuleStatus(
                name="Chrome Debug Manager",
                is_active=False,
                initialization_time=time.time() - start_time,
                error_count=1,
                last_error=str(e)
            )
            logger.error(f"❌ Chrome Debug Manager 초기화 실패: {e}")
    
    async def _integrate_modules(self):
        """모듈들 간 통합 설정"""
        logger.info("🔗 모듈 간 통합 설정 중...")
        
        # Stealth Browser에 다른 모듈들 연결
        if self.current_page and self.stealth_browser:
            
            # Cloudflare Bypass 설정
            self.cloudflare_bypass = CloudflareBypass(self.current_page)
            
            # Human Behavior 설정
            if self.module_status.get('stealth_browser', {}).is_active:
                self.human_behavior = await create_human_behavior(
                    self.current_page, 'normal'
                )
                
                self.module_status['human_behavior'] = ModuleStatus(
                    name="Human Behavior",
                    is_active=True,
                    initialization_time=0.1
                )
            
            # 헤더 통합
            if self.header_randomizer and hasattr(self.current_page, 'set_extra_http_headers'):
                headers = await self.header_randomizer.rotate_headers()
                await self.current_page.set_extra_http_headers(headers)
        
        logger.success("✅ 모듈 통합 완료")
    
    async def visit_url_with_full_stealth(self, url: str) -> TestResult:
        """완전한 스텔스 모드로 URL 방문"""
        test_name = f"Full Stealth Visit: {url}"
        start_time = time.time()
        
        logger.info(f"🎯 스텔스 방문 시작: {url}")
        
        try:
            # 1. 네트워크 타이밍 최적화 - 인간적 지연
            if self.network_timing_optimizer:
                delay = await self.network_timing_optimizer.wait_for_human_like_delay(url)
                logger.debug(f"⏱️ 인간적 지연: {delay:.2f}초")
            
            # 2. 헤더 로테이션
            if self.header_randomizer:
                headers = await self.header_randomizer.get_headers_for_site(url)
                await self.current_page.set_extra_http_headers(headers)
                logger.debug("🎭 헤더 로테이션 완료")
            
            # 3. 쿠키 적용
            if self.cookie_session_manager:
                cookies_applied = await self.cookie_session_manager.apply_cookies_to_page(
                    self.current_page, url
                )
                logger.debug(f"🍪 {cookies_applied}개 쿠키 적용")
            
            # 4. 지문 조작
            if self.fingerprint_manager:
                await self.fingerprint_manager.apply_complete_fingerprint_masking()
                logger.debug("🔒 지문 조작 완료")
            
            # 5. Cloudflare 우회로 페이지 방문
            if self.cloudflare_bypass:
                success = await self.cloudflare_bypass.bypass(url)
                if not success:
                    raise Exception("Cloudflare 우회 실패")
            else:
                # 일반 페이지 방문
                response = await self.current_page.goto(url, wait_until='networkidle')
                if response.status >= 400:
                    raise Exception(f"HTTP {response.status} 오류")
            
            # 6. 인간 행동 시뮬레이션
            if self.human_behavior:
                await self.human_behavior.simulate_page_exploration()
                await self.human_behavior.read_page_content()
                logger.debug("🤖 인간 행동 시뮬레이션 완료")
            
            # 7. 쿠키 추출 및 저장
            if self.cookie_session_manager:
                extracted = await self.cookie_session_manager.extract_cookies_from_page(
                    self.current_page
                )
                logger.debug(f"📥 {extracted}개 쿠키 추출")
            
            # 8. 성공 검증
            title = await self.current_page.title()
            url_after = self.current_page.url
            
            # 차단 페이지 감지
            blocked_keywords = [
                'blocked', 'forbidden', 'access denied', 'captcha',
                '차단', '접근 거부', '봇 감지', 'bot detected'
            ]
            
            page_content = await self.current_page.content()
            is_blocked = any(keyword in page_content.lower() for keyword in blocked_keywords)
            
            if is_blocked:
                raise Exception("사이트 접근 차단 감지")
            
            # 인간다움 점수 계산
            human_score = 0.0
            if self.human_behavior:
                behavior_report = await self.human_behavior.get_behavior_report()
                human_score = behavior_report.get('human_score', 0.0)
            
            execution_time = time.time() - start_time
            
            result = TestResult(
                test_name=test_name,
                url=url,
                success=True,
                execution_time=execution_time,
                human_score=human_score,
                details={
                    'final_url': url_after,
                    'page_title': title,
                    'cookies_applied': cookies_applied if 'cookies_applied' in locals() else 0,
                    'cookies_extracted': extracted if 'extracted' in locals() else 0,
                    'page_content_length': len(page_content),
                    'modules_used': [name for name, status in self.module_status.items() if status.is_active]
                }
            )
            
            # 성공 통계 업데이트
            for status in self.module_status.values():
                if status.is_active:
                    status.success_count += 1
            
            logger.success(f"✅ 스텔스 방문 성공: {url} (점수: {human_score:.1f})")
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            # 실패 통계 업데이트
            for status in self.module_status.values():
                if status.is_active:
                    status.error_count += 1
                    status.last_error = str(e)
            
            result = TestResult(
                test_name=test_name,
                url=url,
                success=False,
                error_message=str(e),
                execution_time=execution_time,
                details={'modules_used': [name for name, status in self.module_status.items() if status.is_active]}
            )
            
            logger.error(f"❌ 스텔스 방문 실패: {url} - {e}")
            return result

class AntiBot_IntegratedTestSuite:
    """Anti-Bot 통합 테스트 스위트"""
    
    def __init__(self, 
                 output_dir: str = "test_results",
                 parallel_tests: int = 1):
        
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.parallel_tests = parallel_tests
        
        # 테스트 대상 사이트들
        self.korean_shopping_sites = [
            "https://mmm-hankook.co.kr",
            "https://www.3m.co.kr", 
            # 추가 사이트들은 실제 테스트시 활성화
            # "https://shopping.naver.com",
            # "https://www.coupang.com",
            # "https://www.gmarket.co.kr"
        ]
        
        # Bot Detection 테스트 사이트들
        self.bot_detection_sites = [
            "https://bot.sannysoft.com",
            "https://amiunique.org/fp",
            "https://httpbin.org/headers",
            "https://httpbin.org/user-agent",
            "https://whatismyipaddress.com"
        ]
        
        # 통합 시스템
        self.integrated_system: Optional[IntegratedAntiBot] = None
        
        # 테스트 결과
        self.all_results: List[TestResult] = []
        self.test_report = {}
    
    async def run_full_test_suite(self):
        """전체 테스트 스위트 실행"""
        logger.info("🧪 Anti-Bot 통합 테스트 스위트 시작")
        test_start_time = time.time()
        
        try:
            # 1. 통합 시스템 초기화
            await self._initialize_integrated_system()
            
            # 2. 기본 기능 테스트
            await self._run_basic_functionality_tests()
            
            # 3. 한국 쇼핑몰 테스트
            await self._run_korean_shopping_tests()
            
            # 4. Bot Detection 사이트 테스트
            await self._run_bot_detection_tests()
            
            # 5. 성능 벤치마크
            await self._run_performance_benchmarks()
            
            # 6. 장애 복구 테스트
            await self._run_failure_recovery_tests()
            
            # 7. 종합 리포트 생성
            test_duration = time.time() - test_start_time
            await self._generate_comprehensive_report(test_duration)
            
        except Exception as e:
            logger.error(f"❌ 테스트 스위트 실행 실패: {e}")
            raise
        finally:
            # 정리
            if self.integrated_system:
                await self._cleanup_integrated_system()
    
    async def _initialize_integrated_system(self):
        """통합 시스템 초기화"""
        logger.info("🚀 통합 시스템 초기화 중...")
        
        self.integrated_system = IntegratedAntiBot(
            enable_all_modules=True,
            test_mode=True,
            region="korea"
        )
        
        await self.integrated_system.initialize_all_modules()
        logger.success("✅ 통합 시스템 초기화 완료")
    
    async def _run_basic_functionality_tests(self):
        """기본 기능 테스트"""
        logger.info("🔧 기본 기능 테스트 실행 중...")
        
        basic_tests = [
            ("Module Integration", self._test_module_integration),
            ("Header Randomization", self._test_header_randomization),
            ("Cookie Management", self._test_cookie_management),
            ("Human Behavior", self._test_human_behavior),
            ("Network Timing", self._test_network_timing)
        ]
        
        for test_name, test_func in basic_tests:
            try:
                result = await test_func()
                result.test_name = f"Basic: {test_name}"
                self.all_results.append(result)
                
                if result.success:
                    logger.success(f"✅ {test_name} 테스트 통과")
                else:
                    logger.error(f"❌ {test_name} 테스트 실패: {result.error_message}")
                    
            except Exception as e:
                logger.error(f"❌ {test_name} 테스트 오류: {e}")
    
    async def _run_korean_shopping_tests(self):
        """한국 쇼핑몰 테스트"""
        logger.info("🛒 한국 쇼핑몰 테스트 실행 중...")
        
        for site_url in self.korean_shopping_sites:
            result = await self.integrated_system.visit_url_with_full_stealth(site_url)
            self.all_results.append(result)
            
            if result.success:
                logger.success(f"✅ 쇼핑몰 테스트 성공: {site_url}")
            else:
                logger.error(f"❌ 쇼핑몰 테스트 실패: {site_url}")
            
            # 테스트 간 지연
            await asyncio.sleep(random.uniform(3, 8))
    
    async def _run_bot_detection_tests(self):
        """Bot Detection 사이트 테스트"""
        logger.info("🕵️ Bot Detection 테스트 실행 중...")
        
        for detection_url in self.bot_detection_sites:
            result = await self.integrated_system.visit_url_with_full_stealth(detection_url)
            self.all_results.append(result)
            
            if result.success:
                logger.success(f"✅ Bot Detection 테스트 통과: {detection_url}")
            else:
                logger.error(f"❌ Bot Detection 테스트 실패: {detection_url}")
            
            await asyncio.sleep(random.uniform(2, 5))
    
    async def _test_module_integration(self) -> TestResult:
        """모듈 통합 테스트"""
        start_time = time.time()
        
        try:
            active_modules = sum(1 for status in self.integrated_system.module_status.values() 
                               if status.is_active)
            total_modules = len(self.integrated_system.module_status)
            
            if active_modules >= total_modules * 0.7:  # 70% 이상 활성화
                return TestResult(
                    test_name="Module Integration",
                    url="internal",
                    success=True,
                    execution_time=time.time() - start_time,
                    human_score=100.0,
                    details={
                        'active_modules': active_modules,
                        'total_modules': total_modules,
                        'integration_rate': active_modules / total_modules * 100
                    }
                )
            else:
                raise Exception(f"활성 모듈 비율 부족: {active_modules}/{total_modules}")
                
        except Exception as e:
            return TestResult(
                test_name="Module Integration",
                url="internal",
                success=False,
                error_message=str(e),
                execution_time=time.time() - start_time
            )
    
    async def _test_header_randomization(self) -> TestResult:
        """헤더 랜덤화 테스트"""
        start_time = time.time()
        
        try:
            if not self.integrated_system.header_randomizer:
                raise Exception("Header Randomizer가 비활성화됨")
            
            # 여러 헤더 생성해서 랜덤성 확인
            headers_list = []
            for _ in range(5):
                headers = await self.integrated_system.header_randomizer.rotate_headers()
                headers_list.append(headers.get('User-Agent', ''))
                await asyncio.sleep(0.1)
            
            unique_headers = len(set(headers_list))
            randomization_score = (unique_headers / len(headers_list)) * 100
            
            return TestResult(
                test_name="Header Randomization",
                url="internal",
                success=unique_headers >= 3,  # 5개 중 3개 이상 다름
                execution_time=time.time() - start_time,
                human_score=randomization_score,
                details={
                    'unique_headers': unique_headers,
                    'total_generated': len(headers_list),
                    'randomization_score': randomization_score
                }
            )
            
        except Exception as e:
            return TestResult(
                test_name="Header Randomization",
                url="internal",
                success=False,
                error_message=str(e),
                execution_time=time.time() - start_time
            )
    
    async def _test_cookie_management(self) -> TestResult:
        """쿠키 관리 테스트"""
        start_time = time.time()
        
        try:
            if not self.integrated_system.cookie_session_manager:
                raise Exception("Cookie Session Manager가 비활성화됨")
            
            # 테스트 쿠키 설정
            test_domain = "test.example.com"
            await self.integrated_system.cookie_session_manager.set_cookie(
                domain=test_domain,
                name="test_cookie",
                value="test_value_123",
                httpOnly=True
            )
            
            # 쿠키 조회
            retrieved_cookie = await self.integrated_system.cookie_session_manager.get_cookie(
                domain=test_domain,
                name="test_cookie"
            )
            
            if retrieved_cookie and retrieved_cookie.value == "test_value_123":
                return TestResult(
                    test_name="Cookie Management",
                    url="internal",
                    success=True,
                    execution_time=time.time() - start_time,
                    human_score=100.0,
                    details={'cookie_stored_and_retrieved': True}
                )
            else:
                raise Exception("쿠키 저장/조회 실패")
                
        except Exception as e:
            return TestResult(
                test_name="Cookie Management",
                url="internal",
                success=False,
                error_message=str(e),
                execution_time=time.time() - start_time
            )
    
    async def _test_human_behavior(self) -> TestResult:
        """인간 행동 테스트"""
        start_time = time.time()
        
        try:
            if not self.integrated_system.human_behavior:
                raise Exception("Human Behavior 모듈이 비활성화됨")
            
            # 간단한 행동 시뮬레이션 테스트
            await self.integrated_system.human_behavior.simulate_page_exploration()
            
            # 행동 리포트 확인
            report = await self.integrated_system.human_behavior.get_behavior_report()
            human_score = report.get('human_score', 0.0)
            
            return TestResult(
                test_name="Human Behavior",
                url="internal", 
                success=human_score >= 60.0,  # 60점 이상
                execution_time=time.time() - start_time,
                human_score=human_score,
                details=report
            )
            
        except Exception as e:
            return TestResult(
                test_name="Human Behavior",
                url="internal",
                success=False,
                error_message=str(e),
                execution_time=time.time() - start_time
            )
    
    async def _test_network_timing(self) -> TestResult:
        """네트워크 타이밍 테스트"""
        start_time = time.time()
        
        try:
            if not self.integrated_system.network_timing_optimizer:
                raise Exception("Network Timing Optimizer가 비활성화됨")
            
            # 여러 요청 간의 타이밍 측정
            timings = []
            test_urls = ["https://example.com/1", "https://example.com/2", "https://example.com/3"]
            
            last_time = time.time()
            for url in test_urls:
                delay = await self.integrated_system.network_timing_optimizer.calculate_request_delay(url)
                current_time = time.time()
                actual_interval = current_time - last_time
                timings.append({'expected': delay, 'actual': actual_interval})
                last_time = current_time
                await asyncio.sleep(0.1)  # 최소 지연
            
            # 타이밍 일관성 확인
            avg_timing = sum(t['expected'] for t in timings) / len(timings)
            timing_score = min(100.0, avg_timing * 20)  # 5초면 100점
            
            return TestResult(
                test_name="Network Timing",
                url="internal",
                success=avg_timing >= 0.5,  # 최소 0.5초 지연
                execution_time=time.time() - start_time,
                human_score=timing_score,
                details={
                    'average_timing': avg_timing,
                    'timing_measurements': timings
                }
            )
            
        except Exception as e:
            return TestResult(
                test_name="Network Timing",
                url="internal",
                success=False,
                error_message=str(e),
                execution_time=time.time() - start_time
            )
    
    async def _run_performance_benchmarks(self):
        """성능 벤치마크"""
        logger.info("⚡ 성능 벤치마크 실행 중...")
        
        # 각 모듈의 성능 측정
        benchmark_results = {}
        
        for module_name, status in self.integrated_system.module_status.items():
            if status.is_active:
                benchmark_results[module_name] = {
                    'initialization_time': status.initialization_time,
                    'success_rate': status.success_count / (status.success_count + status.error_count) * 100 if (status.success_count + status.error_count) > 0 else 0,
                    'error_count': status.error_count
                }
        
        self.test_report['performance_benchmarks'] = benchmark_results
        logger.success("✅ 성능 벤치마크 완료")
    
    async def _run_failure_recovery_tests(self):
        """장애 복구 테스트"""
        logger.info("🔄 장애 복구 테스트 실행 중...")
        
        # 의도적 실패 시나리오 테스트
        recovery_tests = [
            ("Network Timeout", self._test_timeout_recovery),
            ("Invalid URL", self._test_invalid_url_recovery), 
            ("Rate Limiting", self._test_rate_limit_recovery)
        ]
        
        for test_name, test_func in recovery_tests:
            try:
                result = await test_func()
                result.test_name = f"Recovery: {test_name}"
                self.all_results.append(result)
                
            except Exception as e:
                logger.error(f"복구 테스트 오류: {test_name} - {e}")
    
    async def _test_timeout_recovery(self) -> TestResult:
        """타임아웃 복구 테스트"""
        start_time = time.time()
        
        try:
            # 존재하지 않는 도메인으로 타임아웃 유발
            result = await self.integrated_system.visit_url_with_full_stealth(
                "https://nonexistent-domain-12345.com"
            )
            
            # 타임아웃 후에도 시스템이 정상 동작하는지 확인
            recovery_result = await self.integrated_system.visit_url_with_full_stealth(
                "https://httpbin.org/get"
            )
            
            return TestResult(
                test_name="Timeout Recovery",
                url="internal",
                success=recovery_result.success,
                execution_time=time.time() - start_time,
                human_score=90.0 if recovery_result.success else 0.0,
                details={'recovered_after_timeout': recovery_result.success}
            )
            
        except Exception as e:
            return TestResult(
                test_name="Timeout Recovery",
                url="internal", 
                success=False,
                error_message=str(e),
                execution_time=time.time() - start_time
            )
    
    async def _test_invalid_url_recovery(self) -> TestResult:
        """잘못된 URL 복구 테스트"""
        start_time = time.time()
        
        try:
            # 잘못된 URL로 실패 유발
            bad_result = await self.integrated_system.visit_url_with_full_stealth("invalid-url")
            
            # 정상 URL로 복구 확인
            good_result = await self.integrated_system.visit_url_with_full_stealth(
                "https://httpbin.org/status/200"
            )
            
            return TestResult(
                test_name="Invalid URL Recovery",
                url="internal",
                success=good_result.success,
                execution_time=time.time() - start_time,
                human_score=85.0 if good_result.success else 0.0,
                details={'recovered_after_invalid_url': good_result.success}
            )
            
        except Exception as e:
            return TestResult(
                test_name="Invalid URL Recovery", 
                url="internal",
                success=False,
                error_message=str(e),
                execution_time=time.time() - start_time
            )
    
    async def _test_rate_limit_recovery(self) -> TestResult:
        """Rate Limiting 복구 테스트"""
        start_time = time.time()
        
        try:
            # Rate Limiting 시뮬레이션 (연속 요청)
            for i in range(3):
                await self.integrated_system.visit_url_with_full_stealth(
                    f"https://httpbin.org/delay/{i}"
                )
                # 매우 짧은 간격으로 요청
                await asyncio.sleep(0.1)
            
            # Rate Limiting 감지 후 복구 확인
            if self.integrated_system.network_timing_optimizer:
                self.integrated_system.network_timing_optimizer.detected_rate_limiting = True
            
            # 다음 요청이 더 긴 지연을 가지는지 확인
            recovery_delay = await self.integrated_system.network_timing_optimizer.calculate_request_delay(
                "https://httpbin.org/get"
            )
            
            return TestResult(
                test_name="Rate Limit Recovery",
                url="internal",
                success=recovery_delay >= 10.0,  # 10초 이상 지연
                execution_time=time.time() - start_time,
                human_score=100.0 if recovery_delay >= 10.0 else 50.0,
                details={'recovery_delay': recovery_delay}
            )
            
        except Exception as e:
            return TestResult(
                test_name="Rate Limit Recovery",
                url="internal",
                success=False,
                error_message=str(e),
                execution_time=time.time() - start_time
            )
    
    async def _generate_comprehensive_report(self, test_duration: float):
        """종합 테스트 리포트 생성"""
        logger.info("📊 종합 리포트 생성 중...")
        
        # 성공률 계산
        successful_tests = sum(1 for result in self.all_results if result.success)
        total_tests = len(self.all_results)
        overall_success_rate = (successful_tests / total_tests * 100) if total_tests > 0 else 0
        
        # 평균 인간다움 점수
        human_scores = [r.human_score for r in self.all_results if r.human_score > 0]
        avg_human_score = sum(human_scores) / len(human_scores) if human_scores else 0
        
        # 카테고리별 결과
        categories = {}
        for result in self.all_results:
            category = result.test_name.split(':')[0] if ':' in result.test_name else 'General'
            if category not in categories:
                categories[category] = {'success': 0, 'total': 0, 'results': []}
            
            categories[category]['total'] += 1
            if result.success:
                categories[category]['success'] += 1
            categories[category]['results'].append(result)
        
        # 모듈 상태 요약
        module_summary = {}
        for name, status in self.integrated_system.module_status.items():
            module_summary[name] = {
                'active': status.is_active,
                'success_rate': (status.success_count / (status.success_count + status.error_count) * 100) 
                               if (status.success_count + status.error_count) > 0 else 0,
                'total_operations': status.success_count + status.error_count,
                'initialization_time': status.initialization_time
            }
        
        # 종합 리포트
        comprehensive_report = {
            'test_summary': {
                'total_tests': total_tests,
                'successful_tests': successful_tests,
                'success_rate': overall_success_rate,
                'average_human_score': avg_human_score,
                'test_duration': test_duration
            },
            'category_results': {
                category: {
                    'success_rate': data['success'] / data['total'] * 100,
                    'successful': data['success'],
                    'total': data['total']
                }
                for category, data in categories.items()
            },
            'module_status': module_summary,
            'performance_benchmarks': self.test_report.get('performance_benchmarks', {}),
            'detailed_results': [
                {
                    'test_name': r.test_name,
                    'url': r.url,
                    'success': r.success,
                    'execution_time': r.execution_time,
                    'human_score': r.human_score,
                    'error_message': r.error_message,
                    'timestamp': r.timestamp.isoformat()
                }
                for r in self.all_results
            ],
            'recommendations': self._generate_recommendations(overall_success_rate, avg_human_score),
            'generated_at': datetime.now().isoformat()
        }
        
        # JSON 파일로 저장
        report_file = self.output_dir / f"antibot_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(comprehensive_report, f, indent=2, ensure_ascii=False)
        
        # 콘솔 출력
        logger.info("=" * 80)
        logger.info("🧪 Anti-Bot 통합 테스트 최종 결과")
        logger.info("=" * 80)
        logger.info(f"📊 전체 성공률: {overall_success_rate:.1f}% ({successful_tests}/{total_tests})")
        logger.info(f"🤖 평균 인간다움 점수: {avg_human_score:.1f}/100")
        logger.info(f"⏱️ 테스트 소요시간: {test_duration:.1f}초")
        logger.info(f"📁 상세 리포트: {report_file}")
        
        # 카테고리별 결과
        for category, data in comprehensive_report['category_results'].items():
            logger.info(f"  📂 {category}: {data['success_rate']:.1f}% ({data['successful']}/{data['total']})")
        
        # 모듈 상태
        logger.info("\n🔧 모듈 상태:")
        for module, status in module_summary.items():
            status_icon = "✅" if status['active'] else "❌"
            logger.info(f"  {status_icon} {module}: {status['success_rate']:.1f}% 성공률")
        
        logger.info("=" * 80)
        
        # 추천사항 출력
        if comprehensive_report['recommendations']:
            logger.info("💡 개선 추천사항:")
            for rec in comprehensive_report['recommendations']:
                logger.info(f"  • {rec}")
    
    def _generate_recommendations(self, success_rate: float, human_score: float) -> List[str]:
        """개선 추천사항 생성"""
        recommendations = []
        
        if success_rate < 80:
            recommendations.append("전체 성공률이 80% 미만입니다. 실패한 모듈들을 점검하세요.")
        
        if human_score < 70:
            recommendations.append("인간다움 점수가 낮습니다. Human Behavior 모듈을 조정하세요.")
        
        # 비활성 모듈 확인
        inactive_modules = [
            name for name, status in self.integrated_system.module_status.items() 
            if not status.is_active
        ]
        
        if inactive_modules:
            recommendations.append(f"비활성 모듈들을 확인하세요: {', '.join(inactive_modules)}")
        
        # 오류가 많은 모듈 확인
        error_prone_modules = [
            name for name, status in self.integrated_system.module_status.items()
            if status.error_count > status.success_count
        ]
        
        if error_prone_modules:
            recommendations.append(f"오류 빈발 모듈들을 점검하세요: {', '.join(error_prone_modules)}")
        
        if not recommendations:
            recommendations.append("모든 시스템이 정상적으로 작동하고 있습니다! 🎉")
        
        return recommendations
    
    async def _cleanup_integrated_system(self):
        """통합 시스템 정리"""
        logger.info("🧹 통합 시스템 정리 중...")
        
        try:
            if self.integrated_system:
                # 각 모듈별 정리
                if self.integrated_system.stealth_browser:
                    await self.integrated_system.stealth_browser.close()
                
                if self.integrated_system.proxy_manager:
                    await self.integrated_system.proxy_manager.close()
                
                if self.integrated_system.header_randomizer:
                    await self.integrated_system.header_randomizer.close()
                
                if self.integrated_system.cookie_session_manager:
                    await self.integrated_system.cookie_session_manager.close()
                
                if self.integrated_system.chrome_debug_manager:
                    await self.integrated_system.chrome_debug_manager.close()
            
            logger.success("✅ 시스템 정리 완료")
            
        except Exception as e:
            logger.error(f"시스템 정리 중 오류: {e}")

# 편의 함수들
async def run_integrated_antibot_test():
    """통합 Anti-Bot 테스트 실행"""
    test_suite = AntiBot_IntegratedTestSuite(
        output_dir="antibot_test_results",
        parallel_tests=1
    )
    
    await test_suite.run_full_test_suite()

if __name__ == "__main__":
    # 통합 테스트 실행
    asyncio.run(run_integrated_antibot_test())