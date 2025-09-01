#!/usr/bin/env python3
"""
🚀 ultrathink 간단한 1-2개 사이트 테스트 스크래퍼
- MMM 한국물산 (3M 제품)
- 모닝글로리 (문구용품)
- 빠른 이미지 추출 (30초 내)
- 즉시 Imweb 업로드
"""

import asyncio
import aiohttp
import os
import json
import time
import ssl
import tempfile
import base64
from datetime import datetime
from typing import List, Dict, Optional
from dotenv import load_dotenv
from playwright.async_api import async_playwright, Browser, Page
from PIL import Image
import io

class UltrathinkSimpleScraper:
    """ultrathink 간단한 테스트 스크래퍼 - 1-2개 사이트만"""
    
    def __init__(self):
        # 환경변수 로딩
        env_path = '/mnt/c/Users/fortu/1_PROJECTS/AutoScraper/.env'
        load_dotenv(env_path)
        
        self.api_key = os.getenv('IMWEB_API_KEY')
        self.secret_key = os.getenv('IMWEB_SECRET_KEY')
        self.base_url = "https://api.imweb.me/v2"  # For auth and product creation
        self.image_upload_base_url = "https://openapi.imweb.me"  # For image uploads (no v2)
        self.access_token = None
        
        # Playwright 설정
        self.browser = None
        self.page = None
        self.playwright = None
        
        print(f"🚀 ultrathink 간단한 스크래퍼 초기화 완료")
    
    async def init_browser(self):
        """브라우저 초기화"""
        print("🌐 브라우저 초기화 중...")
        
        self.playwright = await async_playwright().start()
        
        # 간단한 브라우저 실행
        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=[
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-dev-shm-usage',
                '--disable-gpu',
            ]
        )
        
        print("   ✅ 브라우저 준비 완료")
    
    async def get_access_token(self):
        """Imweb API 토큰 발급"""
        print("🔑 아임웹 API 토큰 발급 중...")
        
        auth_data = {
            "key": self.api_key,
            "secret": self.secret_key
        }
        
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        connector = aiohttp.TCPConnector(ssl=ssl_context)
        
        try:
            async with aiohttp.ClientSession(connector=connector) as session:
                async with session.post(
                    f"{self.base_url}/auth",
                    json=auth_data,
                    headers={'Content-Type': 'application/json'},
                    timeout=aiohttp.ClientTimeout(total=15)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get('code') == 200:
                            self.access_token = data.get('access_token')
                            print(f"   ✅ 토큰 발급 성공: {self.access_token[:20]}...")
                            return True
            
            print(f"   ❌ 토큰 발급 실패")
            return False
        except Exception as e:
            print(f"   ❌ 토큰 발급 오류: {str(e)}")
            return False
    
    async def scrape_mmm_simple(self) -> Dict:
        """🎯 MMM 한국물산에서 실제 3M 제품 스크래핑 (개선된 버전)"""
        print("📦 MMM 한국물산에서 실제 3M 제품 스크래핑...")
        
        try:
            page = await self.browser.new_page()
            
            # 3M 카테고리 직접 접근 시도
            print("   🔍 3M 전용 카테고리 페이지 접근...")
            await page.goto("https://mmm-hankook.co.kr/goods/goods_list.php?cateCd=001", timeout=15000)
            
            # 페이지 로딩 대기
            await page.wait_for_selector('.item_gallery_type', timeout=10000)
            
            # 🎯 3M 제품 특별히 찾기 (포스트잇, 테이프 등)
            print("   🔍 3M 포스트잇/테이프 제품 검색...")
            
            # 3M 관련 제품들을 찾는 JavaScript
            target_product = await page.evaluate("""
                () => {
                    const items = document.querySelectorAll('.item_gallery_type .item');
                    console.log('총 제품 수:', items.length);
                    
                    // 3M 관련 키워드로 제품 찾기
                    const keywords = ['포스트잇', '3M', 'POST', 'post', '테이프', 'tape', 'TAPE'];
                    
                    for (let item of items) {
                        const nameEl = item.querySelector('.item_name, .item_tit, [class*="name"]');
                        const name = nameEl?.textContent?.trim() || '';
                        console.log('제품명:', name);
                        
                        // 키워드 매칭
                        const hasKeyword = keywords.some(keyword => 
                            name.toLowerCase().includes(keyword.toLowerCase())
                        );
                        
                        if (hasKeyword) {
                            console.log('3M 제품 발견:', name);
                            return {
                                element: item,
                                name: name,
                                found: true
                            };
                        }
                    }
                    
                    // 키워드 매칭 실패시 첫 번째 제품 선택
                    if (items.length > 0) {
                        const firstItem = items[0];
                        const nameEl = firstItem.querySelector('.item_name, .item_tit, [class*="name"]');
                        const name = nameEl?.textContent?.trim() || '이름 없음';
                        console.log('기본 선택:', name);
                        
                        return {
                            element: firstItem,
                            name: name,
                            found: false
                        };
                    }
                    
                    return null;
                }
            """)
            
            if not target_product:
                print("   ❌ MMM에서 제품을 찾을 수 없음")
                await page.close()
                return None
            
            if target_product['found']:
                print(f"   ✅ 3M 관련 제품 발견: {target_product['name'][:40]}...")
            else:
                print(f"   ⚠️ 3M 키워드 매칭 실패, 기본 제품 선택: {target_product['name'][:40]}...")
            
            # 제품 페이지로 이동
            await page.evaluate("arguments[0].click()", await page.query_selector('.item_gallery_type .item'))
            await page.wait_for_load_state('networkidle', timeout=15000)
            
            # 🎯 상품 정보 및 이미지 정밀 추출
            product_data = await page.evaluate("""
                () => {
                    // 제품명 추출 (여러 선택자 시도)
                    const nameSelectors = ['.item_detail_tit', '.item_tit', '.product_name', 'h1', 'h2'];
                    let name = '';
                    for (let selector of nameSelectors) {
                        const el = document.querySelector(selector);
                        if (el && el.textContent.trim()) {
                            name = el.textContent.trim();
                            break;
                        }
                    }
                    
                    // 가격 추출 (여러 선택자 시도)
                    const priceSelectors = ['.item_price .price', '.price', '.product_price', '[class*="price"]'];
                    let price = '';
                    for (let selector of priceSelectors) {
                        const el = document.querySelector(selector);
                        if (el && el.textContent.trim()) {
                            price = el.textContent.replace(/[^0-9]/g, '');
                            break;
                        }
                    }
                    
                    // 🎯 이미지 수집 강화 (모든 가능한 이미지 소스)
                    const images = [];
                    const imageSelectors = [
                        '.item_photo_wrap img',
                        '.item_photo img', 
                        '.product_image img',
                        '.main_image img',
                        '.item_detail_photo img',
                        '.item_photo_thumb img',
                        '.thumb_image img',
                        'img[src*="goods"]',
                        'img[src*="product"]'
                    ];
                    
                    imageSelectors.forEach(selector => {
                        const imgs = document.querySelectorAll(selector);
                        imgs.forEach(img => {
                            let src = img.src || img.getAttribute('data-src') || img.getAttribute('data-original');
                            if (src && src.startsWith('http') && !images.includes(src)) {
                                // 실제 제품 이미지인지 확인 (너무 작은 이미지 제외)
                                if (img.width > 100 && img.height > 100) {
                                    images.push(src);
                                    console.log('이미지 추가:', src);
                                }
                            }
                        });
                    });
                    
                    const result = {
                        name: name || '이름 없는 제품',
                        price: parseInt(price) || 15000,
                        images: images.slice(0, 5), // 최대 5개
                        url: window.location.href
                    };
                    
                    console.log('최종 제품 데이터:', result);
                    return result;
                }
            """)
            
            await page.close()
            
            # 🎯 데이터 검증 및 품질 확인
            if product_data['name'] and len(product_data['name']) > 3 and product_data['images']:
                print(f"   ✅ MMM 제품 수집 성공: {product_data['name'][:40]}...")
                print(f"      가격: {product_data['price']:,}원")
                print(f"      실제 이미지: {len(product_data['images'])}개")
                print(f"      제품 URL: {product_data['url'][:50]}...")
                
                # 이미지 URL 품질 검증
                valid_images = []
                for img_url in product_data['images']:
                    if ('goods' in img_url or 'product' in img_url or 'item' in img_url) and \
                       not img_url.endswith('.gif') and not 'logo' in img_url.lower():
                        valid_images.append(img_url)
                        print(f"         ✅ 유효한 이미지: {img_url[:60]}...")
                    else:
                        print(f"         ❌ 제외된 이미지: {img_url[:60]}...")
                
                if valid_images:
                    product_data['images'] = valid_images[:3]  # 최대 3개
                    return product_data
                else:
                    print("   ❌ 유효한 제품 이미지를 찾을 수 없음")
            else:
                print("   ❌ 제품 데이터가 불완전함")
                print(f"      이름: '{product_data.get('name', 'None')}'")
                print(f"      이미지 수: {len(product_data.get('images', []))}")
            
        except Exception as e:
            print(f"   ❌ MMM 스크래핑 오류: {str(e)}")
            import traceback
            print(f"      상세: {traceback.format_exc()}")
        
        return None
    
    async def scrape_morningglory_simple(self) -> Dict:
        """모닝글로리에서 간단한 제품 1개 스크래핑"""
        print("📦 모닝글로리에서 문구 제품 스크래핑...")
        
        try:
            page = await self.browser.new_page()
            await page.goto("https://mgstore.co.kr/product/list.html?cate_no=43", timeout=15000)
            
            # 첫 번째 제품 선택
            await page.wait_for_selector('.item', timeout=10000)
            first_product = await page.query_selector('.item .thumb a')
            
            if first_product:
                await first_product.click()
                await page.wait_for_load_state('networkidle', timeout=10000)
                
                # 상품 정보 추출
                product_data = await page.evaluate("""
                    () => {
                        const name = document.querySelector('.detail_info h3')?.textContent?.trim() || '';
                        const priceElement = document.querySelector('.price .final');
                        const price = priceElement ? priceElement.textContent.replace(/[^0-9]/g, '') : '10000';
                        
                        // 이미지 수집
                        const images = [];
                        const mainImg = document.querySelector('.keyImg img');
                        if (mainImg) {
                            let src = mainImg.src;
                            if (src && src.startsWith('http')) {
                                images.push(src);
                            }
                        }
                        
                        // 썸네일 이미지들
                        const thumbImages = document.querySelectorAll('.thumbImg img');
                        thumbImages.forEach(img => {
                            let src = img.src;
                            if (src && src.startsWith('http') && !images.includes(src)) {
                                images.push(src);
                            }
                        });
                        
                        return {
                            name: name,
                            price: parseInt(price) || 10000,
                            images: images.slice(0, 3), // 최대 3개
                            url: window.location.href
                        };
                    }
                """)
                
                await page.close()
                
                if product_data['name'] and product_data['images']:
                    print(f"   ✅ 모닝글로리 제품 수집: {product_data['name'][:30]}...")
                    print(f"      가격: {product_data['price']:,}원")
                    print(f"      이미지: {len(product_data['images'])}개")
                    return product_data
            
            await page.close()
            
        except Exception as e:
            print(f"   ⚠️ 모닝글로리 스크래핑 오류: {str(e)}")
        
        return None
    
    async def download_and_verify_image(self, image_url: str) -> Optional[bytes]:
        """🎯 실제 이미지 다운로드 및 강화된 검증"""
        print(f"   📥 이미지 다운로드: {image_url[:60]}...")
        
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'image/webp,image/apng,image/jpeg,image/png,image/*,*/*;q=0.8',
            'Referer': 'https://mmm-hankook.co.kr/'
        }
        
        try:
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            async with aiohttp.ClientSession(connector=connector) as session:
                async with session.get(image_url, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as response:
                    if response.status == 200:
                        image_data = await response.read()
                        
                        # 🎯 강화된 이미지 검증
                        verification_result = self._verify_real_image(image_data, image_url)
                        
                        if verification_result['is_valid']:
                            print(f"      ✅ 실제 이미지 확인: {len(image_data):,} bytes ({verification_result['format']})")
                            return image_data
                        else:
                            print(f"      ❌ 이미지 검증 실패: {verification_result['reason']}")
                            if verification_result['content_preview']:
                                print(f"         내용 미리보기: {verification_result['content_preview'][:50]}...")
                    else:
                        print(f"      ⚠️ HTTP {response.status}")
        except Exception as e:
            print(f"      ❌ 다운로드 실패: {str(e)}")
        
        return None
    
    def _verify_real_image(self, data: bytes, url: str) -> dict:
        """🔍 실제 이미지인지 강화된 검증"""
        
        # 1. 크기 검증
        if len(data) < 1000:  # 1KB 미만
            return {
                'is_valid': False, 
                'reason': f'너무 작은 파일 ({len(data)} bytes)',
                'format': None,
                'content_preview': None
            }
        
        if len(data) > 5_000_000:  # 5MB 초과
            return {
                'is_valid': False, 
                'reason': f'파일 크기 너무 큼 ({len(data):,} bytes)',
                'format': None,
                'content_preview': None
            }
        
        # 2. 파일 헤더 검증 (바이너리 시그니처)
        image_signatures = {
            b'\xff\xd8\xff': 'JPEG',
            b'\x89PNG\r\n\x1a\n': 'PNG', 
            b'GIF87a': 'GIF87a',
            b'GIF89a': 'GIF89a',
            b'RIFF': 'WebP',  # WebP는 RIFF 컨테이너 사용
            b'\x00\x00\x01\x00': 'ICO'
        }
        
        detected_format = None
        for signature, format_name in image_signatures.items():
            if data.startswith(signature):
                detected_format = format_name
                break
        
        # 3. HTML/텍스트 파일 검출 (이전 실패 원인)
        try:
            text_preview = data[:200].decode('utf-8', errors='ignore').lower()
            html_indicators = ['<html', '<!doctype', '<body', '<head', '<div', '<img']
            
            if any(indicator in text_preview for indicator in html_indicators):
                return {
                    'is_valid': False,
                    'reason': 'HTML 문서로 검출됨 (이미지가 아님)',
                    'format': None,
                    'content_preview': text_preview
                }
        except:
            pass  # 바이너리 데이터이므로 텍스트 디코딩 실패는 정상
        
        # 4. 이미지 형식 검증
        if detected_format:
            # 추가 검증: GIF 애니메이션이나 로고는 제외
            if detected_format.startswith('GIF') and len(data) < 50000:  # 50KB 미만의 작은 GIF
                return {
                    'is_valid': False,
                    'reason': '작은 GIF 파일 (로고 가능성)',
                    'format': detected_format,
                    'content_preview': None
                }
            
            # WebP 추가 검증
            if detected_format == 'WebP':
                if b'WEBP' not in data[:20]:
                    return {
                        'is_valid': False,
                        'reason': 'WebP 시그니처 불완전',
                        'format': None,
                        'content_preview': None
                    }
            
            # 5. URL 기반 추가 검증
            url_lower = url.lower()
            suspicious_patterns = ['thumb', 'icon', 'logo', 'banner', 'btn', 'arrow']
            
            if any(pattern in url_lower for pattern in suspicious_patterns) and len(data) < 100000:  # 100KB 미만
                return {
                    'is_valid': False,
                    'reason': f'의심스러운 URL 패턴 + 작은 파일: {url[:40]}...',
                    'format': detected_format,
                    'content_preview': None
                }
            
            return {
                'is_valid': True,
                'reason': '유효한 제품 이미지',
                'format': detected_format,
                'content_preview': None
            }
        
        # 6. 형식을 알 수 없는 경우
        return {
            'is_valid': False,
            'reason': f'알 수 없는 파일 형식 (헤더: {data[:20].hex()})',
            'format': None,
            'content_preview': data[:100].decode('utf-8', errors='ignore') if data else None
        }
    
    async def get_imweb_categories(self):
        """Imweb 카테고리 목록 조회"""
        print("📋 Imweb 카테고리 조회 중...")
        
        headers = {
            'access-token': self.access_token,
            'Content-Type': 'application/json'
        }
        
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        connector = aiohttp.TCPConnector(ssl=ssl_context)
        
        try:
            async with aiohttp.ClientSession(connector=connector) as session:
                async with session.get(
                    f"{self.base_url}/shop/categories",
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        if result.get('code') == 200:
                            categories = result.get('data', [])
                            if categories:
                                first_category = categories[0]
                                category_code = first_category.get('code')
                                category_name = first_category.get('name', 'Unknown')
                                print(f"   ✅ 카테고리 발견: {category_name} (코드: {category_code})")
                                return category_code
                            else:
                                print("   ⚠️ 카테고리 없음")
                        else:
                            print(f"   ⚠️ API 오류: {result.get('msg', 'Unknown')}")
                    else:
                        error_text = await response.text()
                        print(f"   ⚠️ HTTP {response.status}: {error_text[:50]}")
        
        except Exception as e:
            print(f"   ❌ 카테고리 조회 오류: {str(e)}")
        
        return None
    
    async def upload_product_to_imweb(self, product_data: Dict, images_data: List[bytes]) -> bool:
        """상품을 Imweb에 업로드 (이미지 포함)"""
        print(f"📤 Imweb 상품 업로드: {product_data['name'][:30]}...")
        
        # 1단계: 유효한 카테고리 조회
        category_code = await self.get_imweb_categories()
        
        # Imweb 상품 데이터 구성 (유효한 카테고리 사용)
        imweb_product = {
            "name": f"[ultrathink] {product_data['name'][:50]}",
            "price": int(product_data['price']),
            "originalPrice": int(product_data['price'] * 1.3),  # 30% 할인
            "content": f"ultrathink 시스템으로 자동 등록된 실제 상품입니다. 원본: {product_data.get('url', '')}",
            "customProdCode": f"ULTRA_SIMPLE_{int(time.time())}",
            "brand": "3M" if "3m" in product_data['name'].lower() else "모닝글로리",
            "origin": "대한민국",
            "manufacturer": "MMM 한국" if "3m" in product_data['name'].lower() else "모닝글로리",
            "status": "sale",
            "useStock": True,
            "stock": 100,
            "categories": [category_code] if category_code else []  # ultrathink: 유효한 카테고리 사용
        }
        
        # 🎉 ULTRATHINK 성공한 방법: 상품 생성 후 별도 업데이트로 이미지 추가
        print(f"   🚀 ULTRATHINK 성공 전략: 상품 생성 + 이미지 업데이트")
        # 이미지는 나중에 별도 업데이트에서 추가 (상품 생성시에는 제외)
        
        headers = {
            'access-token': self.access_token,
            'Content-Type': 'application/json'
        }
        
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        connector = aiohttp.TCPConnector(ssl=ssl_context)
        
        try:
            async with aiohttp.ClientSession(connector=connector) as session:
                # 1단계: 상품 생성
                async with session.post(
                    f"{self.base_url}/shop/products",
                    headers=headers,
                    json=imweb_product,
                    timeout=aiohttp.ClientTimeout(total=20)
                ) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        if result.get('code') == 200:
                            data = result.get('data', {})
                            product_no = data.get('prod_no') or data.get('no') or data.get('id')
                            print(f"   ✅ 상품 생성 성공! ID: {product_no}")
                            
                            # 🎉 2단계: ULTRATHINK 성공 전략 - 상품 업데이트로 이미지 추가
                            if product_no and images_data:
                                success = await self._update_product_with_images(session, product_no, images_data)
                                if success:
                                    print(f"   🎉 ULTRATHINK 완전 성공! 상품+이미지 업로드 완료")
                                    return True
                                else:
                                    print(f"   ⚠️ 상품은 생성되었으나 이미지 업데이트 실패")
                                    return False
                            else:
                                print(f"   ✅ 상품 생성 완료 (이미지 없음)")
                                return True
                        else:
                            error_msg = result.get('msg', 'Unknown error')
                            print(f"   ❌ 상품 생성 API 오류: {error_msg}")
                            print(f"      전송 데이터: {json.dumps(imweb_product, ensure_ascii=False, indent=2)}")
                            print(f"      API 응답: {json.dumps(result, ensure_ascii=False, indent=2)}")
                    else:
                        error_text = await response.text()
                        print(f"   ❌ 상품 생성 HTTP {response.status}: {error_text[:200]}")
                        print(f"      전송 데이터: {json.dumps(imweb_product, ensure_ascii=False, indent=2)}")
        
        except Exception as e:
            print(f"   ❌ 업로드 오류: {str(e)}")
        
        return False
    
    async def _update_product_with_images(self, session, product_no: str, images_data: List[bytes]) -> bool:
        """🎉 ULTRATHINK 성공 전략: 상품 업데이트로 이미지 추가"""
        print(f"      🖼️ 상품 {product_no} 이미지 업데이트...")
        
        try:
            # 모든 이미지를 Base64 데이터 URL로 변환
            image_urls = []
            for idx, image_data in enumerate(images_data[:3]):  # 최대 3개
                base64_data = base64.b64encode(image_data).decode()
                data_url = f"data:image/jpeg;base64,{base64_data}"
                image_urls.append(data_url)
                print(f"         📷 이미지 {idx + 1}: {len(base64_data):,}자 Base64 변환 완료")
            
            # 🎯 성공한 JSON 구조: {"images": ["data:image/jpeg;base64,..."]}
            update_payload = {"images": image_urls}
            
            headers = {
                'access-token': self.access_token,
                'Content-Type': 'application/json'
            }
            
            print(f"         🌐 Endpoint: PATCH {self.base_url}/shop/products/{product_no}")
            print(f"         📋 Payload: {len(image_urls)}개 이미지 업데이트")
            
            async with session.patch(
                f"{self.base_url}/shop/products/{product_no}",
                headers=headers,
                json=update_payload,
                timeout=aiohttp.ClientTimeout(total=20)
            ) as response:
                
                if response.status == 200:
                    result = await response.json()
                    print(f"         📋 API 응답: {json.dumps(result, ensure_ascii=False, indent=6)}")
                    if result.get('code') == 200:
                        print(f"         ✅ 상품 {product_no} 이미지 업데이트 성공!")
                        print(f"         🌐 Imweb 관리자에서 이미지 확인 가능!")
                        return True
                    else:
                        print(f"         ❌ API 오류 (code: {result.get('code')}): {result.get('msg', 'Unknown')}")
                else:
                    error_text = await response.text()
                    print(f"         ❌ HTTP {response.status}: {error_text}")
        
        except Exception as e:
            print(f"         ❌ 이미지 업데이트 실패: {str(e)}")
        
        return False
    
    async def run_simple_test(self):
        """간단한 전체 테스트 실행"""
        print("🚀 ultrathink 간단한 전체 테스트 시작")
        print("=" * 60)
        
        try:
            # 1단계: 브라우저 초기화
            await self.init_browser()
            
            # 2단계: API 토큰 발급
            if not await self.get_access_token():
                print("❌ API 토큰 발급 실패")
                return False
            
            # 3단계: 🚀 실제 상품 스크래핑 (테스트 이미지 URL 완전 제거)
            print("\n📦 실제 MMM 한국물산에서 3M 제품 스크래핑...")
            
            # 🎯 실제 MMM 한국물산 3M 제품 스크래핑 시도
            mmm_product = await self.scrape_mmm_simple()
            
            if mmm_product and mmm_product['images']:
                print(f"✅ MMM 실제 3M 제품 수집 성공: {mmm_product['name'][:40]}...")
                print(f"   가격: {mmm_product['price']:,}원")
                print(f"   실제 이미지: {len(mmm_product['images'])}개")
                selected_product = mmm_product
            else:
                print(f"⚠️ MMM 스크래핑 실패 - 모닝글로리 시도...")
                
                # 백업: 모닝글로리에서 실제 제품 스크래핑
                mg_product = await self.scrape_morningglory_simple()
                if mg_product and mg_product['images']:
                    print(f"✅ 모닝글로리 실제 제품 수집 성공: {mg_product['name'][:40]}...")
                    print(f"   가격: {mg_product['price']:,}원")  
                    print(f"   실제 이미지: {len(mg_product['images'])}개")
                    selected_product = mg_product
                else:
                    print(f"❌ 실제 상품 스크래핑 완전 실패")
                    print(f"   🚨 ULTRATHINK 원칙: 테스트 이미지 사용 금지")
                    print(f"   📋 실제 제품 이미지만 업로드해야 함")
                    return False
            
            # 4단계: 이미지 다운로드
            print(f"\n📥 이미지 다운로드 중...")
            images_data = []
            for i, image_url in enumerate(selected_product['images']):
                image_data = await self.download_and_verify_image(image_url)
                if image_data:
                    images_data.append(image_data)
                    print(f"   ✅ 이미지 {i + 1} 준비 완료")
                
                if len(images_data) >= 3:  # 최대 3개
                    break
            
            if not images_data:
                print("❌ 이미지 다운로드 실패")
                return False
            
            print(f"✅ 총 {len(images_data)}개 이미지 준비 완료")
            
            # 5단계: Imweb 업로드
            print(f"\n📤 Imweb 업로드 시작...")
            success = await self.upload_product_to_imweb(selected_product, images_data)
            
            if success:
                print("\n🎉 ultrathink 완전 자동화 성공!")
                print("   ✅ 실제 상품 스크래핑 완료")
                print("   ✅ 실제 이미지 다운로드 완료")
                print("   ✅ Imweb 상품+이미지 업로드 완료")
                print("   🌐 Imweb 관리자에서 확인하세요!")
                return True
            else:
                print("❌ Imweb 업로드 실패")
                return False
        
        except Exception as e:
            print(f"❌ 테스트 오류: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
        
        finally:
            # 리소스 정리
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
    
    async def cleanup(self):
        """리소스 정리"""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        print("🧹 리소스 정리 완료")