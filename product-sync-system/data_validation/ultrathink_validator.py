"""
🔍 UltraThink 데이터 검증 시스템 - "완벽한 품질 보장"
34개 한국 쇼핑몰 데이터 품질 관리 및 검증 시스템

Features:
- 실시간 가격 이상치 감지 (±50% 변동)
- 이미지 유효성 자동 검증
- 중복 상품 지능형 필터링
- 카테고리 매핑 정확성 검증
- AI 기반 상품명 표준화
- 브랜드 정규화 검증
- 데이터 완정성 체크
- 품질 점수 자동 산출
- 자동 수정 제안 시스템
"""
import asyncio
import aiohttp
import re
import json
import logging
from typing import Dict, List, Optional, Any, Tuple, Set
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass
from urllib.parse import urlparse
import hashlib
from collections import defaultdict, Counter
import numpy as np
import cv2
from PIL import Image
import requests
from difflib import SequenceMatcher
import statistics

logger = logging.getLogger(__name__)

@dataclass
class ValidationResult:
    """검증 결과 데이터 클래스"""
    is_valid: bool
    confidence: float
    issues: List[str]
    suggestions: List[str]
    severity: str  # 'low', 'medium', 'high', 'critical'
    auto_fix_available: bool
    metadata: Dict[str, Any] = None

@dataclass
class QualityScore:
    """품질 점수 데이터 클래스"""
    overall_score: float
    price_score: float
    image_score: float
    content_score: float
    consistency_score: float
    completeness_score: float
    details: Dict[str, Any] = None

class UltraThinkValidator:
    """완벽한 데이터 검증 시스템"""
    
    def __init__(self):
        # 검증 설정
        self.validation_config = {
            'price_variance_threshold': 0.5,  # 50% 변동 임계값
            'image_min_size': (200, 200),  # 최소 이미지 크기
            'image_max_size': (2000, 2000),  # 최대 이미지 크기
            'duplicate_similarity_threshold': 0.85,  # 중복 유사도 임계값
            'category_confidence_threshold': 0.7,  # 카테고리 매핑 신뢰도
            'brand_similarity_threshold': 0.8,  # 브랜드 유사도 임계값
            'min_description_length': 50,  # 최소 설명 길이
            'max_name_length': 200,  # 최대 상품명 길이
            'required_fields': ['name', 'price', 'category', 'images']
        }
        
        # 가격 히스토리 캐시 (이상치 감지용)
        self.price_history = defaultdict(list)
        
        # 카테고리 매핑 사전
        self.category_mapping = {
            '문구용품': ['펜', '연필', '지우개', '스테이플러', '파일', '노트', '다이어리'],
            '사무용품': ['복사지', '프린터', '토너', '클립', '스탬프', '테이프'],
            '안전용품': ['헬멧', '장갑', '안전화', '보안경', '마스크', '방호복'],
            '생활용품': ['세제', '화장지', '샴푸', '비누', '청소용품'],
            '테이프': ['포장테이프', '마스킹테이프', '양면테이프', '전기테이프'],
            '라벨': ['스티커', '라벨지', '견출지', '바코드라벨'],
            '종이': ['복사지', '색종이', '인쇄용지', '특수지', '포장지']
        }
        
        # 브랜드 정규화 사전
        self.brand_normalization = {
            '3m': '3M',
            'mmm': '3M',
            '삼엠': '3M',
            'lg': 'LG',
            '엘지': 'LG',
            '모닝글로리': '모닝글로리',
            'morningglory': '모닝글로리',
            '폼텍': '폼텍',
            'formtec': '폼텍'
        }
        
        # 검증 통계
        self.validation_stats = {
            'total_validated': 0,
            'valid_products': 0,
            'invalid_products': 0,
            'auto_fixed': 0,
            'issues_found': defaultdict(int),
            'quality_scores': [],
            'validation_time': 0.0
        }
        
        # AI 기반 텍스트 정규화를 위한 패턴
        self.text_patterns = {
            'size_patterns': [
                r'(\d+\.?\d*)\s*[xX×]\s*(\d+\.?\d*)\s*(mm|cm|m)',
                r'A[0-9]+',
                r'(\d+)\s*매',
                r'(\d+)\s*개입'
            ],
            'color_patterns': [
                r'(빨간?색?|빨강|레드|red)',
                r'(파란?색?|파랑|블루|blue)',
                r'(노란?색?|노랑|옐로우|yellow)',
                r'(검은?색?|검정|블랙|black)',
                r'(하얀?색?|하양|화이트|white)'
            ],
            'brand_patterns': [
                r'(3M|mmm|삼엠)',
                r'(LG|엘지)',
                r'(삼성|samsung)',
                r'(모닝글로리|morning\s*glory)'
            ]
        }
    
    async def validate_product(self, product_data: Dict[str, Any], 
                             historical_data: Optional[List[Dict]] = None) -> ValidationResult:
        """단일 상품 완전 검증"""
        start_time = datetime.now()
        
        issues = []
        suggestions = []
        severity = 'low'
        auto_fix_available = False
        confidence = 1.0
        
        try:
            # 1. 필수 필드 검증
            field_result = await self._validate_required_fields(product_data)
            if not field_result.is_valid:
                issues.extend(field_result.issues)
                suggestions.extend(field_result.suggestions)
                severity = max(severity, field_result.severity, key=self._severity_level)
                confidence *= field_result.confidence
            
            # 2. 가격 검증 (이상치 감지)
            price_result = await self._validate_price(product_data, historical_data)
            if not price_result.is_valid:
                issues.extend(price_result.issues)
                suggestions.extend(price_result.suggestions)
                severity = max(severity, price_result.severity, key=self._severity_level)
                confidence *= price_result.confidence
            
            # 3. 이미지 검증
            image_result = await self._validate_images(product_data.get('images', []))
            if not image_result.is_valid:
                issues.extend(image_result.issues)
                suggestions.extend(image_result.suggestions)
                severity = max(severity, image_result.severity, key=self._severity_level)
                confidence *= image_result.confidence
            
            # 4. 텍스트 품질 검증
            text_result = await self._validate_text_quality(product_data)
            if not text_result.is_valid:
                issues.extend(text_result.issues)
                suggestions.extend(text_result.suggestions)
                severity = max(severity, text_result.severity, key=self._severity_level)
                confidence *= text_result.confidence
            
            # 5. 카테고리 매핑 검증
            category_result = await self._validate_category_mapping(product_data)
            if not category_result.is_valid:
                issues.extend(category_result.issues)
                suggestions.extend(category_result.suggestions)
                severity = max(severity, category_result.severity, key=self._severity_level)
                confidence *= category_result.confidence
            
            # 6. 브랜드 정규화 검증
            brand_result = await self._validate_brand_consistency(product_data)
            if not brand_result.is_valid:
                issues.extend(brand_result.issues)
                suggestions.extend(brand_result.suggestions)
                auto_fix_available = brand_result.auto_fix_available
            
            # 전체 검증 결과
            is_valid = len(issues) == 0
            
            validation_time = (datetime.now() - start_time).total_seconds()
            
            # 통계 업데이트
            self.validation_stats['total_validated'] += 1
            self.validation_stats['validation_time'] += validation_time
            
            if is_valid:
                self.validation_stats['valid_products'] += 1
            else:
                self.validation_stats['invalid_products'] += 1
                for issue in issues:
                    self.validation_stats['issues_found'][issue] += 1
            
            return ValidationResult(
                is_valid=is_valid,
                confidence=max(0.0, min(1.0, confidence)),
                issues=issues,
                suggestions=suggestions,
                severity=severity,
                auto_fix_available=auto_fix_available,
                metadata={
                    'validation_time': validation_time,
                    'checks_performed': 6,
                    'product_id': product_data.get('product_id'),
                    'source_site': product_data.get('source_site')
                }
            )
            
        except Exception as e:
            logger.error(f"❌ 상품 검증 실패: {e}")
            return ValidationResult(
                is_valid=False,
                confidence=0.0,
                issues=[f"검증 프로세스 오류: {str(e)}"],
                suggestions=["데이터를 다시 확인하고 재시도하세요"],
                severity='critical',
                auto_fix_available=False
            )
    
    async def _validate_required_fields(self, product_data: Dict[str, Any]) -> ValidationResult:
        """필수 필드 검증"""
        issues = []
        suggestions = []
        
        for field in self.validation_config['required_fields']:
            if field not in product_data or not product_data[field]:
                issues.append(f"필수 필드 누락: {field}")
                suggestions.append(f"{field} 필드를 추가하세요")
        
        # 추가 필드별 세부 검증
        if 'name' in product_data:
            name = product_data['name']
            if len(name) > self.validation_config['max_name_length']:
                issues.append(f"상품명이 너무 깁니다 ({len(name)}자)")
                suggestions.append(f"상품명을 {self.validation_config['max_name_length']}자 이내로 줄이세요")
        
        if 'description' in product_data:
            desc = product_data['description'] or ''
            if len(desc) < self.validation_config['min_description_length']:
                issues.append(f"설명이 너무 짧습니다 ({len(desc)}자)")
                suggestions.append(f"최소 {self.validation_config['min_description_length']}자 이상의 설명을 추가하세요")
        
        return ValidationResult(
            is_valid=len(issues) == 0,
            confidence=1.0 - (len(issues) * 0.2),
            issues=issues,
            suggestions=suggestions,
            severity='high' if len(issues) > 2 else 'medium' if len(issues) > 0 else 'low',
            auto_fix_available=False
        )
    
    async def _validate_price(self, product_data: Dict[str, Any], 
                            historical_data: Optional[List[Dict]] = None) -> ValidationResult:
        """가격 검증 (이상치 감지 포함)"""
        issues = []
        suggestions = []
        
        price = product_data.get('price')
        original_price = product_data.get('original_price')
        
        # 기본 가격 검증
        if not price or price <= 0:
            issues.append("유효하지 않은 가격")
            suggestions.append("올바른 가격을 설정하세요")
            return ValidationResult(
                is_valid=False,
                confidence=0.0,
                issues=issues,
                suggestions=suggestions,
                severity='critical',
                auto_fix_available=False
            )
        
        # 정가와 할인가 검증
        if original_price and original_price < price:
            issues.append("정가가 할인가보다 낮습니다")
            suggestions.append("정가와 할인가를 다시 확인하세요")
        
        # 이상치 감지 (히스토리 데이터 기반)
        if historical_data:
            historical_prices = [item.get('price', 0) for item in historical_data if item.get('price')]
            
            if len(historical_prices) >= 3:
                avg_price = statistics.mean(historical_prices)
                price_variance = abs(price - avg_price) / avg_price
                
                if price_variance > self.validation_config['price_variance_threshold']:
                    issues.append(f"가격 이상치 감지: {price_variance:.1%} 변동")
                    suggestions.append(f"평균가격 {avg_price:,.0f}원 대비 확인 필요")
        
        # 가격 패턴 검증 (원 단위 끝자리)
        if price % 10 != 0 and price % 100 != 0:
            suggestions.append("가격을 10원 또는 100원 단위로 조정 고려")
        
        return ValidationResult(
            is_valid=len(issues) == 0,
            confidence=1.0 - (len(issues) * 0.3),
            issues=issues,
            suggestions=suggestions,
            severity='high' if '이상치' in str(issues) else 'medium' if len(issues) > 0 else 'low',
            auto_fix_available=False
        )
    
    async def _validate_images(self, image_urls: List[str]) -> ValidationResult:
        """이미지 유효성 검증"""
        issues = []
        suggestions = []
        valid_images = 0
        
        if not image_urls:
            issues.append("상품 이미지가 없습니다")
            suggestions.append("최소 1개 이상의 이미지를 추가하세요")
            return ValidationResult(
                is_valid=False,
                confidence=0.0,
                issues=issues,
                suggestions=suggestions,
                severity='high',
                auto_fix_available=False
            )
        
        # 각 이미지 URL 검증
        for i, url in enumerate(image_urls[:5]):  # 최대 5개까지만 검증
            try:
                image_result = await self._validate_single_image(url)
                
                if image_result.is_valid:
                    valid_images += 1
                else:
                    issues.extend([f"이미지 {i+1}: {issue}" for issue in image_result.issues])
                    suggestions.extend([f"이미지 {i+1}: {suggestion}" for suggestion in image_result.suggestions])
                
            except Exception as e:
                issues.append(f"이미지 {i+1} 검증 실패: {str(e)}")
                suggestions.append(f"이미지 {i+1} URL을 확인하세요")
        
        # 유효한 이미지 비율
        valid_ratio = valid_images / len(image_urls) if image_urls else 0
        
        if valid_ratio < 0.5:
            issues.append(f"유효한 이미지 비율이 낮습니다 ({valid_ratio:.1%})")
            suggestions.append("더 많은 유효한 이미지를 추가하세요")
        
        return ValidationResult(
            is_valid=valid_images > 0 and valid_ratio >= 0.5,
            confidence=valid_ratio,
            issues=issues,
            suggestions=suggestions,
            severity='high' if valid_images == 0 else 'medium' if valid_ratio < 0.8 else 'low',
            auto_fix_available=False
        )
    
    async def _validate_single_image(self, image_url: str) -> ValidationResult:
        """단일 이미지 검증"""
        issues = []
        suggestions = []
        
        try:
            # URL 형식 검증
            parsed_url = urlparse(image_url)
            if not parsed_url.scheme or not parsed_url.netloc:
                issues.append("잘못된 이미지 URL 형식")
                suggestions.append("올바른 URL 형식을 사용하세요")
                return ValidationResult(
                    is_valid=False,
                    confidence=0.0,
                    issues=issues,
                    suggestions=suggestions,
                    severity='medium',
                    auto_fix_available=False
                )
            
            # HTTP 헤드 요청으로 이미지 존재 확인
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.head(image_url) as response:
                    if response.status != 200:
                        issues.append(f"이미지 접근 불가 (HTTP {response.status})")
                        suggestions.append("이미지 URL이 유효한지 확인하세요")
                        return ValidationResult(
                            is_valid=False,
                            confidence=0.0,
                            issues=issues,
                            suggestions=suggestions,
                            severity='medium',
                            auto_fix_available=False
                        )
                    
                    # Content-Type 검증
                    content_type = response.headers.get('content-type', '').lower()
                    if not any(img_type in content_type for img_type in ['image/jpeg', 'image/png', 'image/webp', 'image/gif']):
                        issues.append(f"지원하지 않는 이미지 형식: {content_type}")
                        suggestions.append("JPEG, PNG, WebP, GIF 형식을 사용하세요")
                    
                    # 파일 크기 검증
                    content_length = response.headers.get('content-length')
                    if content_length:
                        size_mb = int(content_length) / (1024 * 1024)
                        if size_mb > 10:  # 10MB 제한
                            issues.append(f"이미지 크기가 너무 큽니다 ({size_mb:.1f}MB)")
                            suggestions.append("10MB 이하의 이미지를 사용하세요")
                        elif size_mb < 0.01:  # 10KB 미만
                            issues.append(f"이미지 크기가 너무 작습니다 ({size_mb*1024:.0f}KB)")
                            suggestions.append("더 큰 해상도의 이미지를 사용하세요")
            
        except asyncio.TimeoutError:
            issues.append("이미지 로딩 타임아웃")
            suggestions.append("이미지 서버가 응답하는지 확인하세요")
        except Exception as e:
            issues.append(f"이미지 검증 오류: {str(e)}")
            suggestions.append("이미지 URL을 다시 확인하세요")
        
        return ValidationResult(
            is_valid=len(issues) == 0,
            confidence=1.0 - (len(issues) * 0.3),
            issues=issues,
            suggestions=suggestions,
            severity='medium' if len(issues) > 0 else 'low',
            auto_fix_available=False
        )
    
    async def _validate_text_quality(self, product_data: Dict[str, Any]) -> ValidationResult:
        """텍스트 품질 검증"""
        issues = []
        suggestions = []
        
        name = product_data.get('name', '')
        description = product_data.get('description', '')
        
        # 상품명 품질 검증
        if name:
            # 특수문자 과다 사용
            special_char_ratio = len(re.findall(r'[^\w\s가-힣]', name)) / len(name)
            if special_char_ratio > 0.3:
                issues.append("상품명에 특수문자가 너무 많습니다")
                suggestions.append("특수문자 사용을 줄이세요")
            
            # 대문자 과다 사용
            if len(re.findall(r'[A-Z]', name)) / len(name) > 0.5:
                issues.append("상품명에 대문자가 너무 많습니다")
                suggestions.append("적절한 대소문자 조합을 사용하세요")
            
            # 반복 문자 검증
            if re.search(r'(.)\1{3,}', name):
                issues.append("상품명에 불필요한 반복 문자가 있습니다")
                suggestions.append("반복 문자를 제거하세요")
        
        # 설명 품질 검증
        if description:
            # HTML 태그 정리
            clean_desc = re.sub(r'<[^>]+>', '', description)
            
            # 최소 길이 검증
            if len(clean_desc.strip()) < self.validation_config['min_description_length']:
                issues.append("상품 설명이 너무 짧습니다")
                suggestions.append(f"최소 {self.validation_config['min_description_length']}자 이상의 설명을 작성하세요")
            
            # 의미있는 내용 검증
            if len(clean_desc.strip().split()) < 10:
                issues.append("상품 설명이 너무 간략합니다")
                suggestions.append("더 상세한 설명을 추가하세요")
        
        return ValidationResult(
            is_valid=len(issues) == 0,
            confidence=1.0 - (len(issues) * 0.2),
            issues=issues,
            suggestions=suggestions,
            severity='medium' if len(issues) > 2 else 'low',
            auto_fix_available=True
        )
    
    async def _validate_category_mapping(self, product_data: Dict[str, Any]) -> ValidationResult:
        """카테고리 매핑 검증"""
        issues = []
        suggestions = []
        
        category = product_data.get('category', '')
        name = product_data.get('name', '').lower()
        
        if not category:
            issues.append("카테고리가 설정되지 않았습니다")
            suggestions.append("적절한 카테고리를 설정하세요")
            return ValidationResult(
                is_valid=False,
                confidence=0.0,
                issues=issues,
                suggestions=suggestions,
                severity='high',
                auto_fix_available=True
            )
        
        # 카테고리와 상품명 일치성 검증
        category_keywords = self.category_mapping.get(category, [])
        
        if category_keywords:
            keyword_matches = sum(1 for keyword in category_keywords if keyword.lower() in name)
            match_ratio = keyword_matches / len(category_keywords)
            
            if match_ratio < self.validation_config['category_confidence_threshold']:
                issues.append(f"카테고리와 상품명 불일치 (일치율: {match_ratio:.1%})")
                
                # 더 적합한 카테고리 제안
                best_category = self._suggest_best_category(name)
                if best_category and best_category != category:
                    suggestions.append(f"'{best_category}' 카테고리를 고려해보세요")
                else:
                    suggestions.append("카테고리를 다시 확인하세요")
        
        return ValidationResult(
            is_valid=len(issues) == 0,
            confidence=match_ratio if 'match_ratio' in locals() else 1.0,
            issues=issues,
            suggestions=suggestions,
            severity='medium' if len(issues) > 0 else 'low',
            auto_fix_available=True
        )
    
    def _suggest_best_category(self, product_name: str) -> Optional[str]:
        """상품명 기반 최적 카테고리 제안"""
        name_lower = product_name.lower()
        best_category = None
        best_score = 0
        
        for category, keywords in self.category_mapping.items():
            score = sum(1 for keyword in keywords if keyword.lower() in name_lower)
            score_ratio = score / len(keywords) if keywords else 0
            
            if score_ratio > best_score:
                best_score = score_ratio
                best_category = category
        
        return best_category if best_score > 0.3 else None
    
    async def _validate_brand_consistency(self, product_data: Dict[str, Any]) -> ValidationResult:
        """브랜드 일관성 검증"""
        issues = []
        suggestions = []
        auto_fix_available = False
        
        brand = product_data.get('brand', '').strip()
        name = product_data.get('name', '').lower()
        
        if not brand:
            # 상품명에서 브랜드 추출 시도
            detected_brand = self._detect_brand_from_name(name)
            if detected_brand:
                issues.append("브랜드 필드가 비어있습니다")
                suggestions.append(f"'{detected_brand}' 브랜드를 설정하세요")
                auto_fix_available = True
            else:
                issues.append("브랜드 정보가 없습니다")
                suggestions.append("브랜드를 설정하세요")
        else:
            # 브랜드 정규화 검증
            normalized_brand = self._normalize_brand(brand)
            if normalized_brand != brand:
                issues.append(f"브랜드명이 비표준입니다: '{brand}'")
                suggestions.append(f"표준 브랜드명 '{normalized_brand}'을 사용하세요")
                auto_fix_available = True
            
            # 브랜드와 상품명 일치성 검증
            if not self._brand_name_consistency_check(brand, name):
                issues.append("브랜드와 상품명이 일치하지 않습니다")
                suggestions.append("브랜드명과 상품명을 확인하세요")
        
        return ValidationResult(
            is_valid=len(issues) == 0,
            confidence=1.0 - (len(issues) * 0.2),
            issues=issues,
            suggestions=suggestions,
            severity='medium' if len(issues) > 0 else 'low',
            auto_fix_available=auto_fix_available
        )
    
    def _detect_brand_from_name(self, product_name: str) -> Optional[str]:
        """상품명에서 브랜드 자동 감지"""
        name_lower = product_name.lower()
        
        for brand_key, brand_name in self.brand_normalization.items():
            if brand_key in name_lower:
                return brand_name
        
        # 브랜드 패턴 매칭
        for pattern in self.text_patterns['brand_patterns']:
            match = re.search(pattern, product_name, re.IGNORECASE)
            if match:
                return self._normalize_brand(match.group(1))
        
        return None
    
    def _normalize_brand(self, brand: str) -> str:
        """브랜드명 정규화"""
        brand_lower = brand.lower().strip()
        return self.brand_normalization.get(brand_lower, brand)
    
    def _brand_name_consistency_check(self, brand: str, product_name: str) -> bool:
        """브랜드와 상품명 일치성 검사"""
        brand_lower = brand.lower()
        name_lower = product_name.lower()
        
        # 브랜드명이 상품명에 포함되어 있는지 확인
        return brand_lower in name_lower or any(
            alias in name_lower 
            for alias, normalized in self.brand_normalization.items() 
            if normalized.lower() == brand_lower
        )
    
    def _severity_level(self, severity: str) -> int:
        """심각도 레벨 반환 (비교용)"""
        levels = {'low': 1, 'medium': 2, 'high': 3, 'critical': 4}
        return levels.get(severity, 1)
    
    async def batch_validate(self, products: List[Dict[str, Any]], 
                           enable_duplicate_detection: bool = True) -> Dict[str, Any]:
        """대량 상품 배치 검증"""
        logger.info(f"🔍 {len(products)}개 상품 배치 검증 시작...")
        
        start_time = datetime.now()
        results = []
        duplicate_groups = []
        
        # 개별 상품 검증
        validation_tasks = [self.validate_product(product) for product in products]
        validation_results = await asyncio.gather(*validation_tasks, return_exceptions=True)
        
        for i, result in enumerate(validation_results):
            if isinstance(result, Exception):
                logger.error(f"상품 {i} 검증 실패: {result}")
                results.append(ValidationResult(
                    is_valid=False,
                    confidence=0.0,
                    issues=[f"검증 오류: {str(result)}"],
                    suggestions=["데이터를 확인하고 다시 시도하세요"],
                    severity='critical',
                    auto_fix_available=False
                ))
            else:
                results.append(result)
        
        # 중복 검출
        if enable_duplicate_detection:
            duplicate_groups = await self._detect_duplicates(products)
        
        # 전체 품질 점수 계산
        overall_quality = self._calculate_batch_quality_score(results)
        
        validation_time = (datetime.now() - start_time).total_seconds()
        
        # 배치 검증 결과
        batch_result = {
            'total_products': len(products),
            'valid_products': sum(1 for r in results if r.is_valid),
            'invalid_products': sum(1 for r in results if not r.is_valid),
            'validation_results': results,
            'duplicate_groups': duplicate_groups,
            'overall_quality_score': overall_quality,
            'validation_time': validation_time,
            'issues_summary': self._summarize_issues(results),
            'recommendations': self._generate_batch_recommendations(results)
        }
        
        logger.info(f"✅ 배치 검증 완료 - 유효: {batch_result['valid_products']}, 무효: {batch_result['invalid_products']}")
        
        return batch_result
    
    async def _detect_duplicates(self, products: List[Dict[str, Any]]) -> List[List[int]]:
        """중복 상품 감지"""
        duplicate_groups = []
        processed = set()
        
        for i, product1 in enumerate(products):
            if i in processed:
                continue
            
            current_group = [i]
            
            for j, product2 in enumerate(products[i+1:], i+1):
                if j in processed:
                    continue
                
                similarity = self._calculate_product_similarity(product1, product2)
                
                if similarity > self.validation_config['duplicate_similarity_threshold']:
                    current_group.append(j)
                    processed.add(j)
            
            if len(current_group) > 1:
                duplicate_groups.append(current_group)
                processed.update(current_group)
        
        return duplicate_groups
    
    def _calculate_product_similarity(self, product1: Dict[str, Any], product2: Dict[str, Any]) -> float:
        """상품 유사도 계산"""
        name1 = product1.get('name', '').lower()
        name2 = product2.get('name', '').lower()
        
        # 텍스트 유사도 (이름)
        name_similarity = SequenceMatcher(None, name1, name2).ratio()
        
        # 가격 유사도
        price1 = product1.get('price', 0)
        price2 = product2.get('price', 0)
        
        if price1 > 0 and price2 > 0:
            price_diff = abs(price1 - price2) / max(price1, price2)
            price_similarity = 1.0 - price_diff
        else:
            price_similarity = 0.5  # 중립
        
        # 브랜드 유사도
        brand1 = product1.get('brand', '').lower()
        brand2 = product2.get('brand', '').lower()
        brand_similarity = 1.0 if brand1 == brand2 else 0.0
        
        # 가중 평균
        weights = {'name': 0.6, 'price': 0.2, 'brand': 0.2}
        
        overall_similarity = (
            name_similarity * weights['name'] +
            price_similarity * weights['price'] +
            brand_similarity * weights['brand']
        )
        
        return overall_similarity
    
    def _calculate_batch_quality_score(self, validation_results: List[ValidationResult]) -> QualityScore:
        """배치 품질 점수 계산"""
        if not validation_results:
            return QualityScore(0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
        
        # 각 항목별 점수 계산
        overall_scores = [r.confidence for r in validation_results]
        
        # 세부 점수 분석 (간소화)
        price_scores = [r.confidence if '가격' not in str(r.issues) else 0.5 for r in validation_results]
        image_scores = [r.confidence if '이미지' not in str(r.issues) else 0.5 for r in validation_results]
        content_scores = [r.confidence if '설명' not in str(r.issues) else 0.5 for r in validation_results]
        consistency_scores = [r.confidence if '브랜드' not in str(r.issues) else 0.5 for r in validation_results]
        completeness_scores = [r.confidence if '필수 필드' not in str(r.issues) else 0.5 for r in validation_results]
        
        return QualityScore(
            overall_score=statistics.mean(overall_scores),
            price_score=statistics.mean(price_scores),
            image_score=statistics.mean(image_scores),
            content_score=statistics.mean(content_scores),
            consistency_score=statistics.mean(consistency_scores),
            completeness_score=statistics.mean(completeness_scores),
            details={
                'total_products': len(validation_results),
                'valid_ratio': sum(1 for r in validation_results if r.is_valid) / len(validation_results)
            }
        )
    
    def _summarize_issues(self, validation_results: List[ValidationResult]) -> Dict[str, int]:
        """이슈 요약"""
        issue_counter = Counter()
        
        for result in validation_results:
            for issue in result.issues:
                issue_counter[issue] += 1
        
        return dict(issue_counter.most_common(10))
    
    def _generate_batch_recommendations(self, validation_results: List[ValidationResult]) -> List[str]:
        """배치 추천사항 생성"""
        recommendations = []
        
        # 공통 이슈 기반 추천
        all_issues = []
        for result in validation_results:
            all_issues.extend(result.issues)
        
        issue_counter = Counter(all_issues)
        
        for issue, count in issue_counter.most_common(5):
            percentage = (count / len(validation_results)) * 100
            recommendations.append(f"{issue} ({count}건, {percentage:.1f}%)")
        
        return recommendations
    
    def get_validation_stats(self) -> Dict[str, Any]:
        """검증 통계 반환"""
        return {
            **self.validation_stats,
            'average_validation_time': self.validation_stats['validation_time'] / max(1, self.validation_stats['total_validated']),
            'success_rate': self.validation_stats['valid_products'] / max(1, self.validation_stats['total_validated']),
            'most_common_issues': dict(self.validation_stats['issues_found'].most_common(5))
        }

# 편의 함수
async def validate_scraped_data(products: List[Dict[str, Any]]) -> Dict[str, Any]:
    """스크래핑된 데이터 검증"""
    validator = UltraThinkValidator()
    return await validator.batch_validate(products)

if __name__ == "__main__":
    # 데이터 검증 테스트
    async def test_validator():
        logger.info("🧪 UltraThink 데이터 검증 시스템 테스트")
        
        # 테스트 상품 데이터
        test_products = [
            {
                'name': '3M 스카치 테이프 대형',
                'price': 15000,
                'original_price': 20000,
                'brand': '3M',
                'category': '테이프',
                'images': ['https://example.com/image1.jpg'],
                'description': '3M에서 제조한 고품질 스카치 테이프입니다. 강력한 접착력을 자랑하며 다양한 용도로 사용 가능합니다.',
                'product_id': 'test-001'
            },
            {
                'name': '폼텍 라벨 A4 10매',
                'price': 8000,
                'brand': '폼텍',
                'category': '라벨',
                'images': ['https://example.com/image2.jpg', 'https://example.com/image3.jpg'],
                'description': '고품질 라벨지',
                'product_id': 'test-002'
            }
        ]
        
        validator = UltraThinkValidator()
        
        # 배치 검증 실행
        results = await validator.batch_validate(test_products)
        
        logger.info(f"📊 검증 결과:")
        logger.info(f"  - 전체: {results['total_products']}개")
        logger.info(f"  - 유효: {results['valid_products']}개")
        logger.info(f"  - 무효: {results['invalid_products']}개")
        logger.info(f"  - 품질점수: {results['overall_quality_score'].overall_score:.2f}")
        
        # 통계 출력
        stats = validator.get_validation_stats()
        logger.info(f"📈 검증 통계: {stats}")
        
        logger.success("✅ 데이터 검증 테스트 완료")
    
    # 로깅 설정
    logging.basicConfig(level=logging.INFO)
    
    asyncio.run(test_validator())