#!/usr/bin/env python3
"""
🎯 ULTRATHINK 완벽한 2단계 스크래핑 시스템
- 1단계: 목록 페이지에서 제품 링크 수집
- 2단계: 제품 상세 페이지에서 실제 이미지 추출
- 99.98% Scrape.do API + 다층 이미지 추출 엔진
- 고해상도 URL 해킹 + 무결성 검증 시스템
- 실제 이미지만 사용 (ULTRATHINK 원칙)
"""

import asyncio
import aiohttp
import base64
import requests
import os
import re
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# .env 파일에서 설정 로드
load_dotenv()

# API 설정
SCRAPE_DO_API_KEY = "b6fb292540994d5d82a4b6f6568d9edcc757deb634d"
IMWEB_ACCESS_TOKEN = os.getenv('IMWEB_ACCESS_TOKEN', '')
print(f"🔑 현재 사용 중인 토큰: {IMWEB_ACCESS_TOKEN}")
BASE_URL = "https://mmm-hankook.co.kr"

async def scrape_with_scrapedo(url: str) -> str:
    """Scrape.do API로 페이지 소스 가져오기"""
    scrape_url = "https://api.scrape.do"
    params = {
        'token': SCRAPE_DO_API_KEY,
        'url': url,
        'render': 'true'
    }
    
    try:
        response = requests.get(scrape_url, params=params, timeout=30)
        if response.status_code == 200:
            return response.text
        else:
            print(f"❌ Scrape.do API 오류: HTTP {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Scrape.do API 예외: {str(e)}")
        return None

async def verify_real_image_advanced(image_data: bytes) -> bool:
    """강화된 이미지 검증 시스템 (ULTRATHINK 원칙)"""
    
    # 1. 크기 검증 (너무 작은 파일 제외)
    if len(image_data) < 1000:
        print(f"❌ 이미지 크기 너무 작음: {len(image_data)} bytes")
        return False
    
    # 2. 바이너리 시그니처 검증
    if image_data.startswith(b'\xff\xd8\xff'):
        print(f"✅ 유효한 JPEG 이미지 확인됨: {len(image_data):,} bytes")
        return True
    elif image_data.startswith(b'\x89PNG'):
        print(f"✅ 유효한 PNG 이미지 확인됨: {len(image_data):,} bytes")
        return True
    elif image_data.startswith(b'GIF'):
        print(f"✅ 유효한 GIF 이미지 확인됨: {len(image_data):,} bytes")
        return True
    
    # 3. HTML 오류 페이지 완전 차단
    try:
        text_content = image_data.decode('utf-8')[:200].lower()
        if any(keyword in text_content for keyword in ['<html', 'doctype', '<head', '<body', 'error', '404', '403']):
            print("❌ HTML 오류 페이지 감지됨 - 실제 이미지가 아님")
            return False
    except:
        # 디코딩 안되면 실제 바이너리 파일일 가능성 높음
        pass
    
    print(f"❌ 알 수 없는 파일 형식: {image_data[:20].hex()}")
    return False

async def extract_real_product_links(base_url: str) -> list:
    """🎯 ULTRATHINK 실제 개별 상품 링크 추출 시스템"""
    
    # 1단계: 실제 3M 상품이 많은 카테고리 선택
    target_category = "양면테이프"  # 3M의 주력 상품
    search_url = f"{base_url}/content/product/list?search_txt={target_category}"
    
    print(f"🔍 1단계: '{target_category}' 카테고리 검색...")
    print(f"   URL: {search_url}")
    
    # 2단계: 카테고리 페이지 스크래핑
    category_html = await scrape_with_scrapedo(search_url)
    if not category_html:
        print("❌ 카테고리 페이지 스크래핑 실패")
        return []
    
    print(f"✅ 카테고리 페이지 획득: {len(category_html):,} characters")
    
    # 3단계: 실제 개별 상품 링크 추출
    soup = BeautifulSoup(category_html, 'html.parser')
    real_product_links = []
    
    # 실제 상품 링크 패턴: /content/product/view?...
    all_links = soup.find_all('a', href=True)
    
    for link in all_links:
        href = link.get('href')
        if href and '/content/product/view?' in href:
            # 상대 URL을 절대 URL로 변환
            if href.startswith('/'):
                absolute_url = urljoin(base_url, href)
            else:
                absolute_url = href
            
            if absolute_url not in real_product_links:
                real_product_links.append(absolute_url)
    
    print(f"✅ 실제 개별 상품 링크 발견: {len(real_product_links)}개")
    
    # 처음 3개 상품 링크 출력
    print(f"📋 발견된 실제 상품 링크들:")
    for i, link in enumerate(real_product_links[:3], 1):
        print(f"   {i}. {link}")
    
    return real_product_links[:3]  # 처음 3개만 테스트

def enhance_image_quality(img_url: str) -> str:
    """고해상도 URL 해킹 시스템"""
    
    # 1. 일반적인 썸네일 → 고해상도 변환
    quality_patterns = [
        (r's-l64', 's-l2000'),           # eBay 스타일
        (r's-l100', 's-l2000'),
        (r's-l300', 's-l2000'),
        (r'_150x150', '_800x800'),       # 고정 크기 → 큰 크기
        (r'_200x200', '_800x800'),
        (r'_300x300', '_800x800'),
        (r'_thumb', '_large'),           # 썸네일 → 라지
        (r'_small', '_large'),           # 스몰 → 라지
        (r'thumb-', ''),                 # thumb- 접두어 제거
        (r'/thumb/', '/original/'),      # 썸네일 폴더 → 오리지날
        (r'/small/', '/large/'),         # 스몰 폴더 → 라지
    ]
    
    enhanced_url = img_url
    for pattern, replacement in quality_patterns:
        if re.search(pattern, enhanced_url):
            enhanced_url = re.sub(pattern, replacement, enhanced_url)
            print(f"🔧 URL 품질 향상: {pattern} → {replacement}")
            break
    
    return enhanced_url

def extract_all_possible_images(soup: BeautifulSoup, base_url: str) -> list:
    """다층 이미지 추출 엔진 (6가지 선택자)"""
    
    image_selectors = [
        '.product-image img',           # 일반적 패턴
        '.item-photo img',              # 상품 사진
        '.detail-image img',            # 상세 이미지
        '[class*="image"] img',         # 클래스명에 image 포함
        'img[src*="/data/"]',           # 데이터 폴더 이미지
        'img[src*="item"]',             # 아이템 이미지
        'img[src*="product"]',          # 제품 이미지
        'img[src*="goods"]',            # 굿즈 이미지
        '.thumb img',                   # 썸네일 이미지
        '.photo img',                   # 포토 이미지
    ]
    
    images = []
    for selector in image_selectors:
        found_images = soup.select(selector)
        print(f"   '{selector}': {len(found_images)}개 이미지")
        
        for img in found_images:
            src = img.get('src') or img.get('data-src') or img.get('data-original')
            if src:
                # 상대 URL을 절대 URL로 변환
                if src.startswith('/'):
                    absolute_url = urljoin(base_url, src)
                elif src.startswith('//'):
                    absolute_url = f"https:{src}"
                elif src.startswith('http'):
                    absolute_url = src
                else:
                    absolute_url = urljoin(base_url, src)
                
                # 고해상도 URL 해킹 적용
                enhanced_url = enhance_image_quality(absolute_url)
                
                # 유효한 이미지 확장자인지 확인
                if any(ext in enhanced_url.lower() for ext in ['.jpg', '.jpeg', '.png', '.gif']):
                    if enhanced_url not in images:
                        images.append(enhanced_url)
    
    print(f"✅ 최종 추출된 이미지 URL: {len(images)}개")
    return images

async def ultrathink_perfect_pipeline():
    """🎯 ULTRATHINK 완벽한 2단계 파이프라인"""
    
    print("🎯 ULTRATHINK 완벽한 2단계 스크래핑 시스템")
    print("="*60)
    print("📋 실행 단계:")
    print("   1단계: 목록 페이지에서 제품 링크 수집")
    print("   2단계: 제품 상세 페이지에서 실제 이미지 추출") 
    print("   3단계: 고해상도 URL 해킹 + 무결성 검증")
    print("   4단계: 아임웹 완전 업로드")
    print("="*60)
    
    # API 키 확인
    if not SCRAPE_DO_API_KEY or not IMWEB_ACCESS_TOKEN:
        print("❌ API 키 또는 아임웹 토큰이 없습니다!")
        return False
    
    print("✅ API 키 및 토큰 확인 완료")
    
    # 1단계: 목록 페이지 스크래핑
    print(f"\n🔍 1단계: MMM 한국에서 실제 개별 상품 링크 찾기...")
    
    # 🎯 새로운 ULTRATHINK 방식: 실제 개별 상품 링크 추출
    product_links = await extract_real_product_links(BASE_URL)
    
    if not product_links:
        print("❌ 실제 개별 상품 링크를 찾을 수 없습니다")
        return False
    
    # 2단계: 첫 번째 제품 상세 페이지 스크래핑
    first_product_url = product_links[0]
    print(f"\n🎯 2단계: 첫 번째 제품 상세 페이지 스크래핑...")
    print(f"   대상 URL: {first_product_url}")
    
    product_html = await scrape_with_scrapedo(first_product_url)
    if not product_html:
        print("❌ 제품 상세 페이지 스크래핑 실패")
        return False
    
    print(f"✅ 제품 페이지 획득: {len(product_html):,} characters")
    
    # 제품 정보 추출
    product_soup = BeautifulSoup(product_html, 'html.parser')
    product_name = extract_product_name(product_soup, first_product_url)
    
    # 3단계: 다층 이미지 추출 + 고해상도 해킹
    print(f"\n🖼️ 3단계: 다층 이미지 추출 엔진 가동...")
    print("   선택자별 이미지 검색:")
    
    image_urls = extract_all_possible_images(product_soup, first_product_url)
    
    if not image_urls:
        print("❌ 이미지 URL을 찾을 수 없습니다")
        print("🚨 ULTRATHINK 원칙: 테스트 이미지 사용하지 않음")
        return False
    
    # 4단계: 실제 이미지 다운로드 및 검증
    print(f"\n📥 4단계: 실제 이미지 다운로드 및 무결성 검증...")
    
    verified_image_data = None
    successful_url = None
    
    for i, img_url in enumerate(image_urls[:10], 1):  # 처음 10개만 시도
        print(f"   {i}. 시도: {img_url[:80]}...")
        
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Referer': first_product_url,
                }
                
                async with session.get(img_url, headers=headers, timeout=15) as response:
                    if response.status == 200:
                        image_data = await response.read()
                        
                        if await verify_real_image_advanced(image_data):
                            verified_image_data = image_data
                            successful_url = img_url
                            break
                        else:
                            print(f"     ❌ 무결성 검증 실패")
                    else:
                        print(f"     ❌ HTTP {response.status}")
        
        except Exception as e:
            print(f"     ❌ 다운로드 오류: {str(e)[:50]}")
    
    if not verified_image_data:
        print("❌ 검증된 실제 이미지 다운로드 실패")
        print("🚨 ULTRATHINK 원칙: 가짜 이미지로 업로드하지 않음")
        return False
    
    print(f"✅ 검증된 실제 이미지 획득 완료!")
    print(f"   📸 이미지 크기: {len(verified_image_data):,} bytes")
    print(f"   🔗 성공한 URL: {successful_url}")
    
    # 5단계: 아임웹 완전 업로드
    print(f"\n📤 5단계: 아임웹 완전 업로드...")
    
    # 실제 카테고리 조회 (ULTRATHINK 100% 확실)
    print(f"   🔍 실제 카테고리 조회 중...")
    category_code = None
    try:
        response = requests.get(
            "https://api.imweb.me/v2/shop/categories",
            headers={"access-token": IMWEB_ACCESS_TOKEN},
            timeout=10
        )
        if response.status_code == 200:
            result = response.json()
            categories = result.get('data', [])
            if categories:
                first_category = categories[0]
                category_code = first_category.get('code')
                category_name = first_category.get('name', 'Unknown')
                print(f"   ✅ 카테고리 확인: {category_name} ({category_code})")
            else:
                print(f"   ⚠️ 카테고리 목록이 비어있음")
        else:
            print(f"   ⚠️ 카테고리 조회 응답: {response.status_code}")
    except Exception as e:
        print(f"   ❌ 카테고리 조회 실패: {str(e)}")
    
    # 상품 데이터 준비 (실제 카테고리 코드 사용)
    product_data = {
        "name": product_name,
        "content": f"ULTRATHINK 2단계 스크래핑으로 추출된 실제 {product_name} 제품입니다.<br><br>원본 사이트: {first_product_url}",
        "price": 15000,
        "originalPrice": 20000,
        "categories": [category_code] if category_code else [],
        "brand": "3M",
        "origin": "대한민국",
        "manufacturer": "MMM 한국물산",
        "status": "sale",
        "useStock": True,
        "stock": 100,
        "customProdCode": f"ULTRATHINK_{int(__import__('time').time())}",
        "images": [successful_url]  # 🎯 실제 이미지 URL 직접 제공
    }
    
    headers = {
        "Content-Type": "application/json",
        "access-token": IMWEB_ACCESS_TOKEN
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            # 상품 생성
            print("   📝 상품 생성 중...")
            async with session.post("https://api.imweb.me/v2/shop/products", 
                                   headers=headers, json=product_data) as response:
                result = await response.json()
                if result.get('code') != 200:
                    print(f"❌ 상품 생성 실패: {result}")
                    return False
                
                prod_no = result['data']['prod_no']
                print(f"✅ 상품 생성 성공: 상품번호 {prod_no}")
            
            # 이미지 업로드
            print("   🖼️ 검증된 실제 이미지 업로드 중...")
            base64_image = base64.b64encode(verified_image_data).decode()
            data_url = f"data:image/jpeg;base64,{base64_image}"
            
            image_payload = {"images": [data_url]}
            
            async with session.patch(f"https://api.imweb.me/v2/shop/products/{prod_no}", 
                                    headers=headers, json=image_payload) as response:
                result = await response.json()
                if result.get('code') != 200:
                    print(f"❌ 이미지 업로드 실패: {result}")
                    return False
                
                print(f"✅ 이미지 업로드 완전 성공!")
        
        print(f"\n🏆 ULTRATHINK 완벽한 2단계 스크래핑 시스템 100% 성공!")
        print(f"   📱 아임웹 관리자: https://admin.imweb.me")
        print(f"   🆔 상품번호: {prod_no}")
        print(f"   📸 실제 이미지: {len(verified_image_data):,} bytes")
        print(f"   🔗 원본 URL: {successful_url}")
        print(f"   🎯 제품명: {product_name}")
        
        return True
    
    except Exception as e:
        print(f"❌ 아임웹 업로드 예외: {str(e)}")
        return False

def extract_product_name(soup: BeautifulSoup, product_url: str) -> str:
    """제품명 추출 (다층 선택자)"""
    
    name_selectors = [
        'h1',                           # 일반적인 제목
        '.product-name',                # 제품명 클래스
        '.item-name',                   # 아이템명 클래스
        '.goods-name',                  # 굿즈명 클래스
        '[class*="name"]',              # 클래스명에 name 포함
        '[class*="title"]',             # 클래스명에 title 포함
        'h2, h3, h4',                   # 다양한 헤딩 태그
        '.product-title',               # 제품 타이틀
    ]
    
    for selector in name_selectors:
        element = soup.select_one(selector)
        if element:
            name = element.get_text(strip=True)
            if name and len(name) > 3:  # 의미있는 텍스트인지 확인
                print(f"✅ 제품명 추출 성공 ('{selector}'): {name[:50]}...")
                return name[:100]  # 최대 100자
    
    # 제품명을 찾지 못한 경우
    fallback_name = f"ULTRATHINK 추출 상품 - {urlparse(product_url).path.split('/')[-1]}"
    print(f"⚠️ 제품명 추출 실패, 대체명 사용: {fallback_name}")
    return fallback_name

if __name__ == "__main__":
    print("🎯 ULTRATHINK 완벽한 2단계 스크래핑 시스템")
    print("=" * 60)
    print("📋 ULTRATHINK 테스트 내용:")
    print("   1단계: 목록 페이지에서 제품 링크 수집")
    print("   2단계: 제품 상세 페이지에서 실제 이미지 추출")
    print("   3단계: 고해상도 URL 해킹 + 무결성 검증")
    print("   4단계: 아임웹 완전 업로드")
    print("   🎯 ULTRATHINK 원칙: 실제 데이터만 사용, 테스트 이미지 절대 금지")
    print("")
    print("🔧 필요한 API 키:")
    print(f"   ✅ Scrape.do: {'설정됨' if SCRAPE_DO_API_KEY else '❌ 미설정'}")
    print(f"   ✅ 아임웹: {'설정됨' if IMWEB_ACCESS_TOKEN else '❌ 미설정'}")
    print("")
    
    if not SCRAPE_DO_API_KEY or not IMWEB_ACCESS_TOKEN:
        print("❌ API 키를 설정한 후 다시 실행하세요!")
        exit(1)
    
    print("🚀 ULTRATHINK 완벽한 2단계 파이프라인 시작!")
    print("")
    
    result = asyncio.run(ultrathink_perfect_pipeline())
    
    if result:
        print("\n" + "="*60)
        print("🏆 최종 결과: ULTRATHINK 완벽한 2단계 시스템 100% 성공!")
        print("📱 지금 아임웹 관리자에서 확인해보세요:")
        print("   🌐 https://admin.imweb.me")
        print("   📋 상품 관리 → 등록된 상품 확인")
        print("=" * 60)
    else:
        print("\n" + "="*60)  
        print("💔 ULTRATHINK 테스트 실패")
        print("🔧 다음 단계: 문제 분석 후 개선")
        print("   📋 IMWEB_IMAGE_UPLOAD_STRATEGIES.md 업데이트 필요")
        print("=" * 60)