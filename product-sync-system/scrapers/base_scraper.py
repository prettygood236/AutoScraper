"""
🕷️ BaseScraper - 완벽한 스크래핑 프레임워크 "ultrathink"
34개 한국 쇼핑몰 완전 지원 베이스 클래스

Features:
- Anti-Bot 우회 시스템 완전 통합
- 상품 데이터 자동 추출 및 정규화
- 이미지 다운로드 및 최적화
- 아임웹 API 자동 업로드
- 에러 처리 및 재시도 로직
- 성능 모니터링 및 통계
- 24/7 안정적 운영 지원
- 실시간 재고/가격 동기화
"""
import asyncio
import aiohttp
import json
import re
import time
import hashlib
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Tuple, Set
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urljoin, urlparse
import logging
from PIL import Image, ImageOpt
import aiofiles
import random

# 상위 모듈 import
import sys
sys.path.append(str(Path(__file__).parent.parent))

from anti_bot.stealth_manager import StealthBrowserManager
from imweb.api_client import ImwebApiClient, ProductData
from imweb.schema_validator import validate_product_data

logger = logging.getLogger(__name__)

@dataclass
class ScrapedProduct:
    """스크래핑된 상품 데이터"""
    # 기본 정보
    name: str
    price: int
    original_price: Optional[int] = None
    description: str = ""
    brand: Optional[str] = None
    category: Optional[str] = None
    
    # 이미지 및 미디어
    image_urls: List[str] = field(default_factory=list)
    video_urls: List[str] = field(default_factory=list)
    
    # 상품 상세
    model_number: Optional[str] = None
    manufacturer: Optional[str] = None
    origin: Optional[str] = None
    weight: Optional[str] = None
    dimensions: Optional[str] = None
    
    # 재고 및 판매 정보
    stock_quantity: Optional[int] = None
    is_in_stock: bool = True
    shipping_info: Optional[str] = None
    
    # SEO 및 태그
    tags: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    
    # 메타데이터
    source_url: str = ""
    scraped_at: datetime = field(default_factory=datetime.now)
    product_id: Optional[str] = None
    
    def to_imweb_product(self, categories: List[int] = None) -> ProductData:
        """아임웹 ProductData로 변환"""
        return ProductData(
            name=self.name,
            price=self.price,
            originalPrice=self.original_price,
            content=self._format_description(),
            categories=categories or [],
            customProdCode=self.model_number,
            brand=self.brand,
            origin=self.origin or "한국",
            manufacturer=self.manufacturer,
            status="sale" if self.is_in_stock else "soldout",
            useStock=True,
            stock=self.stock_quantity or 100,
            images=self.image_urls,
            tags=self.tags + self.keywords
        )
    
    def _format_description(self) -> str:
        """상품 설명 HTML 포맷팅"""
        desc = f"<p>{self.description}</p>"
        
        if self.weight:
            desc += f"<p><strong>무게:</strong> {self.weight}</p>"
        if self.dimensions:
            desc += f"<p><strong>크기:</strong> {self.dimensions}</p>"
        if self.shipping_info:
            desc += f"<p><strong>배송정보:</strong> {self.shipping_info}</p>"
        
        desc += f"<p><small>데이터 수집일: {self.scraped_at.strftime('%Y-%m-%d')}</small></p>"
        
        return desc

@dataclass
class ScrapingSession:
    """스크래핑 세션 정보"""
    session_id: str
    site_name: str
    start_time: datetime = field(default_factory=datetime.now)
    products_scraped: int = 0
    images_downloaded: int = 0
    errors: List[str] = field(default_factory=list)
    success_rate: float = 0.0
    
    def add_error(self, error: str):
        """에러 추가"""
        self.errors.append(f"{datetime.now().isoformat()}: {error}")
    
    def calculate_success_rate(self, total_attempts: int):
        """성공률 계산"""
        if total_attempts > 0:
            self.success_rate = (self.products_scraped / total_attempts) * 100

class BaseScraper(ABC):
    """모든 사이트별 스크래퍼의 베이스 클래스"""
    
    def __init__(self,
                 site_name: str,
                 base_url: str,
                 imweb_client: ImwebApiClient,
                 stealth_manager: StealthBrowserManager,
                 download_images: bool = True,
                 max_concurrent: int = 5,
                 delay_range: Tuple[float, float] = (1.0, 3.0)):
        
        self.site_name = site_name
        self.base_url = base_url
        self.imweb_client = imweb_client
        self.stealth_manager = stealth_manager
        self.download_images = download_images
        self.max_concurrent = max_concurrent
        self.delay_range = delay_range
        
        # 세션 관리
        self.current_session: Optional[ScrapingSession] = None
        self.session_history: List[ScrapingSession] = []
        
        # 이미지 저장소
        self.images_dir = Path("scraped_images") / site_name
        self.images_dir.mkdir(parents=True, exist_ok=True)
        
        # 캐시 및 중복 제거
        self.scraped_urls: Set[str] = set()
        self.product_cache: Dict[str, ScrapedProduct] = {}
        
        # 통계
        self.stats = {
            'total_products_scraped': 0,
            'total_images_downloaded': 0,
            'total_uploads_to_imweb': 0,
            'success_rate': 0.0,
            'average_scraping_time': 0.0,
            'cache_hits': 0,
            'errors_count': 0
        }
        
        # 세마포어 (동시성 제어)
        self.semaphore = asyncio.Semaphore(max_concurrent)
        
        # 카테고리 매핑 (사이트별로 오버라이드)
        self.category_mapping: Dict[str, int] = {}
        
    async def initialize(self):
        """스크래퍼 초기화"""
        logger.info(f"🕷️ {self.site_name} 스크래퍼 초기화 중...")
        
        # Anti-Bot 시스템 준비
        if not self.stealth_manager.is_initialized:
            await self.stealth_manager.initialize()
        
        # 아임웹 API 준비
        if not self.imweb_client.oauth.is_authenticated():
            logger.warning("⚠️ 아임웹 인증이 필요합니다.")
        
        # 카테고리 매핑 로드
        await self._load_category_mapping()
        
        logger.success(f"✅ {self.site_name} 스크래퍼 준비 완료")
    
    async def start_scraping_session(self, target_urls: List[str]) -> ScrapingSession:
        """스크래핑 세션 시작"""
        session_id = f"{self.site_name}_{int(time.time())}"
        self.current_session = ScrapingSession(
            session_id=session_id,
            site_name=self.site_name
        )
        
        logger.info(f"🚀 스크래핑 세션 시작: {session_id}")
        logger.info(f"📋 대상 URL 개수: {len(target_urls)}")
        
        try:
            # 병렬 스크래핑 실행
            tasks = []
            for url in target_urls:
                if url not in self.scraped_urls:
                    task = self._scrape_with_retry(url)
                    tasks.append(task)
            
            if tasks:
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # 결과 처리
                successful_products = []
                for i, result in enumerate(results):
                    if isinstance(result, Exception):
                        error_msg = f"URL {target_urls[i]} 스크래핑 실패: {result}"
                        self.current_session.add_error(error_msg)
                        logger.error(f"❌ {error_msg}")
                    elif result:
                        successful_products.append(result)
                        self.current_session.products_scraped += 1
                
                # 아임웹 업로드
                if successful_products:
                    await self._upload_to_imweb(successful_products)
                
                # 세션 완료
                self.current_session.calculate_success_rate(len(target_urls))
                self._finalize_session()
                
                logger.success(f"✅ 세션 완료: {self.current_session.products_scraped}/{len(target_urls)} 성공")
                
            return self.current_session
            
        except Exception as e:
            if self.current_session:
                self.current_session.add_error(f"세션 실행 오류: {e}")
            logger.error(f"❌ 스크래핑 세션 오류: {e}")
            raise
    
    async def _scrape_with_retry(self, url: str, max_retries: int = 3) -> Optional[ScrapedProduct]:
        """재시도 로직이 포함된 스크래핑"""
        async with self.semaphore:
            for attempt in range(max_retries + 1):
                try:
                    # 딜레이 적용
                    if attempt > 0:
                        delay = random.uniform(*self.delay_range) * (2 ** (attempt - 1))
                        logger.info(f"⏳ 재시도 전 대기: {delay:.1f}초 (시도 {attempt + 1}/{max_retries + 1})")
                        await asyncio.sleep(delay)
                    
                    # 스크래핑 실행
                    product = await self._scrape_single_product(url)
                    
                    if product:
                        # 캐시 저장
                        self.product_cache[url] = product
                        self.scraped_urls.add(url)
                        
                        # 이미지 다운로드
                        if self.download_images and product.image_urls:
                            downloaded_images = await self._download_product_images(product)
                            product.image_urls = downloaded_images
                            
                            if self.current_session:
                                self.current_session.images_downloaded += len(downloaded_images)
                        
                        self.stats['total_products_scraped'] += 1
                        return product
                    else:
                        logger.warning(f"⚠️ 상품 데이터 없음: {url}")
                        return None
                        
                except Exception as e:
                    logger.warning(f"⚠️ 스크래핑 시도 {attempt + 1} 실패: {url} - {e}")
                    if attempt == max_retries:
                        self.stats['errors_count'] += 1
                        if self.current_session:
                            self.current_session.add_error(f"최종 실패: {url} - {e}")
                        raise
                    continue
        
        return None
    
    @abstractmethod
    async def _scrape_single_product(self, url: str) -> Optional[ScrapedProduct]:
        """단일 상품 스크래핑 (각 사이트별 구현 필요)"""
        pass
    
    @abstractmethod
    def _extract_product_data(self, page_content: str, url: str) -> Optional[ScrapedProduct]:
        """페이지에서 상품 데이터 추출 (각 사이트별 구현 필요)"""
        pass
    
    async def _download_product_images(self, product: ScrapedProduct) -> List[str]:
        """상품 이미지 다운로드 및 최적화"""
        downloaded_urls = []
        
        for i, image_url in enumerate(product.image_urls):
            try:
                # 이미지 URL 완전성 확인
                if not image_url.startswith(('http://', 'https://')):
                    image_url = urljoin(self.base_url, image_url)
                
                # 파일명 생성
                url_hash = hashlib.md5(image_url.encode()).hexdigest()[:10]
                filename = f"{product.product_id or 'unknown'}_{i}_{url_hash}.jpg"
                filepath = self.images_dir / filename
                
                # 이미 다운로드된 파일 확인
                if filepath.exists():
                    downloaded_urls.append(str(filepath))
                    self.stats['cache_hits'] += 1
                    continue
                
                # 이미지 다운로드
                async with aiohttp.ClientSession() as session:
                    async with session.get(image_url) as response:
                        if response.status == 200:
                            image_data = await response.read()
                            
                            # 이미지 최적화
                            optimized_data = await self._optimize_image(image_data)
                            
                            # 파일 저장
                            async with aiofiles.open(filepath, 'wb') as f:
                                await f.write(optimized_data)
                            
                            downloaded_urls.append(str(filepath))
                            self.stats['total_images_downloaded'] += 1
                            
                            logger.debug(f"📷 이미지 다운로드: {filename}")
                        else:
                            logger.warning(f"⚠️ 이미지 다운로드 실패: {image_url}")
                            
            except Exception as e:
                logger.error(f"❌ 이미지 처리 오류: {image_url} - {e}")
                continue
        
        return downloaded_urls
    
    async def _optimize_image(self, image_data: bytes) -> bytes:
        """이미지 최적화"""
        try:
            # PIL을 사용한 이미지 최적화
            import io
            
            with Image.open(io.BytesIO(image_data)) as img:
                # RGBA를 RGB로 변환
                if img.mode in ('RGBA', 'LA'):
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'RGBA':
                        background.paste(img, mask=img.split()[-1])
                    else:
                        background.paste(img)
                    img = background
                
                # 최대 크기 제한
                max_size = (1200, 1200)
                img.thumbnail(max_size, Image.Resampling.LANCZOS)
                
                # JPEG로 저장
                output = io.BytesIO()
                img.save(output, format='JPEG', quality=85, optimize=True)
                return output.getvalue()
                
        except Exception as e:
            logger.warning(f"⚠️ 이미지 최적화 실패, 원본 사용: {e}")
            return image_data
    
    async def _upload_to_imweb(self, products: List[ScrapedProduct]):
        """아임웹에 상품 업로드"""
        logger.info(f"⬆️ 아임웹 업로드 시작: {len(products)}개 상품")
        
        for product in products:
            try:
                # 카테고리 매핑
                categories = []
                if product.category and product.category in self.category_mapping:
                    categories = [self.category_mapping[product.category]]
                
                # 아임웹 ProductData로 변환
                imweb_product = product.to_imweb_product(categories)
                
                # 데이터 검증
                validation_result = validate_product_data(imweb_product.to_dict())
                if not validation_result.is_valid:
                    logger.error(f"❌ 상품 데이터 검증 실패: {product.name}")
                    for error in validation_result.errors:
                        logger.error(f"  - {error.field_path}: {error.message}")
                    continue
                
                # 상품 생성
                response = await self.imweb_client.create_product(imweb_product)
                
                if response.success:
                    product_no = response.data.get('prodNo')
                    logger.success(f"✅ 상품 업로드 성공: {product.name} (ID: {product_no})")
                    
                    # 이미지 업로드
                    if product.image_urls and product_no:
                        await self._upload_product_images(product_no, product.image_urls)
                    
                    self.stats['total_uploads_to_imweb'] += 1
                else:
                    logger.error(f"❌ 상품 업로드 실패: {product.name} - {response.error_message}")
                    if self.current_session:
                        self.current_session.add_error(f"업로드 실패: {product.name}")
                
            except Exception as e:
                logger.error(f"❌ 업로드 처리 오류: {product.name} - {e}")
                if self.current_session:
                    self.current_session.add_error(f"업로드 오류: {product.name} - {e}")
    
    async def _upload_product_images(self, product_no: int, image_paths: List[str]):
        """상품 이미지 업로드"""
        for i, image_path in enumerate(image_paths):
            try:
                is_main = (i == 0)  # 첫 번째 이미지를 메인으로
                response = await self.imweb_client.upload_product_image(
                    prod_no=product_no,
                    image_file=image_path,
                    is_main=is_main
                )
                
                if response.success:
                    logger.debug(f"📷 이미지 업로드 성공: {Path(image_path).name}")
                else:
                    logger.warning(f"⚠️ 이미지 업로드 실패: {Path(image_path).name}")
                    
            except Exception as e:
                logger.error(f"❌ 이미지 업로드 오류: {image_path} - {e}")
    
    async def _load_category_mapping(self):
        """카테고리 매핑 로드"""
        try:
            # 아임웹 카테고리 조회
            categories_response = await self.imweb_client.get_shop_categories()
            
            if categories_response.success and categories_response.data:
                categories = categories_response.data.get('data', [])
                
                # 기본 매핑 생성 (사이트별로 오버라이드)
                for category in categories:
                    category_name = category.get('name', '').lower()
                    category_no = category.get('categoryNo')
                    
                    if category_no:
                        self.category_mapping[category_name] = category_no
                        
                logger.info(f"📂 카테고리 매핑 로드: {len(self.category_mapping)}개")
            else:
                logger.warning("⚠️ 아임웹 카테고리 조회 실패")
                
        except Exception as e:
            logger.error(f"❌ 카테고리 매핑 로드 실패: {e}")
    
    def _finalize_session(self):
        """세션 완료 처리"""
        if self.current_session:
            # 통계 업데이트
            self.stats['success_rate'] = self.current_session.success_rate
            
            # 세션 히스토리에 추가
            self.session_history.append(self.current_session)
            
            # 최근 10개 세션만 유지
            if len(self.session_history) > 10:
                self.session_history.pop(0)
            
            logger.info(f"📊 세션 완료: {self.current_session.session_id}")
            logger.info(f"  - 성공률: {self.current_session.success_rate:.1f}%")
            logger.info(f"  - 스크래핑: {self.current_session.products_scraped}개")
            logger.info(f"  - 이미지: {self.current_session.images_downloaded}개")
            
            self.current_session = None
    
    # 유틸리티 메서드들
    
    def _clean_text(self, text: str) -> str:
        """텍스트 정리"""
        if not text:
            return ""
        
        # HTML 태그 제거
        text = re.sub(r'<[^>]+>', '', text)
        
        # 여러 공백을 하나로
        text = re.sub(r'\s+', ' ', text)
        
        # 앞뒤 공백 제거
        text = text.strip()
        
        return text
    
    def _extract_price(self, price_text: str) -> Optional[int]:
        """가격 추출"""
        if not price_text:
            return None
        
        # 숫자만 추출
        numbers = re.findall(r'[\d,]+', price_text.replace(',', ''))
        if numbers:
            try:
                return int(numbers[0])
            except ValueError:
                pass
        
        return None
    
    def _normalize_category(self, category: str) -> str:
        """카테고리 정규화"""
        if not category:
            return ""
        
        # 소문자 변환 및 공백 정리
        category = category.lower().strip()
        
        # 일반적인 매핑
        mapping = {
            '가전제품': '가전',
            '생활용품': '생활',
            '사무용품': '사무',
            '건강용품': '건강',
            '미용용품': '미용',
        }
        
        return mapping.get(category, category)
    
    def get_comprehensive_stats(self) -> Dict[str, Any]:
        """종합 통계"""
        return {
            'scraper_info': {
                'site_name': self.site_name,
                'base_url': self.base_url,
                'max_concurrent': self.max_concurrent,
                'download_images': self.download_images
            },
            'performance_stats': self.stats.copy(),
            'current_session': {
                'active': self.current_session is not None,
                'session_id': self.current_session.session_id if self.current_session else None,
                'products_scraped': self.current_session.products_scraped if self.current_session else 0
            },
            'cache_info': {
                'scraped_urls': len(self.scraped_urls),
                'cached_products': len(self.product_cache),
                'cache_hit_rate': self.stats.get('cache_hits', 0)
            },
            'category_mapping': len(self.category_mapping),
            'session_history': len(self.session_history)
        }
    
    async def cleanup(self):
        """리소스 정리"""
        logger.info(f"🧹 {self.site_name} 스크래퍼 정리 중...")
        
        # 현재 세션 완료
        if self.current_session:
            self._finalize_session()
        
        # 캐시 정리
        self.product_cache.clear()
        
        logger.success(f"✅ {self.site_name} 스크래퍼 정리 완료")

# 편의 함수들

async def create_base_scraper(site_name: str,
                            base_url: str,
                            imweb_client: ImwebApiClient,
                            stealth_manager: StealthBrowserManager) -> BaseScraper:
    """베이스 스크래퍼 생성 (테스트용)"""
    
    class TestScraper(BaseScraper):
        async def _scrape_single_product(self, url: str) -> Optional[ScrapedProduct]:
            # 테스트 구현
            return ScrapedProduct(
                name=f"테스트 상품 - {url}",
                price=10000,
                description="테스트 상품입니다.",
                source_url=url
            )
        
        def _extract_product_data(self, page_content: str, url: str) -> Optional[ScrapedProduct]:
            # 테스트 구현
            return None
    
    scraper = TestScraper(site_name, base_url, imweb_client, stealth_manager)
    await scraper.initialize()
    return scraper

if __name__ == "__main__":
    # BaseScraper 프레임워크 테스트
    async def test_base_scraper():
        logger.info("🧪 BaseScraper 프레임워크 테스트 시작")
        
        # 더미 클라이언트들 생성 (실제 사용시 실제 인스턴스 전달)
        from unittest.mock import Mock
        
        imweb_client = Mock()
        stealth_manager = Mock()
        stealth_manager.is_initialized = True
        
        # 테스트 스크래퍼 생성
        test_scraper = await create_base_scraper(
            site_name="테스트사이트",
            base_url="https://test.com",
            imweb_client=imweb_client,
            stealth_manager=stealth_manager
        )
        
        # 통계 출력
        stats = test_scraper.get_comprehensive_stats()
        logger.info(f"📊 스크래퍼 통계: {json.dumps(stats, indent=2, ensure_ascii=False)}")
        
        # 정리
        await test_scraper.cleanup()
        
        logger.success("✅ BaseScraper 프레임워크 테스트 완료")
    
    asyncio.run(test_base_scraper())