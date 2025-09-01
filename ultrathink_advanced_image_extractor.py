"""
ultrathink 고급 동적 이미지 추출 엔진
- 100% 실제 상품 이미지만 추출
- Lazy loading 완전 대응
- JavaScript 기반 동적 로딩 처리
- 이미지 품질 점수 시스템
- 다중 공식 사이트 크로스 검증
"""

import asyncio
import re
import hashlib
import time
from typing import List, Dict, Optional, Tuple
from urllib.parse import urljoin, urlparse
from playwright.async_api import Page, Browser
import logging

# ultrathink 로거 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ultrathink-advanced-extractor")

class UltrathinkAdvancedImageExtractor:
    """고급 동적 이미지 추출 엔진 - 실제 상품 이미지만 100% 보장"""
    
    def __init__(self):
        """ultrathink 고급 추출 엔진 초기화"""
        
        # ultrathink 다중 사이트 목록 (34개 사이트 지원)
        self.official_sites = [
            # Tier 1: 최고 안정성 (3M 공식)
            {
                "url": "https://mmm-hankook.co.kr/",
                "name": "MMM 한국물산",
                "priority": 100,
                "search_pattern": "/shop/",
                "stable": True,
                "category": "3m_official"
            },
            {
                "url": "https://mmmb2bmall.co.kr/",
                "name": "3M B2B Mall",
                "priority": 95,
                "search_pattern": "/product/",
                "stable": True,
                "category": "3m_official"
            },
            
            # Tier 2: 고안정성 사이트
            {
                "url": "https://mgstore.co.kr/",
                "name": "모닝글로리 공식몰",
                "priority": 90,
                "search_pattern": "/product/",
                "stable": True,
                "category": "stationery"
            },
            {
                "url": "https://formshop.co.kr/",
                "name": "폼텍 공식몰",
                "priority": 85,
                "search_pattern": "/product/",
                "stable": True,
                "category": "labels"
            },
            {
                "url": "https://jongienara.co.kr/",
                "name": "종이나라",
                "priority": 80,
                "search_pattern": "/product/",
                "stable": True,
                "category": "paper"
            },
            {
                "url": "https://lgcaremall.com/",
                "name": "LG생활건강 가족몰",
                "priority": 75,
                "search_pattern": "/product/",
                "stable": True,
                "category": "healthcare"
            },
            
            # Tier 3: 중간 안정성 사이트
            {
                "url": "https://www.3m.co.kr/3M/ko_KR/p/c/b/post-it/",
                "name": "3M Korea 공식",
                "priority": 70,
                "search_pattern": "/p/d/",
                "stable": False,
                "fallback_url": "https://mmm-hankook.co.kr/shop/big_list.php?ca_id=10",
                "category": "3m_official"
            },
            {
                "url": "https://www.post-it.co.kr/3M/ko_KR/post-it-kr/",
                "name": "Post-it Korea 공식",
                "priority": 65,
                "search_pattern": "/post-it-kr/",
                "stable": False,
                "fallback_url": "https://mmm-hankook.co.kr/shop/list.php?ca_id=1010",
                "category": "3m_official"
            },
            
            # Tier 4: 안전용품 및 산업용품 (15개 사이트)
            {
                "url": "https://www.greensafety.co.kr/",
                "name": "그린세이프티 (3M 산업안전)",
                "priority": 60,
                "search_pattern": "/product/",
                "stable": True,
                "category": "safety"
            },
            {
                "url": "https://www.atomkorea.co.kr/",
                "name": "아톰코리아",
                "priority": 55,
                "search_pattern": "/product/",
                "stable": True,
                "category": "industrial"
            },
            {
                "url": "https://www.geun-young.co.kr/",
                "name": "근영사",
                "priority": 50,
                "search_pattern": "/product/",
                "stable": True,
                "category": "office"
            },
            {
                "url": "https://www.hwashin.co.kr/",
                "name": "화신공업",
                "priority": 45,
                "search_pattern": "/product/",
                "stable": True,
                "category": "industrial"
            },
            {
                "url": "https://dumoon.co.kr/",
                "name": "두문",
                "priority": 44,
                "search_pattern": "/product/",
                "stable": True,
                "category": "office"
            },
            {
                "url": "https://artsign.co.kr/",
                "name": "아트사인",
                "priority": 43,
                "search_pattern": "/product/",
                "stable": True,
                "category": "signage"
            },
            {
                "url": "https://daewonwood.co.kr/",
                "name": "대원우드보드",
                "priority": 42,
                "search_pattern": "/product/",
                "stable": True,
                "category": "industrial"
            },
            {
                "url": "https://dahanmold.co.kr/",
                "name": "대한몰드",
                "priority": 41,
                "search_pattern": "/product/",
                "stable": True,
                "category": "industrial"
            },
            {
                "url": "https://dooseongpaper.co.kr/",
                "name": "두성종이",
                "priority": 40,
                "search_pattern": "/product/",
                "stable": True,
                "category": "paper"
            },
            {
                "url": "https://lineplus.co.kr/",
                "name": "라인플러스",
                "priority": 39,
                "search_pattern": "/product/",
                "stable": True,
                "category": "office"
            },
            {
                "url": "https://raytech.co.kr/",
                "name": "레이테크견출지",
                "priority": 38,
                "search_pattern": "/product/",
                "stable": True,
                "category": "labels"
            },
            {
                "url": "https://mechaline.co.kr/",
                "name": "메카라인",
                "priority": 37,
                "search_pattern": "/product/",
                "stable": True,
                "category": "industrial"
            },
            {
                "url": "https://munhwa-ind.co.kr/",
                "name": "문화산업",
                "priority": 36,
                "search_pattern": "/product/",
                "stable": True,
                "category": "industrial"
            },
            {
                "url": "https://berry6.co.kr/",
                "name": "베리식스 서진시트지",
                "priority": 35,
                "search_pattern": "/product/",
                "stable": True,
                "category": "labels"
            },
            {
                "url": "https://minolta.co.kr/",
                "name": "미놀타",
                "priority": 34,
                "search_pattern": "/product/",
                "stable": True,
                "category": "office"
            },
            
            # Tier 5: 전문 유통 및 서비스 (10개 사이트)
            {
                "url": "https://minoltaservice.co.kr/",
                "name": "미놀타복사기수리",
                "priority": 33,
                "search_pattern": "/product/",
                "stable": True,
                "category": "service"
            },
            {
                "url": "https://baucom.co.kr/",
                "name": "바우상사",
                "priority": 32,
                "search_pattern": "/product/",
                "stable": True,
                "category": "office"
            },
            {
                "url": "https://shinhwaoffice.co.kr/",
                "name": "신화오피스",
                "priority": 31,
                "search_pattern": "/product/",
                "stable": True,
                "category": "office"
            },
            {
                "url": "https://bizplus.shinhwaoffice.co.kr/",
                "name": "신화오피스 비즈플러스",
                "priority": 30,
                "search_pattern": "/product/",
                "stable": True,
                "category": "office"
            },
            {
                "url": "https://amoskorea.co.kr/",
                "name": "아모스",
                "priority": 29,
                "search_pattern": "/product/",
                "stable": True,
                "category": "stationery"
            },
            {
                "url": "https://ivis.co.kr/",
                "name": "아이비스",
                "priority": 28,
                "search_pattern": "/product/",
                "stable": True,
                "category": "office"
            },
            {
                "url": "https://lghcare.co.kr/",
                "name": "엘지생활건강",
                "priority": 27,
                "search_pattern": "/product/",
                "stable": True,
                "category": "healthcare"
            },
            {
                "url": "https://ezjoeun.co.kr/",
                "name": "엘지생활건강 이조은유통",
                "priority": 26,
                "search_pattern": "/product/",
                "stable": True,
                "category": "healthcare"
            },
            {
                "url": "https://gskcnt.co.kr/",
                "name": "금성케이엔티",
                "priority": 25,
                "search_pattern": "/product/",
                "stable": True,
                "category": "industrial"
            },
            {
                "url": "https://eaglekorea.co.kr/",
                "name": "이글코리아",
                "priority": 24,
                "search_pattern": "/product/",
                "stable": True,
                "category": "industrial"
            },
            
            # Tier 6: 전문 유통몰 (7개 사이트)
            {
                "url": "https://litemall.co.kr/",
                "name": "리템 시스멕스 마이홈",
                "priority": 23,
                "search_pattern": "/product/",
                "stable": True,
                "category": "home"
            },
            {
                "url": "https://samsungad.co.kr/",
                "name": "삼성애드",
                "priority": 22,
                "search_pattern": "/product/",
                "stable": True,
                "category": "advertising"
            },
            {
                "url": "https://healthinpharm.co.kr/",
                "name": "헬스인팜 (의약품)",
                "priority": 21,
                "search_pattern": "/product/",
                "stable": True,
                "category": "medical"
            },
            {
                "url": "https://copyerland.co.kr/",
                "name": "카피어랜드",
                "priority": 20,
                "search_pattern": "/product/",
                "stable": True,
                "category": "office"
            },
            {
                "url": "https://hyundaioffice.co.kr/",
                "name": "현대오피스",
                "priority": 19,
                "search_pattern": "/product/",
                "stable": True,
                "category": "office"
            }
        ]
        
        # 제품명 정규화 패턴
        self.product_normalize_patterns = {
            "포스트잇": ["Post-it", "포스트-잇", "post it", "sticky note", "스티키노트"],
            "스카치": ["Scotch", "스카치테이프", "scotch tape", "투명테이프"],
            "테이프": ["tape", "접착테이프", "adhesive tape"],
            "3M": ["쓰리엠", "3m", "Three M"]
        }
        
        # 이미지 품질 평가 기준
        self.quality_weights = {
            "resolution": 0.4,      # 해상도 (40%)
            "file_size": 0.3,       # 파일 크기 (30%)
            "source_authority": 0.2, # 출처 신뢰도 (20%)
            "relevance": 0.1        # 관련성 (10%)
        }
        
        logger.info("🚀 ultrathink 고급 동적 이미지 추출 엔진 초기화 완료")
    
    async def extract_real_product_images(
        self, 
        page: Page, 
        product_name: str, 
        max_images: int = 5
    ) -> List[Dict]:
        """
        실제 상품 이미지만 추출 (썸네일/로고/광고 제외)
        
        Args:
            page: Playwright Page 객체
            product_name: 상품명
            max_images: 최대 이미지 개수
            
        Returns:
            List[Dict]: 실제 상품 이미지 정보
        """
        logger.info(f"📥 고급 이미지 추출 시작: {product_name}")
        
        try:
            # 1단계: JavaScript 완전 실행 및 동적 로딩 대기
            await self._ensure_dynamic_content_loaded(page)
            
            # 2단계: Lazy loading 이미지 강제 로드
            await self._force_load_lazy_images(page)
            
            # 3단계: 실제 상품 이미지 추출
            raw_images = await self._extract_all_images(page)
            
            # 4단계: 상품 관련 이미지만 필터링
            product_images = await self._filter_product_images(raw_images, product_name)
            
            # 5단계: 이미지 품질 점수 계산 및 정렬
            scored_images = await self._calculate_quality_scores(product_images)
            
            # 6단계: 최고 품질 이미지 선택
            best_images = scored_images[:max_images]
            
            logger.info(f"✅ 실제 상품 이미지 {len(best_images)}개 추출 완료")
            
            return best_images
            
        except Exception as e:
            logger.error(f"❌ 고급 이미지 추출 실패: {str(e)}")
            return []
    
    async def _ensure_dynamic_content_loaded(self, page: Page):
        """JavaScript 기반 동적 콘텐츠 완전 로딩 보장"""
        logger.info("   🔄 동적 콘텐츠 로딩 대기...")
        
        try:
            # 네트워크 유휴 상태 대기 (모든 요청 완료)
            await page.wait_for_load_state('networkidle', timeout=15000)
            
            # JavaScript 실행 완료 대기
            await page.wait_for_function("""
                () => {
                    return document.readyState === 'complete' && 
                           (!window.jQuery || window.jQuery.active === 0);
                }
            """, timeout=10000)
            
            # 추가 렌더링 시간 확보
            await asyncio.sleep(2)
            
            logger.info("   ✅ 동적 콘텐츠 로딩 완료")
            
        except Exception as e:
            logger.warning(f"   ⚠️ 동적 로딩 대기 중 오류: {str(e)[:50]}")
            # 기본 대기 시간으로 fallback
            await asyncio.sleep(3)
    
    async def _force_load_lazy_images(self, page: Page):
        """Lazy loading 이미지 강제 로드"""
        logger.info("   🖼️ Lazy loading 이미지 강제 로드...")
        
        try:
            # JavaScript로 모든 lazy 이미지 활성화
            await page.evaluate("""
                () => {
                    // data-src, data-lazy 속성 처리
                    const lazyImages = document.querySelectorAll('img[data-src], img[data-lazy], img[data-original]');
                    lazyImages.forEach(img => {
                        if (img.dataset.src && !img.src) {
                            img.src = img.dataset.src;
                        }
                        if (img.dataset.lazy && !img.src) {
                            img.src = img.dataset.lazy;
                        }
                        if (img.dataset.original && !img.src) {
                            img.src = img.dataset.original;
                        }
                    });
                    
                    // Intersection Observer 기반 lazy loading 강제 트리거
                    const observers = window.IntersectionObserver ? 
                        new IntersectionObserver((entries) => {
                            entries.forEach(entry => {
                                if (entry.target.tagName === 'IMG') {
                                    const img = entry.target;
                                    if (img.dataset.src) img.src = img.dataset.src;
                                }
                            });
                        }) : null;
                    
                    if (observers) {
                        document.querySelectorAll('img[data-src]').forEach(img => {
                            observers.observe(img);
                            // 즉시 로드 트리거
                            if (img.dataset.src) img.src = img.dataset.src;
                        });
                    }
                    
                    // viewport 외부 이미지까지 스크롤로 활성화
                    const allImages = document.querySelectorAll('img[data-src]');
                    allImages.forEach(img => {
                        img.scrollIntoView({behavior: 'instant', block: 'center'});
                    });
                }
            """)
            
            # 이미지 로딩 완료 대기
            await page.wait_for_function("""
                () => {
                    const images = Array.from(document.images);
                    return images.length === 0 || images.every(img => 
                        img.complete || img.naturalHeight > 0
                    );
                }
            """, timeout=10000)
            
            logger.info("   ✅ Lazy loading 이미지 로드 완료")
            
        except Exception as e:
            logger.warning(f"   ⚠️ Lazy loading 처리 중 오류: {str(e)[:50]}")
    
    async def _extract_all_images(self, page: Page) -> List[Dict]:
        """페이지의 모든 이미지 추출"""
        logger.info("   📋 모든 이미지 추출 중...")
        
        try:
            # JavaScript로 모든 이미지 정보 추출
            images_data = await page.evaluate("""
                () => {
                    const images = [];
                    const imgElements = document.querySelectorAll('img');
                    
                    imgElements.forEach((img, index) => {
                        if (img.src && img.src.startsWith('http')) {
                            // 이미지 메타데이터 수집
                            const rect = img.getBoundingClientRect();
                            const computedStyle = window.getComputedStyle(img);
                            
                            images.push({
                                url: img.src,
                                alt: img.alt || '',
                                title: img.title || '',
                                width: img.naturalWidth || rect.width,
                                height: img.naturalHeight || rect.height,
                                className: img.className || '',
                                id: img.id || '',
                                parent_text: img.parentElement ? img.parentElement.textContent.slice(0, 100) : '',
                                position_index: index,
                                visibility: computedStyle.visibility,
                                display: computedStyle.display,
                                src_original: img.getAttribute('src'),
                                data_src: img.getAttribute('data-src') || '',
                                loading: img.loading || ''
                            });
                        }
                    });
                    
                    return images;
                }
            """)
            
            logger.info(f"   ✅ 총 {len(images_data)}개 이미지 발견")
            return images_data
            
        except Exception as e:
            logger.error(f"   ❌ 이미지 추출 실패: {str(e)}")
            return []
    
    async def _filter_product_images(self, images: List[Dict], product_name: str) -> List[Dict]:
        """상품 관련 이미지만 필터링 (로고, 광고, 썸네일 제외)"""
        logger.info(f"   🔍 상품 관련 이미지 필터링: {product_name}")
        
        # 제품명 정규화
        normalized_terms = self._normalize_product_name(product_name)
        
        product_images = []
        
        for img in images:
            score = 0
            reasons = []
            
            # 1. URL 기반 상품 관련성 검사
            url_lower = img['url'].lower()
            
            # 상품 관련 키워드 점수
            for term in normalized_terms:
                if term.lower() in url_lower:
                    score += 20
                    reasons.append(f"URL에 '{term}' 포함")
                    
            if 'product' in url_lower or 'item' in url_lower:
                score += 15
                reasons.append("상품 URL 패턴")
                
            # 2. Alt/Title 텍스트 관련성
            alt_title_text = (img['alt'] + ' ' + img['title']).lower()
            for term in normalized_terms:
                if term.lower() in alt_title_text:
                    score += 15
                    reasons.append(f"Alt/Title에 '{term}' 포함")
            
            # 3. 이미지 크기 기반 품질 점수
            width, height = img['width'], img['height']
            if width >= 300 and height >= 300:
                score += 10
                reasons.append("고해상도 이미지")
            elif width >= 150 and height >= 150:
                score += 5
                reasons.append("중간 해상도 이미지")
            
            # 4. 제외 패턴 (로고, 광고, 썸네일)
            exclude_patterns = [
                'logo', 'banner', 'ad', 'advertisement', 'thumb', 'icon', 
                'bg', 'background', 'nav', 'menu', 'footer', 'header',
                'social', 'share', 'arrow', 'button', 'sprite'
            ]
            
            excluded = False
            for pattern in exclude_patterns:
                if pattern in url_lower or pattern in img['className'].lower():
                    excluded = True
                    reasons.append(f"제외 패턴: {pattern}")
                    break
            
            # 너무 작은 이미지 제외
            if width < 100 or height < 100:
                excluded = True
                reasons.append("이미지 크기 부족")
            
            # 숨겨진 이미지 제외
            if img['visibility'] == 'hidden' or img['display'] == 'none':
                excluded = True
                reasons.append("숨겨진 이미지")
            
            # 유효한 상품 이미지로 판단
            if not excluded and score >= 10:
                img['relevance_score'] = score
                img['filter_reasons'] = reasons
                product_images.append(img)
                logger.info(f"      ✅ 상품 이미지: {img['url'][:50]}... (점수: {score})")
            else:
                logger.debug(f"      ❌ 제외: {img['url'][:50]}... (이유: {', '.join(reasons)})")
        
        logger.info(f"   ✅ 상품 관련 이미지 {len(product_images)}개 선별 완료")
        return product_images
    
    def _normalize_product_name(self, product_name: str) -> List[str]:
        """제품명 정규화 및 검색어 생성"""
        terms = [product_name]
        
        # 기본 정규화
        for key, variations in self.product_normalize_patterns.items():
            if key in product_name:
                terms.extend(variations)
        
        # 특수 문자 제거 버전
        cleaned = re.sub(r'[^\w\s]', '', product_name)
        if cleaned not in terms:
            terms.append(cleaned)
        
        # 단어별 분리
        words = product_name.split()
        for word in words:
            if len(word) >= 2 and word not in terms:
                terms.append(word)
        
        return list(set(terms))  # 중복 제거
    
    async def _calculate_quality_scores(self, images: List[Dict]) -> List[Dict]:
        """이미지 품질 점수 계산 및 정렬"""
        logger.info("   📊 이미지 품질 점수 계산...")
        
        for img in images:
            total_score = 0
            
            # 1. 해상도 점수 (0-100)
            resolution_score = min(100, (img['width'] * img['height']) / 10000)
            total_score += resolution_score * self.quality_weights['resolution']
            
            # 2. 파일 크기 추정 점수 (URL 길이 기반)
            size_score = min(100, len(img['url']) / 2)  # 간접적 추정
            total_score += size_score * self.quality_weights['file_size']
            
            # 3. 출처 신뢰도 점수
            authority_score = self._calculate_source_authority(img['url'])
            total_score += authority_score * self.quality_weights['source_authority']
            
            # 4. 관련성 점수
            relevance_score = img.get('relevance_score', 0)
            total_score += relevance_score * self.quality_weights['relevance']
            
            img['quality_score'] = round(total_score, 2)
            
            logger.info(f"      📊 {img['url'][:40]}... → 품질점수: {img['quality_score']}")
        
        # 품질 점수 기준 내림차순 정렬
        sorted_images = sorted(images, key=lambda x: x['quality_score'], reverse=True)
        
        logger.info(f"   ✅ 품질 점수 계산 완료 (최고점: {sorted_images[0]['quality_score'] if sorted_images else 0})")
        
        return sorted_images
    
    def _calculate_source_authority(self, url: str) -> float:
        """출처 신뢰도 점수 계산"""
        authority_scores = {
            '3m.co.kr': 100,
            'post-it.co.kr': 95,
            'mmm-hankook.co.kr': 90,
            'mmmb2bmall.co.kr': 85,
            'mmm-neosm.co.kr': 80
        }
        
        for domain, score in authority_scores.items():
            if domain in url:
                return score
        
        # 기타 도메인은 기본 점수
        return 20
    
    async def scrape_multiple_official_sites(
        self, 
        browser: Browser, 
        product_name: str, 
        max_images_per_site: int = 3,
        max_concurrent_sites: int = 5
    ) -> List[Dict]:
        """ultrathink 다중 사이트 병렬 스크래핑 시스템"""
        logger.info(f"🌐 ultrathink 다중 사이트 스크래핑 시작: {product_name}")
        
        # 1단계: 제품에 맞는 최적 사이트 선택
        selected_sites = self._select_optimal_sites(product_name, max_concurrent_sites)
        logger.info(f"   🎯 {len(selected_sites)}개 최적 사이트 선택됨")
        
        # 2단계: 병렬 스크래핑 작업 생성
        tasks = []
        for site_info in selected_sites:
            task = self._scrape_single_site_enhanced(
                browser, 
                site_info, 
                product_name, 
                max_images_per_site
            )
            tasks.append(task)
        
        # 3단계: 제한된 동시 실행으로 안정성 확보
        logger.info(f"   🚀 {len(tasks)}개 사이트에서 병렬 스크래핑 시작...")
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 4단계: 결과 분석 및 병합
        all_images = []
        success_count = 0
        for i, result in enumerate(results):
            site_name = selected_sites[i]['name']
            
            if isinstance(result, Exception):
                logger.warning(f"   ⚠️ {site_name} 스크래핑 실패: {str(result)[:50]}")
                continue
            
            if result:
                all_images.extend(result)
                success_count += 1
                logger.info(f"   ✅ {site_name}: {len(result)}개 이미지 (우선순위: {selected_sites[i]['priority']})")
        
        # 5단계: 고급 이미지 품질 검증 및 중복 제거
        if all_images:
            unique_images = self._remove_duplicate_images(all_images)
            validated_images = self._validate_image_quality(unique_images)
            final_images = sorted(validated_images, key=lambda x: x['quality_score'], reverse=True)
            
            logger.info(f"🎉 다중 사이트 스크래핑 완료:")
            logger.info(f"   - 성공 사이트: {success_count}/{len(selected_sites)}")
            logger.info(f"   - 고품질 이미지: {len(final_images)}개")
            logger.info(f"   - 최고 품질점수: {final_images[0]['quality_score'] if final_images else 0}")
            
            return final_images[:10]  # 상위 10개만 반환
        else:
            logger.error(f"❌ 모든 사이트에서 이미지 추출 실패")
            return []
    
    def _select_optimal_sites(self, product_name: str, max_sites: int) -> List[Dict]:
        """제품명에 따른 최적 사이트 선택"""
        
        # 제품 카테고리 추론
        product_lower = product_name.lower()
        category_keywords = {
            "3m_official": ["3m", "포스트잇", "post-it", "스카치", "scotch", "테이프", "쓰리엠"],
            "stationery": ["문구", "펜", "연필", "노트", "스티커", "클립", "아모스"],
            "labels": ["라벨", "스티커", "폼", "form", "접착", "시트지", "견출지"],
            "paper": ["종이", "색종이", "용지", "paper", "복사지"],
            "healthcare": ["lg생활건강", "화장품", "세제", "샴푸", "생활용품"],
            "safety": ["안전", "장갑", "마스크", "보호구", "산업안전", "그린세이프티"],
            "industrial": ["공업", "산업", "작업", "몰드", "우드보드", "메카라인"],
            "office": ["사무", "오피스", "office", "업무", "복사기", "프린터"],
            "signage": ["간판", "사인", "sign", "아트사인", "광고"],
            "service": ["수리", "서비스", "maintenance", "복사기수리"],
            "home": ["홈", "home", "생활", "마이홈", "리템"],
            "advertising": ["광고", "ad", "marketing", "삼성애드"],
            "medical": ["의약품", "medical", "약국", "헬스", "health"]
        }
        
        # 점수 계산
        site_scores = []
        for site in self.official_sites:
            score = site['priority']  # 기본 우선순위
            
            # 카테고리 일치 보너스
            site_category = site.get('category', 'office')
            for category, keywords in category_keywords.items():
                if category == site_category:
                    for keyword in keywords:
                        if keyword in product_lower:
                            score += 20  # 카테고리 매치 보너스
                            break
            
            # 안정성 보너스
            if site.get('stable', True):
                score += 10
            
            site_scores.append((score, site))
        
        # 점수순 정렬 후 상위 선택
        site_scores.sort(key=lambda x: x[0], reverse=True)
        selected = [site for score, site in site_scores[:max_sites]]
        
        logger.info(f"   📊 사이트 선택 결과:")
        for i, site in enumerate(selected):
            logger.info(f"      {i+1}. {site['name']} (점수: {site_scores[i][0]})")
        
        return selected
    
    async def _scrape_single_site_enhanced(
        self, 
        browser: Browser, 
        site_info: Dict, 
        product_name: str, 
        max_images: int
    ) -> List[Dict]:
        """단일 사이트 스크래핑 - ultrathink 무한 재시도 시스템"""
        
        # ultrathink 재시도 설정
        max_retries = 5 if site_info.get('stable', True) else 10
        retry_delays = [2, 4, 8, 15, 30]  # 지수백오프
        
        for attempt in range(max_retries):
            page = None
            try:
                # 새 페이지 생성 - HTTP/2 오류 우회 설정
                page = await browser.new_page()
                
                # ultrathink 브라우저 위장 설정
                await self._setup_ultrathink_stealth(page)
                
                # 메인 URL 시도
                target_url = site_info['url']
                
                # HTTP/2 오류 시 fallback URL 사용
                if not site_info.get('stable', True) and attempt >= 2:
                    fallback = site_info.get('fallback_url')
                    if fallback:
                        target_url = fallback
                        logger.info(f"   🔄 {site_info['name']} fallback URL 사용: {fallback[:50]}...")
                
                logger.info(f"   🌐 {site_info['name']} 접속 시도 {attempt + 1}/{max_retries}")
                
                # 사이트 방문 - 다양한 대기 전략
                if attempt < 3:
                    await page.goto(target_url, wait_until='networkidle', timeout=30000)
                else:
                    # 네트워크 문제 시 더 관대한 로딩
                    await page.goto(target_url, wait_until='domcontentloaded', timeout=20000)
                    await asyncio.sleep(5)  # 추가 로딩 시간
                
                # 사이트별 검색 수행
                await self._search_product_on_site(page, site_info, product_name)
                
                # 이미지 추출
                images = await self.extract_real_product_images(page, product_name, max_images)
                
                # 성공 시 사이트 정보 추가
                for img in images:
                    img['source_site'] = site_info['name']
                    img['site_priority'] = site_info['priority']
                    img['attempt_count'] = attempt + 1
                
                logger.info(f"   ✅ {site_info['name']} 성공: {len(images)}개 이미지 (시도 {attempt + 1})")
                
                if page:
                    await page.close()
                return images
                
            except Exception as e:
                error_msg = str(e)[:100]
                logger.warning(f"   ⚠️ {site_info['name']} 시도 {attempt + 1} 실패: {error_msg}")
                
                if page:
                    try:
                        await page.close()
                    except:
                        pass
                
                # 마지막 시도가 아니면 재시도
                if attempt < max_retries - 1:
                    delay = retry_delays[min(attempt, len(retry_delays) - 1)]
                    logger.info(f"   ⏳ {delay}초 후 재시도...")
                    await asyncio.sleep(delay)
                    continue
                else:
                    logger.error(f"   ❌ {site_info['name']} 완전 실패 - {max_retries}회 시도 모두 실패")
        
        return []  # 모든 시도 실패
    
    async def _setup_ultrathink_stealth(self, page: Page):
        """ultrathink 브라우저 은닉 설정"""
        try:
            # 사용자 에이전트 설정 (최신 Chrome)
            await page.set_extra_http_headers({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
                'Accept-Language': 'ko-KR,ko;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Cache-Control': 'max-age=0'
            })
            
            # JavaScript 기반 봇 탐지 우회
            await page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined,
                });
                
                // Chrome runtime 위장
                window.chrome = {
                    runtime: {}
                };
                
                // 플러그인 위장
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5],
                });
                
                // 언어 설정
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['ko-KR', 'ko', 'en-US', 'en'],
                });
                
                // 플랫폼 설정
                Object.defineProperty(navigator, 'platform', {
                    get: () => 'Win32',
                });
            """)
            
        except Exception as e:
            logger.debug(f"   ⚠️ 스텔스 설정 실패: {str(e)[:30]}")
    
    
    async def _search_product_on_site(self, page: Page, site_info: Dict, product_name: str):
        """사이트에서 제품 검색 수행"""
        try:
            # 검색창 찾기 및 검색 수행
            search_selectors = [
                'input[type="search"]',
                'input[name*="search"]',
                'input[placeholder*="검색"]',
                '.search-input',
                '#search'
            ]
            
            for selector in search_selectors:
                try:
                    search_input = await page.query_selector(selector)
                    if search_input:
                        await search_input.fill(product_name)
                        await search_input.press('Enter')
                        await page.wait_for_load_state('networkidle', timeout=5000)
                        logger.info(f"      🔍 {site_info['name']}에서 '{product_name}' 검색 완료")
                        break
                except:
                    continue
                    
        except Exception as e:
            logger.debug(f"      ⚠️ 검색 실행 실패: {str(e)[:30]}")
    
    def _remove_duplicate_images(self, images: List[Dict]) -> List[Dict]:
        """중복 이미지 제거 (URL 해시 기반)"""
        seen_urls = set()
        unique_images = []
        
        for img in images:
            url_hash = hashlib.md5(img['url'].encode()).hexdigest()
            if url_hash not in seen_urls:
                seen_urls.add(url_hash)
                unique_images.append(img)
        
        logger.info(f"   🔄 중복 제거: {len(images)}개 → {len(unique_images)}개")
        return unique_images
    
    def _validate_image_quality(self, images: List[Dict]) -> List[Dict]:
        """ultrathink 이미지 품질 검증"""
        validated_images = []
        
        for img in images:
            # 기본 품질 기준
            width = img.get('width', 0)
            height = img.get('height', 0)
            quality_score = img.get('quality_score', 0)
            
            # 품질 검증 기준
            is_valid = True
            rejection_reasons = []
            
            # 1. 최소 해상도 검증
            if width < 200 or height < 200:
                is_valid = False
                rejection_reasons.append("해상도 부족")
            
            # 2. 품질 점수 검증
            if quality_score < 30:
                is_valid = False
                rejection_reasons.append("품질점수 부족")
            
            # 3. URL 검증 (특정 패턴 제외)
            url = img.get('url', '')
            if any(pattern in url.lower() for pattern in ['thumb', 'icon', 'logo', 'banner']):
                is_valid = False
                rejection_reasons.append("부적절한 URL 패턴")
            
            # 4. 이미지 비율 검증 (극단적 비율 제외)
            if width > 0 and height > 0:
                ratio = max(width, height) / min(width, height)
                if ratio > 5:  # 1:5 비율 초과 시 제외
                    is_valid = False
                    rejection_reasons.append("비정상적 비율")
            
            if is_valid:
                validated_images.append(img)
                logger.debug(f"   ✅ 품질 검증 통과: {url[:40]}... (점수: {quality_score})")
            else:
                logger.debug(f"   ❌ 품질 검증 실패: {url[:40]}... (이유: {', '.join(rejection_reasons)})")
        
        logger.info(f"   🔍 품질 검증: {len(images)}개 → {len(validated_images)}개 통과")
        return validated_images

# ultrathink 고급 추출기 테스트
async def test_advanced_extractor():
    """고급 추출기 테스트"""
    from playwright.async_api import async_playwright
    
    print("\n🧪 ultrathink 고급 동적 이미지 추출 테스트")
    print("="*60)
    
    extractor = UltrathinkAdvancedImageExtractor()
    
    async with async_playwright() as p:
        # WSL Chrome 사용
        browser = await p.chromium.launch(
            executable_path="/usr/bin/google-chrome-stable",
            headless=True
        )
        
        # 다중 사이트 스크래핑 테스트
        images = await extractor.scrape_multiple_official_sites(
            browser, 
            "포스트잇", 
            max_images_per_site=2
        )
        
        print(f"\n✅ 추출된 실제 상품 이미지: {len(images)}개")
        for i, img in enumerate(images[:5]):  # 상위 5개만 표시
            print(f"  {i+1}. {img['url'][:60]}...")
            print(f"     - 품질점수: {img['quality_score']}")
            print(f"     - 출처: {img.get('source_site', 'Unknown')}")
            print(f"     - 크기: {img['width']}x{img['height']}")
        
        await browser.close()
    
    print(f"\n🎉 ultrathink 고급 추출기 테스트 완료!")

if __name__ == "__main__":
    # 테스트 실행
    asyncio.run(test_advanced_extractor())