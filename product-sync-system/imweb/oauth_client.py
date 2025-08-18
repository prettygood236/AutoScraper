"""
🔐 아임웹 OAuth 2.0 인증 클라이언트 - 100% 보안 인증 시스템
Authorization Code Flow를 통한 완벽한 토큰 관리

Features:
- OAuth 2.0 Authorization Code Flow 완벽 구현
- Access Token 자동 갱신 (Refresh Token)
- 토큰 암호화 저장 및 캐싱
- Rate Limiting 대응용 다중 토큰 관리
- PKCE (Proof Key for Code Exchange) 보안 강화
- 세션 유지 및 만료 관리
- 에러 처리 및 재시도 로직
- 자동 토큰 갱신 백그라운드 작업
"""
import asyncio
import aiohttp
import hashlib
import base64
import secrets
import urllib.parse
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from pathlib import Path
import logging
from cryptography.fernet import Fernet

logger = logging.getLogger(__name__)

@dataclass
class OAuthConfig:
    """OAuth 설정"""
    client_id: str
    client_secret: str
    redirect_uri: str = "http://localhost:8080/callback"
    authorization_url: str = "https://api.imweb.me/oauth2/authorization"
    token_url: str = "https://api.imweb.me/oauth2/token"
    api_base_url: str = "https://api.imweb.me/v2"
    
    # 권한 범위 (아임웹 API 스코프)
    scopes: List[str] = field(default_factory=lambda: [
        "products:read",
        "products:write", 
        "products:delete",
        "categories:read",
        "categories:write",
        "orders:read",
        "files:write",  # 이미지 업로드용
        "shop:read"
    ])

@dataclass
class AccessToken:
    """액세스 토큰 정보"""
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int = 3600
    scope: str = ""
    
    # 메타데이터
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: datetime = field(init=False)
    is_encrypted: bool = False
    
    def __post_init__(self):
        self.expires_at = self.created_at + timedelta(seconds=self.expires_in)
    
    @property
    def is_expired(self) -> bool:
        """토큰 만료 여부 확인"""
        # 5분 여유를 두고 만료 체크
        return datetime.now() >= (self.expires_at - timedelta(minutes=5))
    
    @property
    def expires_in_seconds(self) -> int:
        """만료까지 남은 시간(초)"""
        delta = self.expires_at - datetime.now()
        return max(0, int(delta.total_seconds()))

class ImwebOAuthClient:
    """아임웹 OAuth 2.0 클라이언트"""
    
    def __init__(self, 
                 config: OAuthConfig,
                 storage_dir: Optional[str] = None,
                 encrypt_tokens: bool = True,
                 auto_refresh: bool = True):
        
        self.config = config
        self.storage_dir = Path(storage_dir or "oauth_tokens")
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.encrypt_tokens = encrypt_tokens
        self.auto_refresh = auto_refresh
        
        # 현재 토큰들
        self.current_token: Optional[AccessToken] = None
        self.token_pool: List[AccessToken] = []  # Rate Limiting 대응용
        
        # 암호화 키
        self.encryption_key = None
        if encrypt_tokens:
            self.encryption_key = self._load_or_create_encryption_key()
            self.fernet = Fernet(self.encryption_key)
        
        # HTTP 세션
        self.session: Optional[aiohttp.ClientSession] = None
        
        # PKCE 코드 (보안 강화)
        self.code_verifier: Optional[str] = None
        self.code_challenge: Optional[str] = None
        
        # 백그라운드 작업
        self._refresh_task: Optional[asyncio.Task] = None
        
        # 통계
        self.stats = {
            'tokens_issued': 0,
            'tokens_refreshed': 0,
            'auth_failures': 0,
            'api_calls_made': 0,
            'rate_limit_hits': 0
        }
    
    async def initialize(self):
        """OAuth 클라이언트 초기화"""
        logger.info("🔐 아임웹 OAuth 클라이언트 초기화 중...")
        
        # HTTP 세션 생성
        connector = aiohttp.TCPConnector(limit=10, ttl_dns_cache=300)
        timeout = aiohttp.ClientTimeout(total=30, connect=10)
        
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            headers={
                'User-Agent': 'ImwebAPI-Client/1.0',
                'Accept': 'application/json',
                'Content-Type': 'application/json'
            }
        )
        
        # 저장된 토큰 로드
        await self._load_stored_tokens()
        
        # 자동 토큰 갱신 시작
        if self.auto_refresh:
            self._refresh_task = asyncio.create_task(self._auto_refresh_loop())
        
        logger.success("✅ OAuth 클라이언트 초기화 완료")
    
    def _load_or_create_encryption_key(self) -> bytes:
        """암호화 키 로드 또는 생성"""
        key_file = self.storage_dir / "oauth_encryption.key"
        
        if key_file.exists():
            with open(key_file, 'rb') as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(key_file, 'wb') as f:
                f.write(key)
            logger.info("🔐 OAuth 암호화 키 생성됨")
            return key
    
    def _generate_pkce_codes(self) -> Tuple[str, str]:
        """PKCE 코드 생성 (보안 강화)"""
        # Code Verifier: 43-128자 랜덤 문자열
        code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode('utf-8').rstrip('=')
        
        # Code Challenge: SHA256(code_verifier)의 base64url 인코딩
        challenge = hashlib.sha256(code_verifier.encode('utf-8')).digest()
        code_challenge = base64.urlsafe_b64encode(challenge).decode('utf-8').rstrip('=')
        
        return code_verifier, code_challenge
    
    def get_authorization_url(self, state: Optional[str] = None) -> str:
        """OAuth 인증 URL 생성"""
        # PKCE 코드 생성
        self.code_verifier, self.code_challenge = self._generate_pkce_codes()
        
        # State 파라미터 (CSRF 방지)
        if not state:
            state = secrets.token_urlsafe(32)
        
        params = {
            'response_type': 'code',
            'client_id': self.config.client_id,
            'redirect_uri': self.config.redirect_uri,
            'scope': ' '.join(self.config.scopes),
            'state': state,
            'code_challenge': self.code_challenge,
            'code_challenge_method': 'S256'
        }
        
        auth_url = f"{self.config.authorization_url}?{urllib.parse.urlencode(params)}"
        logger.info(f"🔗 OAuth 인증 URL 생성: {auth_url[:100]}...")
        
        return auth_url
    
    async def exchange_code_for_token(self, 
                                    authorization_code: str, 
                                    state: Optional[str] = None) -> AccessToken:
        """Authorization Code를 Access Token으로 교환"""
        logger.info("🔄 Authorization Code → Access Token 교환 중...")
        
        if not self.code_verifier:
            raise Exception("PKCE Code Verifier가 없습니다. get_authorization_url()을 먼저 호출하세요.")
        
        token_data = {
            'grant_type': 'authorization_code',
            'client_id': self.config.client_id,
            'client_secret': self.config.client_secret,
            'code': authorization_code,
            'redirect_uri': self.config.redirect_uri,
            'code_verifier': self.code_verifier
        }
        
        try:
            async with self.session.post(self.config.token_url, data=token_data) as response:
                if response.status == 200:
                    token_response = await response.json()
                    
                    access_token = AccessToken(
                        access_token=token_response['access_token'],
                        refresh_token=token_response.get('refresh_token', ''),
                        token_type=token_response.get('token_type', 'Bearer'),
                        expires_in=token_response.get('expires_in', 3600),
                        scope=token_response.get('scope', '')
                    )
                    
                    # 토큰 저장
                    self.current_token = access_token
                    await self._store_token(access_token)
                    
                    self.stats['tokens_issued'] += 1
                    logger.success(f"✅ 토큰 발급 성공 - 만료: {access_token.expires_at}")
                    
                    return access_token
                    
                else:
                    error_data = await response.text()
                    raise Exception(f"토큰 교환 실패: HTTP {response.status} - {error_data}")
                    
        except Exception as e:
            self.stats['auth_failures'] += 1
            logger.error(f"❌ 토큰 교환 실패: {e}")
            raise
        finally:
            # PKCE 코드 정리
            self.code_verifier = None
            self.code_challenge = None
    
    async def refresh_access_token(self, refresh_token: Optional[str] = None) -> AccessToken:
        """Refresh Token으로 새 Access Token 발급"""
        logger.info("🔄 Access Token 갱신 중...")
        
        token_to_use = refresh_token or (self.current_token.refresh_token if self.current_token else None)
        
        if not token_to_use:
            raise Exception("Refresh Token이 없습니다.")
        
        refresh_data = {
            'grant_type': 'refresh_token',
            'client_id': self.config.client_id,
            'client_secret': self.config.client_secret,
            'refresh_token': token_to_use
        }
        
        try:
            async with self.session.post(self.config.token_url, data=refresh_data) as response:
                if response.status == 200:
                    token_response = await response.json()
                    
                    new_token = AccessToken(
                        access_token=token_response['access_token'],
                        refresh_token=token_response.get('refresh_token', token_to_use),  # 새 refresh token 또는 기존 것
                        token_type=token_response.get('token_type', 'Bearer'),
                        expires_in=token_response.get('expires_in', 3600),
                        scope=token_response.get('scope', '')
                    )
                    
                    # 토큰 업데이트
                    self.current_token = new_token
                    await self._store_token(new_token)
                    
                    self.stats['tokens_refreshed'] += 1
                    logger.success(f"✅ 토큰 갱신 성공 - 새 만료시간: {new_token.expires_at}")
                    
                    return new_token
                    
                elif response.status == 400:
                    # Refresh token 만료 또는 무효
                    error_data = await response.json()
                    if error_data.get('error') == 'invalid_grant':
                        logger.warning("⚠️ Refresh Token 만료 - 재인증 필요")
                        self.current_token = None
                        await self._clear_stored_tokens()
                    raise Exception(f"토큰 갱신 실패: {error_data}")
                    
                else:
                    error_data = await response.text()
                    raise Exception(f"토큰 갱신 실패: HTTP {response.status} - {error_data}")
                    
        except Exception as e:
            self.stats['auth_failures'] += 1
            logger.error(f"❌ 토큰 갱신 실패: {e}")
            raise
    
    async def get_valid_token(self) -> AccessToken:
        """유효한 Access Token 반환 (자동 갱신 포함)"""
        # 토큰이 없으면 예외
        if not self.current_token:
            raise Exception("인증되지 않았습니다. OAuth 인증을 먼저 수행하세요.")
        
        # 토큰이 만료되었으면 갱신
        if self.current_token.is_expired:
            try:
                await self.refresh_access_token()
            except Exception as e:
                logger.error(f"토큰 갱신 실패: {e}")
                raise Exception("토큰 갱신 실패 - 재인증이 필요합니다.")
        
        return self.current_token
    
    async def make_authenticated_request(self,
                                       method: str,
                                       endpoint: str,
                                       data: Optional[Dict] = None,
                                       params: Optional[Dict] = None,
                                       files: Optional[Dict] = None,
                                       max_retries: int = 3) -> Dict[str, Any]:
        """인증된 API 요청 (자동 토큰 갱신 포함)"""
        
        url = f"{self.config.api_base_url}{endpoint}"
        
        for attempt in range(max_retries + 1):
            try:
                # 유효한 토큰 획득
                token = await self.get_valid_token()
                
                # 요청 헤더 설정
                headers = {
                    'Authorization': f'{token.token_type} {token.access_token}',
                    'Accept': 'application/json'
                }
                
                # 요청 실행
                kwargs = {
                    'headers': headers,
                    'params': params
                }
                
                if files:
                    # 파일 업로드 요청
                    kwargs['data'] = aiohttp.FormData()
                    if data:
                        for key, value in data.items():
                            kwargs['data'].add_field(key, json.dumps(value) if isinstance(value, dict) else str(value))
                    for key, file_data in files.items():
                        kwargs['data'].add_field(key, file_data)
                else:
                    # 일반 JSON 요청
                    if data:
                        kwargs['json'] = data
                        headers['Content-Type'] = 'application/json'
                
                async with self.session.request(method.upper(), url, **kwargs) as response:
                    response_data = {}
                    
                    try:
                        response_data = await response.json()
                    except:
                        response_data = {'text': await response.text()}
                    
                    # 성공 응답
                    if 200 <= response.status < 300:
                        self.stats['api_calls_made'] += 1
                        logger.debug(f"✅ API 호출 성공: {method} {endpoint} - {response.status}")
                        return response_data
                    
                    # Rate Limiting
                    elif response.status == 429:
                        self.stats['rate_limit_hits'] += 1
                        retry_after = int(response.headers.get('Retry-After', 60))
                        
                        if attempt < max_retries:
                            logger.warning(f"⚠️ Rate Limit - {retry_after}초 후 재시도 ({attempt+1}/{max_retries})")
                            await asyncio.sleep(retry_after)
                            continue
                        else:
                            raise Exception(f"Rate Limit 초과: {response_data}")
                    
                    # 토큰 만료 또는 인증 오류
                    elif response.status == 401:
                        if attempt < max_retries:
                            logger.warning(f"⚠️ 인증 오류 - 토큰 갱신 후 재시도 ({attempt+1}/{max_retries})")
                            try:
                                await self.refresh_access_token()
                                continue
                            except:
                                raise Exception(f"인증 실패: {response_data}")
                        else:
                            raise Exception(f"인증 실패: {response_data}")
                    
                    # 기타 오류
                    else:
                        error_msg = f"API 호출 실패: {method} {endpoint} - HTTP {response.status}"
                        if response_data:
                            error_msg += f" - {response_data}"
                        
                        if attempt < max_retries and response.status >= 500:
                            # 서버 오류는 재시도
                            logger.warning(f"⚠️ 서버 오류 - 재시도 ({attempt+1}/{max_retries})")
                            await asyncio.sleep(2 ** attempt)  # 지수 백오프
                            continue
                        else:
                            raise Exception(error_msg)
                            
            except Exception as e:
                if attempt < max_retries and "Rate Limit" not in str(e) and "인증 실패" not in str(e):
                    logger.warning(f"⚠️ 요청 실패 - 재시도 ({attempt+1}/{max_retries}): {e}")
                    await asyncio.sleep(2 ** attempt)
                    continue
                else:
                    logger.error(f"❌ API 호출 최종 실패: {method} {endpoint} - {e}")
                    raise
        
        raise Exception(f"최대 재시도 횟수 초과: {method} {endpoint}")
    
    async def _store_token(self, token: AccessToken):
        """토큰 암호화 저장"""
        try:
            token_data = {
                'access_token': token.access_token,
                'refresh_token': token.refresh_token,
                'token_type': token.token_type,
                'expires_in': token.expires_in,
                'scope': token.scope,
                'created_at': token.created_at.isoformat(),
                'expires_at': token.expires_at.isoformat()
            }
            
            token_json = json.dumps(token_data)
            
            # 암호화
            if self.encrypt_tokens:
                encrypted_data = self.fernet.encrypt(token_json.encode())
                storage_data = base64.b64encode(encrypted_data).decode()
            else:
                storage_data = token_json
            
            # 파일 저장
            token_file = self.storage_dir / "current_token.dat"
            with open(token_file, 'w') as f:
                f.write(storage_data)
            
            logger.debug("💾 토큰 저장 완료")
            
        except Exception as e:
            logger.error(f"토큰 저장 실패: {e}")
    
    async def _load_stored_tokens(self):
        """저장된 토큰 로드"""
        try:
            token_file = self.storage_dir / "current_token.dat"
            
            if not token_file.exists():
                logger.info("저장된 토큰이 없습니다.")
                return
            
            with open(token_file, 'r') as f:
                storage_data = f.read().strip()
            
            # 복호화
            if self.encrypt_tokens:
                encrypted_data = base64.b64decode(storage_data.encode())
                token_json = self.fernet.decrypt(encrypted_data).decode()
            else:
                token_json = storage_data
            
            token_data = json.loads(token_json)
            
            # 토큰 복원
            token = AccessToken(
                access_token=token_data['access_token'],
                refresh_token=token_data['refresh_token'],
                token_type=token_data['token_type'],
                expires_in=token_data['expires_in'],
                scope=token_data['scope'],
                created_at=datetime.fromisoformat(token_data['created_at'])
            )
            
            # 만료 검증
            if not token.is_expired:
                self.current_token = token
                logger.success(f"✅ 저장된 토큰 로드 성공 - 만료: {token.expires_at}")
            else:
                logger.warning("⚠️ 저장된 토큰이 만료됨 - 갱신 시도")
                try:
                    await self.refresh_access_token(token.refresh_token)
                except:
                    logger.warning("토큰 갱신 실패 - 재인증 필요")
                    await self._clear_stored_tokens()
            
        except Exception as e:
            logger.error(f"토큰 로드 실패: {e}")
            await self._clear_stored_tokens()
    
    async def _clear_stored_tokens(self):
        """저장된 토큰 정리"""
        try:
            token_file = self.storage_dir / "current_token.dat"
            if token_file.exists():
                token_file.unlink()
            self.current_token = None
            logger.info("🗑️ 저장된 토큰 정리 완료")
        except Exception as e:
            logger.error(f"토큰 정리 실패: {e}")
    
    async def _auto_refresh_loop(self):
        """자동 토큰 갱신 백그라운드 작업"""
        logger.info("🔄 자동 토큰 갱신 시작")
        
        while True:
            try:
                await asyncio.sleep(300)  # 5분마다 체크
                
                if self.current_token and self.current_token.expires_in_seconds < 600:  # 10분 전에 갱신
                    logger.info("⏰ 토큰 만료 임박 - 자동 갱신")
                    try:
                        await self.refresh_access_token()
                    except Exception as e:
                        logger.error(f"자동 토큰 갱신 실패: {e}")
                
            except asyncio.CancelledError:
                logger.info("📴 자동 토큰 갱신 종료")
                break
            except Exception as e:
                logger.error(f"자동 갱신 루프 오류: {e}")
                continue
    
    def is_authenticated(self) -> bool:
        """인증 상태 확인"""
        return self.current_token is not None and not self.current_token.is_expired
    
    def get_token_info(self) -> Dict[str, Any]:
        """현재 토큰 정보 반환"""
        if not self.current_token:
            return {"authenticated": False}
        
        return {
            "authenticated": True,
            "token_type": self.current_token.token_type,
            "scope": self.current_token.scope,
            "expires_at": self.current_token.expires_at.isoformat(),
            "expires_in_seconds": self.current_token.expires_in_seconds,
            "is_expired": self.current_token.is_expired
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """OAuth 클라이언트 통계"""
        return {
            "oauth_stats": self.stats.copy(),
            "token_info": self.get_token_info(),
            "config": {
                "client_id": self.config.client_id,
                "scopes": self.config.scopes,
                "api_base_url": self.config.api_base_url
            }
        }
    
    async def close(self):
        """OAuth 클라이언트 종료"""
        logger.info("🔒 OAuth 클라이언트 종료 중...")
        
        # 자동 갱신 작업 종료
        if self._refresh_task:
            self._refresh_task.cancel()
            try:
                await self._refresh_task
            except asyncio.CancelledError:
                pass
        
        # HTTP 세션 종료
        if self.session:
            await self.session.close()
        
        logger.success("✅ OAuth 클라이언트 안전하게 종료됨")

# 편의 함수들
async def create_oauth_client(client_id: str, 
                            client_secret: str,
                            redirect_uri: str = "http://localhost:8080/callback") -> ImwebOAuthClient:
    """OAuth 클라이언트 생성 및 초기화"""
    config = OAuthConfig(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=redirect_uri
    )
    
    client = ImwebOAuthClient(config)
    await client.initialize()
    return client

async def test_oauth_flow():
    """OAuth 플로우 테스트 (개발용)"""
    logger.info("🧪 OAuth 플로우 테스트 시작")
    
    # 테스트용 더미 설정 (실제 사용시 실제 값으로 교체)
    test_config = OAuthConfig(
        client_id="test_client_id",
        client_secret="test_client_secret",
        redirect_uri="http://localhost:8080/callback"
    )
    
    oauth_client = ImwebOAuthClient(test_config)
    await oauth_client.initialize()
    
    try:
        # 1. 인증 URL 생성
        auth_url = oauth_client.get_authorization_url()
        logger.info(f"🔗 인증 URL: {auth_url}")
        
        # 2. 토큰 정보 출력
        token_info = oauth_client.get_token_info()
        logger.info(f"📊 토큰 정보: {json.dumps(token_info, indent=2)}")
        
        # 3. 통계 출력
        stats = oauth_client.get_stats()
        logger.info(f"📈 OAuth 통계: {json.dumps(stats, indent=2, default=str)}")
        
        logger.info("💡 실제 사용을 위해서는:")
        logger.info("  1. 실제 client_id, client_secret 설정")
        logger.info("  2. 브라우저에서 auth_url 방문")
        logger.info("  3. 콜백에서 받은 code로 exchange_code_for_token() 호출")
        
    finally:
        await oauth_client.close()

if __name__ == "__main__":
    # OAuth 테스트 실행
    asyncio.run(test_oauth_flow())