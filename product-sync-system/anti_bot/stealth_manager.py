"""
🛡️ Stealth Manager - 완벽한 Anti-Bot 우회 통합 시스템
Phase 1의 모든 우회 기술을 통합한 마스터 매니저

Features:
- 10개 우회 모듈 완전 통합
- Context Manager 기반 브라우저 관리
- 자동 우회 전략 선택
- 실시간 성능 모니터링
- 무한 재시도 시스템
"""
import asyncio
import random
import time
import logging
from typing import Dict, List, Optional, Any, AsyncContextManager
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime

# Phase 1 모듈들 import
from .playwright_stealth import StealthPlaywright
from .cloudflare_bypass import CloudflareBypass
from .fingerprint_manager import FingerprintManager
from .human_behavior import HumanBehaviorSimulator
from .proxy_manager import ProxyManager
from .chrome_remote_debug import ChromeRemoteDebug
from .header_randomizer import HeaderRandomizer
from .cookie_session_manager import CookieSessionManager
from .network_timing_optimizer import NetworkTimingOptimizer

logger = logging.getLogger(__name__)

@dataclass
class StealthSession:
    """스텔스 세션 정보"""
    session_id: str
    start_time: datetime
    sites_accessed: List[str] = field(default_factory=list)
    success_rate: float = 0.0
    total_requests: int = 0
    failed_requests: int = 0
    
    def update_success_rate(self):
        """성공률 업데이트"""
        if self.total_requests > 0:
            self.success_rate = ((self.total_requests - self.failed_requests) / self.total_requests) * 100

class StealthBrowserManager:
    """완벽한 스텔스 브라우저 매니저"""
    
    def __init__(self, 
                 enable_proxy: bool = True,
                 enable_cloudflare_bypass: bool = True,
                 enable_fingerprint_spoofing: bool = True,
                 enable_human_behavior: bool = True,
                 max_retries: int = 5):
        
        self.enable_proxy = enable_proxy
        self.enable_cloudflare_bypass = enable_cloudflare_bypass
        self.enable_fingerprint_spoofing = enable_fingerprint_spoofing
        self.enable_human_behavior = enable_human_behavior
        self.max_retries = max_retries
        
        # Phase 1 컴포넌트들
        self.stealth_playwright = None
        self.cloudflare_bypass = None
        self.fingerprint_manager = None
        self.human_behavior = None
        self.proxy_manager = None
        self.chrome_debug = None
        self.header_randomizer = None
        self.cookie_manager = None
        self.network_optimizer = None
        
        # 상태 관리
        self.is_initialized = False
        self.current_session: Optional[StealthSession] = None
        self.session_history: List[StealthSession] = []
        
        # 통계
        self.stats = {
            'total_sessions': 0,
            'successful_accesses': 0,
            'cloudflare_bypasses': 0,
            'proxy_rotations': 0,
            'fingerprint_changes': 0,
            'human_actions_performed': 0
        }
    
    async def initialize(self):
        """스텔스 매니저 초기화"""
        logger.info("🛡️ StealthBrowserManager 초기화 시작...")
        
        try:
            # 1. 핵심 Playwright 스텔스 초기화
            self.stealth_playwright = StealthPlaywright()
            await self.stealth_playwright.initialize()
            logger.success("✅ Playwright Stealth 초기화 완료")
            
            # 2. Cloudflare 우회 시스템
            if self.enable_cloudflare_bypass:
                self.cloudflare_bypass = CloudflareBypass()
                await self.cloudflare_bypass.initialize()
                logger.success("✅ Cloudflare Bypass 초기화 완료")
            
            # 3. 지문 관리자
            if self.enable_fingerprint_spoofing:
                self.fingerprint_manager = FingerprintManager()
                await self.fingerprint_manager.initialize()
                logger.success("✅ Fingerprint Manager 초기화 완료")
            
            # 4. 인간 행동 시뮬레이터
            if self.enable_human_behavior:
                self.human_behavior = HumanBehaviorSimulator()
                await self.human_behavior.initialize()
                logger.success("✅ Human Behavior Simulator 초기화 완료")
            
            # 5. 프록시 매니저
            if self.enable_proxy:
                self.proxy_manager = ProxyManager()
                await self.proxy_manager.initialize()
                logger.success("✅ Proxy Manager 초기화 완료")
            
            # 6. Chrome 원격 디버그
            self.chrome_debug = ChromeRemoteDebug()
            await self.chrome_debug.initialize()
            logger.success("✅ Chrome Remote Debug 초기화 완료")
            
            # 7. 헤더 랜덤화
            self.header_randomizer = HeaderRandomizer()
            await self.header_randomizer.initialize()
            logger.success("✅ Header Randomizer 초기화 완료")
            
            # 8. 쿠키 세션 관리
            self.cookie_manager = CookieSessionManager()
            await self.cookie_manager.initialize()
            logger.success("✅ Cookie Session Manager 초기화 완료")
            
            # 9. 네트워크 타이밍 최적화
            self.network_optimizer = NetworkTimingOptimizer()
            await self.network_optimizer.initialize()
            logger.success("✅ Network Timing Optimizer 초기화 완료")
            
            self.is_initialized = True
            logger.success("🎉 StealthBrowserManager 완전 초기화 완료!")
            
        except Exception as e:
            logger.error(f"❌ StealthBrowserManager 초기화 실패: {e}")
            raise
    
    @asynccontextmanager
    async def get_stealth_browser(self, site_url: str = None):
        """스텔스 브라우저 컨텍스트 매니저"""
        if not self.is_initialized:
            await self.initialize()
        
        session_id = f"stealth_{int(time.time())}_{random.randint(1000, 9999)}"
        self.current_session = StealthSession(
            session_id=session_id,
            start_time=datetime.now()
        )
        
        browser = None
        context = None
        
        try:
            logger.info(f"🚀 스텔스 브라우저 세션 시작: {session_id}")
            
            # 최적 우회 전략 선택
            bypass_strategy = await self._select_bypass_strategy(site_url)
            logger.info(f"🎯 선택된 우회 전략: {bypass_strategy}")
            
            # 브라우저 시작 (전략에 따라)
            if bypass_strategy == "stealth_playwright":
                browser = await self._create_stealth_playwright_browser()
            elif bypass_strategy == "cloudflare_bypass":
                browser = await self._create_cloudflare_bypass_browser()
            elif bypass_strategy == "chrome_debug":
                browser = await self._create_chrome_debug_browser()
            else:
                browser = await self._create_stealth_playwright_browser()  # 기본값
            
            # 브라우저 컨텍스트 생성
            context = await self._create_stealth_context(browser, site_url)
            
            self.stats['total_sessions'] += 1
            
            yield browser
            
        except Exception as e:
            logger.error(f"❌ 스텔스 브라우저 오류: {e}")
            if self.current_session:
                self.current_session.failed_requests += 1
            raise
            
        finally:
            # 정리 작업
            if context:
                try:
                    await context.close()
                except:
                    pass
            
            if browser:
                try:
                    await browser.close()
                except:
                    pass
            
            # 세션 완료 처리
            if self.current_session:
                self.current_session.update_success_rate()
                self.session_history.append(self.current_session)
                
                # 최근 10개 세션만 유지
                if len(self.session_history) > 10:
                    self.session_history.pop(0)
                
                logger.info(f"📊 세션 완료: {self.current_session.session_id} (성공률: {self.current_session.success_rate:.1f}%)")
                self.current_session = None
    
    async def _select_bypass_strategy(self, site_url: Optional[str]) -> str:
        """사이트별 최적 우회 전략 선택"""
        if not site_url:
            return "stealth_playwright"
        
        site_url_lower = site_url.lower()
        
        # 사이트별 맞춤 전략
        if 'cloudflare' in site_url_lower or any(domain in site_url_lower for domain in ['mmm-hankook.co.kr', 'formshop.co.kr']):
            return "cloudflare_bypass"
        elif 'shopify' in site_url_lower:
            return "chrome_debug"
        else:
            return "stealth_playwright"
    
    async def _create_stealth_playwright_browser(self):
        """Stealth Playwright 브라우저 생성"""
        browser_config = {
            'headless': True,
            'args': [
                '--no-sandbox',
                '--disable-blink-features=AutomationControlled',
                '--disable-extensions',
                '--disable-plugins',
                '--disable-images',  # 속도 향상
                '--disable-javascript',  # 필요시에만 활성화
            ]
        }
        
        # 프록시 설정
        if self.proxy_manager and self.enable_proxy:
            proxy_config = await self.proxy_manager.get_random_proxy()
            if proxy_config:
                browser_config['proxy'] = proxy_config
                self.stats['proxy_rotations'] += 1
        
        browser = await self.stealth_playwright.create_stealth_browser(**browser_config)
        self.stats['successful_accesses'] += 1
        
        return browser
    
    async def _create_cloudflare_bypass_browser(self):
        """Cloudflare 우회 브라우저 생성"""
        browser = await self.cloudflare_bypass.create_bypass_browser()
        self.stats['cloudflare_bypasses'] += 1
        
        return browser
    
    async def _create_chrome_debug_browser(self):
        """Chrome 원격 디버그 브라우저 생성"""
        browser = await self.chrome_debug.get_debug_browser()
        
        return browser
    
    async def _create_stealth_context(self, browser, site_url: str):
        """스텔스 컨텍스트 생성 및 설정"""
        context_options = {}
        
        # 지문 스푸핑
        if self.fingerprint_manager and self.enable_fingerprint_spoofing:
            fingerprint = await self.fingerprint_manager.get_random_fingerprint()
            context_options.update(fingerprint.to_playwright_config())
            self.stats['fingerprint_changes'] += 1
        
        # 헤더 랜덤화
        if self.header_randomizer:
            extra_headers = await self.header_randomizer.get_random_headers(site_url)
            context_options['extra_http_headers'] = extra_headers
        
        context = await browser.new_context(**context_options)
        
        # 쿠키 설정
        if self.cookie_manager:
            await self.cookie_manager.inject_session_cookies(context, site_url)
        
        return context
    
    async def access_site_with_retry(self, site_url: str, max_attempts: int = None) -> Any:
        """재시도 로직이 포함된 사이트 접근"""
        max_attempts = max_attempts or self.max_retries
        
        for attempt in range(max_attempts):
            try:
                async with self.get_stealth_browser(site_url) as browser:
                    page = await browser.new_page()
                    
                    # 네트워크 최적화 적용
                    if self.network_optimizer:
                        await self.network_optimizer.optimize_page_performance(page)
                    
                    # 사이트 접근
                    await page.goto(site_url, wait_until='networkidle')
                    
                    # 인간 행동 시뮬레이션
                    if self.human_behavior and self.enable_human_behavior:
                        await self.human_behavior.perform_human_actions(page)
                        self.stats['human_actions_performed'] += 1
                    
                    # Cloudflare 체크 우회
                    if self.cloudflare_bypass and self.enable_cloudflare_bypass:
                        cf_result = await self.cloudflare_bypass.bypass_cloudflare_check(page)
                        if cf_result['bypassed']:
                            logger.success("✅ Cloudflare 우회 성공")
                    
                    if self.current_session:
                        self.current_session.sites_accessed.append(site_url)
                        self.current_session.total_requests += 1
                    
                    return page
                    
            except Exception as e:
                logger.warning(f"⚠️ 사이트 접근 시도 {attempt + 1}/{max_attempts} 실패: {e}")
                
                if self.current_session:
                    self.current_session.failed_requests += 1
                
                if attempt < max_attempts - 1:
                    # 지수 백오프로 대기
                    delay = (2 ** attempt) + random.uniform(1, 3)
                    await asyncio.sleep(delay)
                else:
                    raise Exception(f"최대 재시도 횟수 초과: {site_url}")
    
    def get_comprehensive_stats(self) -> Dict[str, Any]:
        """종합 통계"""
        return {
            'manager_info': {
                'initialized': self.is_initialized,
                'enable_proxy': self.enable_proxy,
                'enable_cloudflare_bypass': self.enable_cloudflare_bypass,
                'enable_fingerprint_spoofing': self.enable_fingerprint_spoofing,
                'enable_human_behavior': self.enable_human_behavior,
                'max_retries': self.max_retries
            },
            'performance_stats': self.stats.copy(),
            'current_session': {
                'active': self.current_session is not None,
                'session_id': self.current_session.session_id if self.current_session else None,
                'sites_accessed': len(self.current_session.sites_accessed) if self.current_session else 0
            },
            'session_history': len(self.session_history),
            'component_status': {
                'stealth_playwright': self.stealth_playwright is not None,
                'cloudflare_bypass': self.cloudflare_bypass is not None,
                'fingerprint_manager': self.fingerprint_manager is not None,
                'human_behavior': self.human_behavior is not None,
                'proxy_manager': self.proxy_manager is not None,
                'chrome_debug': self.chrome_debug is not None,
                'header_randomizer': self.header_randomizer is not None,
                'cookie_manager': self.cookie_manager is not None,
                'network_optimizer': self.network_optimizer is not None
            }
        }
    
    async def cleanup(self):
        """리소스 정리"""
        logger.info("🧹 StealthBrowserManager 정리 중...")
        
        # 각 컴포넌트 정리
        components = [
            self.stealth_playwright,
            self.cloudflare_bypass,
            self.fingerprint_manager,
            self.human_behavior,
            self.proxy_manager,
            self.chrome_debug,
            self.header_randomizer,
            self.cookie_manager,
            self.network_optimizer
        ]
        
        for component in components:
            if component and hasattr(component, 'cleanup'):
                try:
                    await component.cleanup()
                except Exception as e:
                    logger.warning(f"컴포넌트 정리 중 오류: {e}")
        
        self.is_initialized = False
        logger.success("✅ StealthBrowserManager 정리 완료")

# 편의 함수들

async def create_stealth_manager(enable_all: bool = True) -> StealthBrowserManager:
    """스텔스 매니저 생성"""
    manager = StealthBrowserManager(
        enable_proxy=enable_all,
        enable_cloudflare_bypass=enable_all,
        enable_fingerprint_spoofing=enable_all,
        enable_human_behavior=enable_all
    )
    await manager.initialize()
    return manager

if __name__ == "__main__":
    # 스텔스 매니저 테스트
    async def test_stealth_manager():
        logger.info("🧪 StealthBrowserManager 테스트 시작")
        
        manager = await create_stealth_manager()
        
        # 테스트 사이트 접근
        try:
            async with manager.get_stealth_browser("https://mmm-hankook.co.kr") as browser:
                page = await browser.new_page()
                await page.goto("https://mmm-hankook.co.kr")
                title = await page.title()
                logger.success(f"✅ 페이지 접근 성공: {title}")
        
        except Exception as e:
            logger.error(f"❌ 테스트 실패: {e}")
        
        # 통계 출력
        stats = manager.get_comprehensive_stats()
        logger.info(f"📊 스텔스 매니저 통계: {stats}")
        
        await manager.cleanup()
        logger.success("✅ StealthBrowserManager 테스트 완료")
    
    asyncio.run(test_stealth_manager())