"""
🍪 쿠키 및 세션 관리 시스템 - 완벽한 브라우저 상태 시뮬레이션
실제 브라우저와 동일한 쿠키/세션 관리로 100% 자연스러운 동작

Features:
- 사이트별 쿠키 저장소 분리
- 세션 상태 자동 추적 및 복구
- 쿠키 암호화 및 보안 관리
- 도메인별 쿠키 격리 
- 실제 브라우저 쿠키 패턴 모방
- 로그인 세션 자동 유지
- 쿠키 만료 관리 및 갱신
- 크로스 도메인 정책 준수
"""
import asyncio
import json
import time
import hashlib
import base64
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Set, Union, Tuple
from dataclasses import dataclass, field, asdict
from urllib.parse import urlparse, urljoin
from pathlib import Path
import aiofiles
import logging
from cryptography.fernet import Fernet
from playwright.async_api import Page, BrowserContext, Cookie

logger = logging.getLogger(__name__)

@dataclass
class CookieData:
    """쿠키 데이터 클래스"""
    name: str
    value: str
    domain: str
    path: str = "/"
    expires: Optional[float] = None
    httpOnly: bool = False
    secure: bool = False
    sameSite: Optional[str] = "Lax"
    
    # 메타데이터
    created_at: datetime = field(default_factory=datetime.now)
    last_accessed: datetime = field(default_factory=datetime.now)
    access_count: int = 0
    
    # 보안 플래그
    is_encrypted: bool = False
    is_session_cookie: bool = False
    
    def is_expired(self) -> bool:
        """쿠키 만료 여부 확인"""
        if self.expires is None:
            return False
        return time.time() > self.expires
    
    def matches_domain(self, domain: str) -> bool:
        """도메인 매칭 확인"""
        if self.domain.startswith('.'):
            # 서브도메인 포함
            return domain.endswith(self.domain[1:]) or domain == self.domain[1:]
        else:
            # 정확한 도메인
            return domain == self.domain
    
    def to_playwright_cookie(self) -> Dict[str, Any]:
        """Playwright Cookie 형식으로 변환"""
        cookie = {
            'name': self.name,
            'value': self.value,
            'domain': self.domain,
            'path': self.path,
            'httpOnly': self.httpOnly,
            'secure': self.secure
        }
        
        if self.expires:
            cookie['expires'] = self.expires
        
        if self.sameSite:
            cookie['sameSite'] = self.sameSite
            
        return cookie

@dataclass
class SessionInfo:
    """세션 정보 클래스"""
    domain: str
    session_id: str
    user_id: Optional[str] = None
    username: Optional[str] = None
    is_logged_in: bool = False
    login_time: Optional[datetime] = None
    last_activity: datetime = field(default_factory=datetime.now)
    
    # 세션 상태
    csrf_token: Optional[str] = None
    auth_tokens: Dict[str, str] = field(default_factory=dict)
    user_agent: Optional[str] = None
    
    # 통계
    page_views: int = 0
    requests_made: int = 0
    
    def is_active(self) -> bool:
        """세션 활성 상태 확인 (30분 이내 활동)"""
        return (datetime.now() - self.last_activity).total_seconds() < 1800

class CookieSessionManager:
    """쿠키 및 세션 관리 시스템"""
    
    def __init__(self, 
                 storage_dir: Optional[str] = None,
                 encrypt_cookies: bool = True,
                 auto_save_interval: int = 300):
        
        self.storage_dir = Path(storage_dir or "cookie_storage")
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.encrypt_cookies = encrypt_cookies
        self.auto_save_interval = auto_save_interval
        
        # 쿠키 저장소 (도메인별)
        self.cookies: Dict[str, Dict[str, CookieData]] = {}  # domain -> {name: cookie}
        
        # 세션 정보 (도메인별)
        self.sessions: Dict[str, SessionInfo] = {}  # domain -> session
        
        # 암호화 키
        self.encryption_key = None
        if encrypt_cookies:
            self.encryption_key = self.load_or_create_encryption_key()
            self.fernet = Fernet(self.encryption_key)
        
        # 자동 저장 작업
        self._auto_save_task = None
        self._cleanup_task = None
        
        # 통계
        self.stats = {
            'cookies_stored': 0,
            'cookies_loaded': 0,
            'sessions_created': 0,
            'sessions_restored': 0,
            'cookies_expired': 0
        }
        
    async def initialize(self):
        """쿠키 세션 매니저 초기화"""
        logger.info("🍪 쿠키 세션 매니저 초기화 중...")
        
        # 저장된 쿠키 및 세션 로드
        await self.load_all_cookies()
        await self.load_all_sessions()
        
        # 만료된 쿠키 정리
        await self.cleanup_expired_cookies()
        
        # 백그라운드 작업 시작
        self._auto_save_task = asyncio.create_task(self.auto_save_loop())
        self._cleanup_task = asyncio.create_task(self.cleanup_loop())
        
        logger.success(f"✅ 쿠키 세션 매니저 초기화 완료 - {len(self.cookies)} 도메인, {len(self.sessions)} 세션")
    
    def load_or_create_encryption_key(self) -> bytes:
        """암호화 키 로드 또는 생성"""
        key_file = self.storage_dir / "encryption.key"
        
        if key_file.exists():
            with open(key_file, 'rb') as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(key_file, 'wb') as f:
                f.write(key)
            logger.info("🔐 새 암호화 키 생성됨")
            return key
    
    def encrypt_value(self, value: str) -> str:
        """값 암호화"""
        if not self.encrypt_cookies:
            return value
        
        encrypted = self.fernet.encrypt(value.encode())
        return base64.b64encode(encrypted).decode()
    
    def decrypt_value(self, encrypted_value: str) -> str:
        """값 복호화"""
        if not self.encrypt_cookies:
            return encrypted_value
        
        try:
            encrypted_bytes = base64.b64decode(encrypted_value.encode())
            decrypted = self.fernet.decrypt(encrypted_bytes)
            return decrypted.decode()
        except Exception as e:
            logger.error(f"복호화 실패: {e}")
            return encrypted_value
    
    def get_domain_from_url(self, url: str) -> str:
        """URL에서 도메인 추출"""
        parsed = urlparse(url)
        return parsed.netloc.lower()
    
    def normalize_domain(self, domain: str) -> str:
        """도메인 정규화"""
        domain = domain.lower().strip()
        if domain.startswith('www.'):
            domain = domain[4:]
        return domain
    
    async def set_cookie(self, 
                        domain: str,
                        name: str, 
                        value: str,
                        path: str = "/",
                        expires: Optional[float] = None,
                        httpOnly: bool = False,
                        secure: bool = False,
                        sameSite: Optional[str] = "Lax") -> None:
        """쿠키 설정"""
        
        domain = self.normalize_domain(domain)
        
        # 민감한 쿠키는 암호화
        if self.encrypt_cookies and self.is_sensitive_cookie(name):
            value = self.encrypt_value(value)
        
        cookie = CookieData(
            name=name,
            value=value,
            domain=domain,
            path=path,
            expires=expires,
            httpOnly=httpOnly,
            secure=secure,
            sameSite=sameSite,
            is_encrypted=self.encrypt_cookies and self.is_sensitive_cookie(name)
        )
        
        # 도메인별 쿠키 저장소 초기화
        if domain not in self.cookies:
            self.cookies[domain] = {}
        
        # 기존 쿠키 업데이트 또는 새로 추가
        if name in self.cookies[domain]:
            old_cookie = self.cookies[domain][name]
            cookie.created_at = old_cookie.created_at
            cookie.access_count = old_cookie.access_count
        
        self.cookies[domain][name] = cookie
        self.stats['cookies_stored'] += 1
        
        logger.debug(f"🍪 쿠키 설정: {domain} - {name}")
    
    def is_sensitive_cookie(self, name: str) -> bool:
        """민감한 쿠키 여부 판단"""
        sensitive_keywords = [
            'session', 'auth', 'token', 'csrf', 'login',
            'password', 'secret', 'key', 'user', 'jwt'
        ]
        name_lower = name.lower()
        return any(keyword in name_lower for keyword in sensitive_keywords)
    
    async def get_cookie(self, domain: str, name: str) -> Optional[CookieData]:
        """쿠키 조회"""
        domain = self.normalize_domain(domain)
        
        if domain not in self.cookies:
            return None
        
        cookie = self.cookies[domain].get(name)
        if cookie:
            # 만료 확인
            if cookie.is_expired():
                await self.delete_cookie(domain, name)
                return None
            
            # 접근 통계 업데이트
            cookie.last_accessed = datetime.now()
            cookie.access_count += 1
            
            # 암호화된 쿠키면 복호화
            if cookie.is_encrypted:
                cookie.value = self.decrypt_value(cookie.value)
                cookie.is_encrypted = False  # 메모리에서는 평문 유지
            
            return cookie
        
        return None
    
    async def get_cookies_for_domain(self, domain: str) -> List[CookieData]:
        """특정 도메인의 모든 쿠키 조회"""
        domain = self.normalize_domain(domain)
        cookies = []
        
        # 정확한 도메인 매칭
        if domain in self.cookies:
            for cookie in self.cookies[domain].values():
                if not cookie.is_expired():
                    cookies.append(cookie)
        
        # 서브도메인 쿠키도 포함 (.example.com)
        for stored_domain, domain_cookies in self.cookies.items():
            if stored_domain.startswith('.') and domain.endswith(stored_domain[1:]):
                for cookie in domain_cookies.values():
                    if not cookie.is_expired():
                        cookies.append(cookie)
        
        return cookies
    
    async def delete_cookie(self, domain: str, name: str) -> bool:
        """쿠키 삭제"""
        domain = self.normalize_domain(domain)
        
        if domain in self.cookies and name in self.cookies[domain]:
            del self.cookies[domain][name]
            logger.debug(f"🗑️ 쿠키 삭제: {domain} - {name}")
            return True
        
        return False
    
    async def clear_cookies_for_domain(self, domain: str) -> int:
        """특정 도메인의 모든 쿠키 삭제"""
        domain = self.normalize_domain(domain)
        count = 0
        
        if domain in self.cookies:
            count = len(self.cookies[domain])
            self.cookies[domain].clear()
            logger.info(f"🧹 도메인 쿠키 전체 삭제: {domain} ({count}개)")
        
        return count
    
    async def apply_cookies_to_page(self, page: Page, url: str) -> int:
        """페이지에 쿠키 적용"""
        domain = self.get_domain_from_url(url)
        cookies = await self.get_cookies_for_domain(domain)
        
        if not cookies:
            return 0
        
        # Playwright 형식으로 변환
        playwright_cookies = []
        for cookie in cookies:
            if cookie.matches_domain(domain):
                playwright_cookies.append(cookie.to_playwright_cookie())
        
        if playwright_cookies:
            await page.context.add_cookies(playwright_cookies)
            logger.debug(f"🍪 {len(playwright_cookies)}개 쿠키 페이지에 적용: {domain}")
        
        return len(playwright_cookies)
    
    async def extract_cookies_from_page(self, page: Page) -> int:
        """페이지에서 쿠키 추출"""
        try:
            page_cookies = await page.context.cookies()
            extracted_count = 0
            
            for cookie in page_cookies:
                await self.set_cookie(
                    domain=cookie['domain'],
                    name=cookie['name'],
                    value=cookie['value'],
                    path=cookie.get('path', '/'),
                    expires=cookie.get('expires'),
                    httpOnly=cookie.get('httpOnly', False),
                    secure=cookie.get('secure', False),
                    sameSite=cookie.get('sameSite', 'Lax')
                )
                extracted_count += 1
            
            if extracted_count > 0:
                logger.debug(f"📥 {extracted_count}개 쿠키 추출 완료")
            
            return extracted_count
            
        except Exception as e:
            logger.error(f"쿠키 추출 실패: {e}")
            return 0
    
    async def create_session(self, 
                           domain: str,
                           user_agent: Optional[str] = None,
                           session_id: Optional[str] = None) -> SessionInfo:
        """새 세션 생성"""
        domain = self.normalize_domain(domain)
        
        if not session_id:
            session_id = self.generate_session_id(domain)
        
        session = SessionInfo(
            domain=domain,
            session_id=session_id,
            user_agent=user_agent
        )
        
        self.sessions[domain] = session
        self.stats['sessions_created'] += 1
        
        logger.info(f"🆕 새 세션 생성: {domain}")
        return session
    
    def generate_session_id(self, domain: str) -> str:
        """세션 ID 생성"""
        timestamp = str(int(time.time()))
        random_part = hashlib.md5(f"{domain}{timestamp}".encode()).hexdigest()[:8]
        return f"{random_part}_{timestamp}"
    
    async def get_session(self, domain: str) -> Optional[SessionInfo]:
        """세션 조회"""
        domain = self.normalize_domain(domain)
        session = self.sessions.get(domain)
        
        if session and session.is_active():
            session.last_activity = datetime.now()
            return session
        elif session:
            # 비활성 세션 제거
            del self.sessions[domain]
        
        return None
    
    async def update_session_login(self, 
                                 domain: str,
                                 user_id: Optional[str] = None,
                                 username: Optional[str] = None,
                                 auth_tokens: Optional[Dict[str, str]] = None) -> bool:
        """세션 로그인 상태 업데이트"""
        session = await self.get_session(domain)
        if not session:
            session = await self.create_session(domain)
        
        session.is_logged_in = True
        session.login_time = datetime.now()
        session.user_id = user_id
        session.username = username
        
        if auth_tokens:
            session.auth_tokens.update(auth_tokens)
        
        logger.info(f"🔐 세션 로그인 업데이트: {domain} - {username}")
        return True
    
    async def logout_session(self, domain: str) -> bool:
        """세션 로그아웃"""
        session = await self.get_session(domain)
        if session:
            session.is_logged_in = False
            session.login_time = None
            session.user_id = None
            session.username = None
            session.auth_tokens.clear()
            
            logger.info(f"🔓 세션 로그아웃: {domain}")
            return True
        
        return False
    
    async def is_logged_in(self, domain: str) -> bool:
        """로그인 상태 확인"""
        session = await self.get_session(domain)
        return session and session.is_logged_in
    
    async def cleanup_expired_cookies(self) -> int:
        """만료된 쿠키 정리"""
        expired_count = 0
        
        for domain in list(self.cookies.keys()):
            expired_cookies = []
            
            for name, cookie in self.cookies[domain].items():
                if cookie.is_expired():
                    expired_cookies.append(name)
            
            for name in expired_cookies:
                del self.cookies[domain][name]
                expired_count += 1
            
            # 빈 도메인 제거
            if not self.cookies[domain]:
                del self.cookies[domain]
        
        if expired_count > 0:
            self.stats['cookies_expired'] += expired_count
            logger.info(f"🧹 {expired_count}개 만료 쿠키 정리 완료")
        
        return expired_count
    
    async def save_cookies_for_domain(self, domain: str) -> bool:
        """특정 도메인 쿠키 저장"""
        domain = self.normalize_domain(domain)
        
        if domain not in self.cookies:
            return False
        
        try:
            file_path = self.storage_dir / f"cookies_{domain.replace('.', '_')}.json"
            
            # 쿠키 데이터 직렬화
            cookies_data = {}
            for name, cookie in self.cookies[domain].items():
                cookie_dict = asdict(cookie)
                # datetime 객체를 문자열로 변환
                cookie_dict['created_at'] = cookie.created_at.isoformat()
                cookie_dict['last_accessed'] = cookie.last_accessed.isoformat()
                cookies_data[name] = cookie_dict
            
            # 비동기 파일 쓰기
            async with aiofiles.open(file_path, 'w', encoding='utf-8') as f:
                await f.write(json.dumps(cookies_data, indent=2, ensure_ascii=False))
            
            logger.debug(f"💾 쿠키 저장 완료: {domain}")
            return True
            
        except Exception as e:
            logger.error(f"쿠키 저장 실패 ({domain}): {e}")
            return False
    
    async def load_cookies_for_domain(self, domain: str) -> bool:
        """특정 도메인 쿠키 로드"""
        domain = self.normalize_domain(domain)
        
        try:
            file_path = self.storage_dir / f"cookies_{domain.replace('.', '_')}.json"
            
            if not file_path.exists():
                return False
            
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
                cookies_data = json.loads(await f.read())
            
            self.cookies[domain] = {}
            for name, cookie_dict in cookies_data.items():
                # datetime 객체 복원
                cookie_dict['created_at'] = datetime.fromisoformat(cookie_dict['created_at'])
                cookie_dict['last_accessed'] = datetime.fromisoformat(cookie_dict['last_accessed'])
                
                # CookieData 객체 생성
                cookie = CookieData(**cookie_dict)
                
                # 만료된 쿠키 제외
                if not cookie.is_expired():
                    self.cookies[domain][name] = cookie
                    self.stats['cookies_loaded'] += 1
            
            logger.debug(f"📥 쿠키 로드 완료: {domain} ({len(self.cookies[domain])}개)")
            return True
            
        except Exception as e:
            logger.error(f"쿠키 로드 실패 ({domain}): {e}")
            return False
    
    async def save_all_cookies(self) -> int:
        """모든 쿠키 저장"""
        saved_domains = 0
        
        for domain in self.cookies.keys():
            if await self.save_cookies_for_domain(domain):
                saved_domains += 1
        
        logger.info(f"💾 전체 쿠키 저장 완료: {saved_domains}개 도메인")
        return saved_domains
    
    async def load_all_cookies(self) -> int:
        """저장된 모든 쿠키 로드"""
        loaded_domains = 0
        
        # 쿠키 파일들 찾기
        for cookie_file in self.storage_dir.glob("cookies_*.json"):
            domain = cookie_file.stem.replace("cookies_", "").replace("_", ".")
            if await self.load_cookies_for_domain(domain):
                loaded_domains += 1
        
        logger.info(f"📥 전체 쿠키 로드 완료: {loaded_domains}개 도메인")
        return loaded_domains
    
    async def save_session(self, domain: str) -> bool:
        """세션 정보 저장"""
        domain = self.normalize_domain(domain)
        
        if domain not in self.sessions:
            return False
        
        try:
            file_path = self.storage_dir / f"session_{domain.replace('.', '_')}.json"
            
            session = self.sessions[domain]
            session_dict = asdict(session)
            
            # datetime 객체 변환
            if session.login_time:
                session_dict['login_time'] = session.login_time.isoformat()
            session_dict['last_activity'] = session.last_activity.isoformat()
            
            async with aiofiles.open(file_path, 'w', encoding='utf-8') as f:
                await f.write(json.dumps(session_dict, indent=2, ensure_ascii=False))
            
            return True
            
        except Exception as e:
            logger.error(f"세션 저장 실패 ({domain}): {e}")
            return False
    
    async def load_session(self, domain: str) -> bool:
        """세션 정보 로드"""
        domain = self.normalize_domain(domain)
        
        try:
            file_path = self.storage_dir / f"session_{domain.replace('.', '_')}.json"
            
            if not file_path.exists():
                return False
            
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
                session_dict = json.loads(await f.read())
            
            # datetime 객체 복원
            if session_dict.get('login_time'):
                session_dict['login_time'] = datetime.fromisoformat(session_dict['login_time'])
            session_dict['last_activity'] = datetime.fromisoformat(session_dict['last_activity'])
            
            session = SessionInfo(**session_dict)
            
            # 활성 세션만 로드
            if session.is_active():
                self.sessions[domain] = session
                self.stats['sessions_restored'] += 1
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"세션 로드 실패 ({domain}): {e}")
            return False
    
    async def save_all_sessions(self) -> int:
        """모든 세션 저장"""
        saved_sessions = 0
        
        for domain in self.sessions.keys():
            if await self.save_session(domain):
                saved_sessions += 1
        
        return saved_sessions
    
    async def load_all_sessions(self) -> int:
        """모든 세션 로드"""
        loaded_sessions = 0
        
        for session_file in self.storage_dir.glob("session_*.json"):
            domain = session_file.stem.replace("session_", "").replace("_", ".")
            if await self.load_session(domain):
                loaded_sessions += 1
        
        return loaded_sessions
    
    async def auto_save_loop(self):
        """자동 저장 루프"""
        logger.info("💾 자동 저장 시작")
        
        while True:
            try:
                await asyncio.sleep(self.auto_save_interval)
                
                await self.save_all_cookies()
                await self.save_all_sessions()
                
            except asyncio.CancelledError:
                logger.info("📴 자동 저장 종료")
                break
            except Exception as e:
                logger.error(f"자동 저장 오류: {e}")
                continue
    
    async def cleanup_loop(self):
        """정리 작업 루프"""
        logger.info("🧹 자동 정리 시작")
        
        while True:
            try:
                await asyncio.sleep(3600)  # 1시간마다
                
                await self.cleanup_expired_cookies()
                
                # 비활성 세션 정리
                inactive_domains = []
                for domain, session in self.sessions.items():
                    if not session.is_active():
                        inactive_domains.append(domain)
                
                for domain in inactive_domains:
                    del self.sessions[domain]
                    logger.debug(f"🗑️ 비활성 세션 제거: {domain}")
                
            except asyncio.CancelledError:
                logger.info("📴 자동 정리 종료")
                break
            except Exception as e:
                logger.error(f"자동 정리 오류: {e}")
                continue
    
    def get_stats(self) -> Dict[str, Any]:
        """통계 반환"""
        total_cookies = sum(len(domain_cookies) for domain_cookies in self.cookies.values())
        active_sessions = sum(1 for session in self.sessions.values() if session.is_active())
        
        return {
            'total_domains': len(self.cookies),
            'total_cookies': total_cookies,
            'active_sessions': active_sessions,
            'total_sessions': len(self.sessions),
            'operation_stats': self.stats,
            'storage_info': {
                'storage_dir': str(self.storage_dir),
                'encryption_enabled': self.encrypt_cookies
            }
        }
    
    async def close(self):
        """쿠키 세션 매니저 종료"""
        logger.info("🔒 쿠키 세션 매니저 종료 중...")
        
        # 백그라운드 작업 종료
        if self._auto_save_task:
            self._auto_save_task.cancel()
            try:
                await self._auto_save_task
            except asyncio.CancelledError:
                pass
        
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        
        # 최종 저장
        await self.save_all_cookies()
        await self.save_all_sessions()
        
        logger.success("✅ 쿠키 세션 매니저 안전하게 종료됨")

# 편의 함수들
async def create_cookie_session_manager(storage_dir: Optional[str] = None) -> CookieSessionManager:
    """쿠키 세션 매니저 생성"""
    manager = CookieSessionManager(storage_dir=storage_dir)
    await manager.initialize()
    return manager

async def test_cookie_session_management():
    """쿠키 세션 관리 테스트"""
    logger.info("🧪 쿠키 세션 관리 테스트 시작")
    
    manager = await create_cookie_session_manager("test_cookies")
    
    try:
        test_domains = ['example.com', 'test.co.kr', 'shopping.com']
        
        # 쿠키 설정 테스트
        for i, domain in enumerate(test_domains):
            await manager.set_cookie(
                domain=domain,
                name='session_id',
                value=f'test_session_{i}',
                httpOnly=True,
                secure=True
            )
            
            await manager.set_cookie(
                domain=domain,
                name='user_pref',
                value=f'pref_{i}',
                expires=time.time() + 3600  # 1시간 후 만료
            )
        
        # 세션 생성 테스트
        for domain in test_domains:
            session = await manager.create_session(domain)
            await manager.update_session_login(
                domain=domain,
                user_id=f'user_{domain}',
                username=f'testuser_{domain}',
                auth_tokens={'access_token': f'token_{domain}'}
            )
        
        # 쿠키 조회 테스트
        for domain in test_domains:
            cookies = await manager.get_cookies_for_domain(domain)
            logger.info(f"📋 {domain}: {len(cookies)}개 쿠키")
            
            for cookie in cookies:
                logger.info(f"  - {cookie.name}: {cookie.value[:10]}...")
        
        # 세션 상태 확인
        for domain in test_domains:
            is_logged_in = await manager.is_logged_in(domain)
            session = await manager.get_session(domain)
            
            logger.info(f"🔐 {domain}: 로그인={is_logged_in}, 사용자={session.username if session else 'None'}")
        
        # 통계 출력
        stats = manager.get_stats()
        logger.info(f"📊 최종 통계: {json.dumps(stats, indent=2, ensure_ascii=False)}")
        
        # 저장/로드 테스트
        await manager.save_all_cookies()
        await manager.save_all_sessions()
        logger.success("💾 저장 테스트 완료")
        
    finally:
        await manager.close()

if __name__ == "__main__":
    # 테스트 실행
    asyncio.run(test_cookie_session_management())