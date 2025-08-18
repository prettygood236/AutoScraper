"""
🎯 템플릿 매니저 - 29개 사이트 자동 생성 및 관리
모든 "ultrathink" 우회 기법을 자동 적용하여 나머지 사이트들을 빠르게 확장

Features:
- 5가지 템플릿 타입 자동 분류
- 사이트별 최적화된 설정 자동 생성
- 대량 스크래퍼 생성 및 실행
- 실시간 성능 모니터링
- 자동 오류 복구 시스템
- 통계 및 진행률 추적
"""
import asyncio
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path

from .scraper_templates import (
    ScraperTemplateFactory, 
    ECommerceTemplate, 
    B2BTemplate, 
    SpecialtyTemplate,
    CorporateTemplate,
    GeneralTemplate
)

logger = logging.getLogger(__name__)

class TemplateManager:
    """템플릿 기반 스크래퍼 통합 관리"""
    
    def __init__(self, imweb_client, stealth_manager):
        self.imweb_client = imweb_client
        self.stealth_manager = stealth_manager
        
        # 전체 사이트 설정 (CLAUDE.md 기반 29개 사이트)
        self.sites_config = {
            # 🔧 산업안전 & 작업용품 (B2B 타입)
            'atom_safety': {
                'name': 'Atom Safety Products',
                'url': 'https://atom.co.kr',
                'type': 'b2b',
                'specialty': 'safety',
                'default_manufacturer': '아톰',
                'categories': ['안전장갑', '작업복', '안전화', '보호구'],
                'max_concurrent': 2,
                'delay_range': (3.0, 6.0)
            },
            'geun_young_sa': {
                'name': 'GeunYoung Safety Equipment',
                'url': 'https://geun-young.co.kr',
                'type': 'b2b',
                'specialty': 'safety',
                'default_manufacturer': '근영사',
                'categories': ['안전용품', '작업장비', '보호구'],
                'max_concurrent': 2,
                'delay_range': (4.0, 7.0)
            },
            'hwashin_industrial': {
                'name': 'HwaShin Industrial Co.',
                'url': 'https://hwashin.co.kr',
                'type': 'b2b',
                'specialty': 'industrial',
                'default_manufacturer': '화신공업주식회사',
                'categories': ['산업장비', '공구', '기계부품'],
                'max_concurrent': 2,
                'delay_range': (3.5, 6.5)
            },
            
            # 📄 문구/사무용품 (전자상거래 타입)
            'du_moon_office': {
                'name': 'DuMoon Office Supplies',
                'url': 'https://dumoon.co.kr',
                'type': 'ecommerce',
                'specialty': 'office',
                'default_manufacturer': '두문',
                'categories': ['사무용품', '문구류', '파일용품'],
                'max_concurrent': 4,
                'delay_range': (1.5, 3.0)
            },
            'art_sign': {
                'name': 'ArtSign Display Materials',
                'url': 'https://artsign.co.kr',
                'type': 'specialty',
                'specialty': 'signage',
                'default_manufacturer': '아트사인',
                'categories': ['간판재료', '디스플레이', '광고용품'],
                'max_concurrent': 3,
                'delay_range': (2.0, 4.0)
            },
            'daewon_wood_board': {
                'name': 'DaeWon Wood Board',
                'url': 'https://daewon-wood.co.kr',
                'type': 'b2b',
                'specialty': 'wood',
                'default_manufacturer': '대원우드보드',
                'categories': ['목재보드', '건축자재', '인테리어재료'],
                'max_concurrent': 2,
                'delay_range': (3.0, 5.0)
            },
            'daehan_mold': {
                'name': 'DaeHan Mold Solutions',
                'url': 'https://daehan-mold.co.kr',
                'type': 'b2b',
                'specialty': 'mold',
                'default_manufacturer': '대한몰드',
                'categories': ['몰드', '성형용품', '플라스틱가공'],
                'max_concurrent': 2,
                'delay_range': (4.0, 6.0)
            },
            
            # 📋 종이/인쇄 전문 (전문몰 타입)
            'dusung_paper': {
                'name': 'DuSung Paper Products',
                'url': 'https://dusung-paper.co.kr',
                'type': 'specialty',
                'specialty': 'paper',
                'default_manufacturer': '두성종이',
                'categories': ['인쇄용지', '포장지', '특수지'],
                'max_concurrent': 3,
                'delay_range': (2.5, 4.5)
            },
            'line_plus': {
                'name': 'LinePlus Printing Materials',
                'url': 'https://lineplus.co.kr',
                'type': 'specialty',
                'specialty': 'printing',
                'default_manufacturer': '라인플러스',
                'categories': ['인쇄재료', '제본용품', '출력용지'],
                'max_concurrent': 3,
                'delay_range': (2.0, 3.5)
            },
            'raytech_tabs': {
                'name': 'RayTech Tab Solutions',
                'url': 'https://raytech.co.kr',
                'type': 'specialty',
                'specialty': 'tabs',
                'default_manufacturer': '레이테크견출지',
                'categories': ['견출지', '인덱스', '분류용품'],
                'max_concurrent': 3,
                'delay_range': (2.0, 4.0)
            },
            
            # 🔧 기계/장비 (B2B 타입)
            'meca_line': {
                'name': 'MecaLine Industrial Equipment',
                'url': 'https://meca-line.co.kr',
                'type': 'b2b',
                'specialty': 'machinery',
                'default_manufacturer': '메카라인',
                'categories': ['산업장비', '자동화설비', '기계부품'],
                'max_concurrent': 2,
                'delay_range': (4.0, 7.0)
            },
            'munhwa_industrial': {
                'name': 'MunHwa Industrial Products',
                'url': 'https://munhwa-ind.co.kr',
                'type': 'b2b',
                'specialty': 'industrial',
                'default_manufacturer': '문화산업',
                'categories': ['산업용품', '공업재료', '기계공구'],
                'max_concurrent': 2,
                'delay_range': (3.5, 6.0)
            },
            
            # 🎨 디자인/시트지 (전문몰 타입)
            'berry_six_sheet': {
                'name': 'BerrySix Sheet Materials',
                'url': 'https://berry6.co.kr',
                'type': 'specialty',
                'specialty': 'sheet',
                'default_manufacturer': '베리식스 서진시트지',
                'categories': ['시트지', '인테리어필름', '광고시트'],
                'max_concurrent': 3,
                'delay_range': (2.5, 4.0)
            },
            
            # 🖨️ 복사기/사무기기 (기업몰/B2B 타입)
            'minolta_korea': {
                'name': 'Minolta Korea Office Solutions',
                'url': 'https://minolta.co.kr',
                'type': 'corporate',
                'specialty': 'office_equipment',
                'default_manufacturer': '미놀타',
                'parent_domain': 'https://www.konicaminolta.com',
                'categories': ['복사기', '프린터', '사무기기', '토너'],
                'max_concurrent': 3,
                'delay_range': (2.0, 4.0)
            },
            'minolta_service': {
                'name': 'Minolta Service Center',
                'url': 'https://minolta-service.co.kr',
                'type': 'corporate',
                'specialty': 'service',
                'default_manufacturer': '미놀타복사기수리',
                'parent_domain': 'https://minolta.co.kr',
                'categories': ['수리서비스', '정비용품', '소모품'],
                'max_concurrent': 2,
                'delay_range': (3.0, 5.0)
            },
            
            # 📦 유통/도매 (B2B 타입)
            'baewoo_trading': {
                'name': 'BaeWoo Trading Company',
                'url': 'https://baewoo.co.kr',
                'type': 'b2b',
                'specialty': 'trading',
                'default_manufacturer': '바우상사',
                'categories': ['도매상품', '유통용품', '상업재료'],
                'max_concurrent': 2,
                'delay_range': (3.0, 5.5)
            },
            'shinhwa_office': {
                'name': 'ShinHwa Office Solutions',
                'url': 'https://shinhwa-office.co.kr',
                'type': 'ecommerce',
                'specialty': 'office',
                'default_manufacturer': '신화오피스',
                'categories': ['사무용품', '오피스가구', '사무기기'],
                'max_concurrent': 4,
                'delay_range': (1.5, 3.0)
            },
            'shinhwa_bizplus': {
                'name': 'ShinHwa BizPlus Solutions',
                'url': 'https://bizplus.co.kr',
                'type': 'b2b',
                'specialty': 'business',
                'default_manufacturer': '신화오피스 비즈플러스',
                'categories': ['비즈니스솔루션', '사무시스템', '업무용품'],
                'max_concurrent': 3,
                'delay_range': (2.5, 4.5)
            },
            
            # 🎨 문구/미술 (전자상거래 타입)
            'amos_art': {
                'name': 'Amos Art Supplies',
                'url': 'https://amos.co.kr',
                'type': 'ecommerce',
                'specialty': 'art',
                'default_manufacturer': '아모스',
                'categories': ['미술용품', '크레파스', '물감', '점토'],
                'max_concurrent': 4,
                'delay_range': (1.5, 3.0)
            },
            'ibis_stationery': {
                'name': 'Ibis Stationery Products',
                'url': 'https://ibis.co.kr',
                'type': 'ecommerce',
                'specialty': 'stationery',
                'default_manufacturer': '아이비스',
                'categories': ['문구용품', '필기구', '사무용품'],
                'max_concurrent': 4,
                'delay_range': (2.0, 3.5)
            },
            
            # 🧴 생활용품 (기업몰 타입 - LG 계열)
            'lg_care_official': {
                'name': 'LG Household & Health Care',
                'url': 'https://lgcare-official.com',
                'type': 'corporate',
                'specialty': 'household',
                'default_manufacturer': '엘지생활건강',
                'parent_domain': 'https://www.lghnh.com',
                'categories': ['생활용품', '건강용품', '화장품'],
                'max_concurrent': 3,
                'delay_range': (2.0, 4.0)
            },
            'lg_care_distribution': {
                'name': 'LG Care Distribution Network',
                'url': 'https://lgcare-dist.co.kr',
                'type': 'b2b',
                'specialty': 'distribution',
                'default_manufacturer': '엘지생활건강 이조은유통',
                'categories': ['유통상품', '대량판매', '도매용품'],
                'max_concurrent': 2,
                'delay_range': (3.0, 5.0)
            },
            
            # 🔌 전자/전기 (B2B 타입)
            'keumsung_nt': {
                'name': 'KeumSung Electronics & NT',
                'url': 'https://keumsung.co.kr',
                'type': 'b2b',
                'specialty': 'electronics',
                'default_manufacturer': '금성케이엔티',
                'categories': ['전자부품', '전기용품', '통신장비'],
                'max_concurrent': 2,
                'delay_range': (3.5, 6.0)
            },
            'eagle_korea': {
                'name': 'Eagle Korea Industrial',
                'url': 'https://eagle-korea.co.kr',
                'type': 'b2b',
                'specialty': 'industrial',
                'default_manufacturer': '이글코리아',
                'categories': ['산업전자', '제어장비', '자동화부품'],
                'max_concurrent': 2,
                'delay_range': (4.0, 6.5)
            },
            
            # 🏠 생활/의료 (전문몰 타입)
            'litem_myhome': {
                'name': 'Litem Sismex MyHome',
                'url': 'https://litem-myhome.co.kr',
                'type': 'specialty',
                'specialty': 'home_medical',
                'default_manufacturer': '리템 시스멕스 마이홈',
                'categories': ['생활의료', '건강용품', '홈케어'],
                'max_concurrent': 3,
                'delay_range': (2.5, 4.0)
            },
            'samsung_ad': {
                'name': 'Samsung AD Materials',
                'url': 'https://samsung-ad.co.kr',
                'type': 'b2b',
                'specialty': 'advertising',
                'default_manufacturer': '삼성애드',
                'categories': ['광고재료', '디스플레이', '홍보용품'],
                'max_concurrent': 3,
                'delay_range': (2.5, 4.5)
            },
            'healthin_pharm': {
                'name': 'HealthIn Pharmaceutical',
                'url': 'https://healthin.co.kr',
                'type': 'specialty',
                'specialty': 'pharmaceutical',
                'default_manufacturer': '헬스인팜',
                'categories': ['의약품', '건강보조제', '의료용품'],
                'max_concurrent': 2,
                'delay_range': (3.0, 5.0)
            },
            
            # 🖨️ 복사/인쇄 (전문몰 타입)
            'copier_land': {
                'name': 'CopierLand Office Solutions',
                'url': 'https://copierland.co.kr',
                'type': 'specialty',
                'specialty': 'copying',
                'default_manufacturer': '카피어랜드',
                'categories': ['복사용품', '토너', '인쇄재료'],
                'max_concurrent': 3,
                'delay_range': (2.0, 3.5)
            },
            'hyundai_office': {
                'name': 'Hyundai Office Equipment',
                'url': 'https://hyundai-office.co.kr',
                'type': 'corporate',
                'specialty': 'office_equipment',
                'default_manufacturer': '현대오피스',
                'parent_domain': 'https://www.hyundai.co.kr',
                'categories': ['사무기기', '오피스솔루션', '복합기'],
                'max_concurrent': 3,
                'delay_range': (2.5, 4.0)
            }
        }
        
        # 관리 통계
        self.manager_stats = {
            'total_sites': len(self.sites_config),
            'sites_created': 0,
            'sites_failed': 0,
            'total_products_found': 0,
            'active_scrapers': 0,
            'start_time': None,
            'completion_time': None
        }
        
        # 활성 스크래퍼들
        self.active_scrapers: Dict[str, Any] = {}
    
    async def initialize_all_sites(self) -> Dict[str, Any]:
        """모든 사이트 스크래퍼 초기화"""
        logger.info(f"🚀 {self.manager_stats['total_sites']}개 사이트 템플릿 스크래퍼 초기화 시작")
        self.manager_stats['start_time'] = datetime.now()
        
        initialization_results = {
            'successful': [],
            'failed': [],
            'total_time': 0
        }
        
        # 타입별로 그룹화하여 병렬 처리
        sites_by_type = {}
        for site_key, config in self.sites_config.items():
            site_type = config['type']
            if site_type not in sites_by_type:
                sites_by_type[site_type] = []
            sites_by_type[site_type].append((site_key, config))
        
        # 타입별 병렬 초기화
        for site_type, sites in sites_by_type.items():
            logger.info(f"🔧 {site_type} 타입 사이트 {len(sites)}개 초기화 중...")
            
            # 같은 타입의 사이트들을 병렬로 초기화
            tasks = []
            for site_key, config in sites:
                task = self._initialize_single_site(site_key, config)
                tasks.append(task)
            
            # 병렬 실행
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(results):
                site_key, config = sites[i]
                if isinstance(result, Exception):
                    logger.error(f"❌ {site_key} 초기화 실패: {result}")
                    initialization_results['failed'].append({
                        'site': site_key,
                        'error': str(result),
                        'config': config
                    })
                    self.manager_stats['sites_failed'] += 1
                else:
                    logger.success(f"✅ {site_key} 초기화 성공")
                    initialization_results['successful'].append({
                        'site': site_key,
                        'scraper': result,
                        'config': config
                    })
                    self.active_scrapers[site_key] = result
                    self.manager_stats['sites_created'] += 1
            
            # 타입별 초기화 간 딜레이
            await asyncio.sleep(2)
        
        self.manager_stats['active_scrapers'] = len(self.active_scrapers)
        
        logger.info(f"📊 초기화 완료 - 성공: {self.manager_stats['sites_created']}개, 실패: {self.manager_stats['sites_failed']}개")
        return initialization_results
    
    async def _initialize_single_site(self, site_key: str, config: Dict[str, Any]) -> Any:
        """단일 사이트 스크래퍼 초기화"""
        try:
            # 템플릿 팩토리로 스크래퍼 생성
            scraper = ScraperTemplateFactory.create_scraper(
                site_name=config['name'],
                base_url=config['url'],
                site_config=config,
                imweb_client=self.imweb_client,
                stealth_manager=self.stealth_manager
            )
            
            # 스크래퍼 초기화
            await scraper.initialize()
            
            return scraper
            
        except Exception as e:
            logger.error(f"❌ {site_key} 스크래퍼 생성/초기화 실패: {e}")
            raise e
    
    async def run_all_scrapers(self, max_concurrent: int = 5) -> Dict[str, Any]:
        """모든 스크래퍼 실행"""
        if not self.active_scrapers:
            logger.warning("⚠️ 활성화된 스크래퍼가 없습니다. 먼저 initialize_all_sites()를 실행하세요.")
            return {'error': 'No active scrapers'}
        
        logger.info(f"🚀 {len(self.active_scrapers)}개 사이트 동시 스크래핑 시작 (최대 동시 실행: {max_concurrent}개)")
        
        scraping_results = {
            'completed': [],
            'failed': [],
            'total_products': 0,
            'total_time': 0
        }
        
        # 세마포어로 동시 실행 수 제한
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def run_single_scraper(site_key: str, scraper: Any) -> Dict[str, Any]:
            async with semaphore:
                try:
                    logger.info(f"🎯 {site_key} 스크래핑 시작...")
                    start_time = datetime.now()
                    
                    # 스크래퍼 실행
                    session = await scraper.scrape_all_categories()
                    
                    # 통계 수집
                    stats = scraper.get_comprehensive_stats()
                    end_time = datetime.now()
                    duration = (end_time - start_time).total_seconds()
                    
                    result = {
                        'site': site_key,
                        'products_found': stats.get('total_products_scraped', 0),
                        'categories_scraped': stats.get('categories_scraped', 0),
                        'success_rate': stats.get('success_rate', 0),
                        'duration_seconds': duration,
                        'session': session
                    }
                    
                    logger.success(f"✅ {site_key} 완료 - {result['products_found']}개 상품, {duration:.1f}초")
                    return result
                    
                except Exception as e:
                    logger.error(f"❌ {site_key} 스크래핑 실패: {e}")
                    return {
                        'site': site_key,
                        'error': str(e),
                        'products_found': 0,
                        'duration_seconds': 0
                    }
        
        # 모든 스크래퍼 병렬 실행
        tasks = [
            run_single_scraper(site_key, scraper) 
            for site_key, scraper in self.active_scrapers.items()
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 결과 분류
        for result in results:
            if isinstance(result, Exception):
                scraping_results['failed'].append({'error': str(result)})
            elif 'error' in result:
                scraping_results['failed'].append(result)
            else:
                scraping_results['completed'].append(result)
                scraping_results['total_products'] += result['products_found']
        
        self.manager_stats['total_products_found'] = scraping_results['total_products']
        self.manager_stats['completion_time'] = datetime.now()
        
        # 전체 통계
        total_time = (self.manager_stats['completion_time'] - self.manager_stats['start_time']).total_seconds()
        scraping_results['total_time'] = total_time
        
        logger.info(f"📊 전체 스크래핑 완료:")
        logger.info(f"  - 성공: {len(scraping_results['completed'])}개 사이트")
        logger.info(f"  - 실패: {len(scraping_results['failed'])}개 사이트")  
        logger.info(f"  - 총 상품: {scraping_results['total_products']}개")
        logger.info(f"  - 총 소요시간: {total_time:.1f}초")
        
        return scraping_results
    
    async def upload_all_to_imweb(self, scraping_results: Dict[str, Any]) -> Dict[str, Any]:
        """모든 스크래핑 결과를 아임웹에 업로드"""
        logger.info("📤 아임웹 대량 업로드 시작...")
        
        upload_results = {
            'successful_uploads': 0,
            'failed_uploads': 0,
            'total_products_uploaded': 0,
            'upload_errors': []
        }
        
        for result in scraping_results['completed']:
            try:
                site_key = result['site']
                session = result['session']
                products = session.scraped_products
                
                if not products:
                    continue
                
                logger.info(f"📤 {site_key} - {len(products)}개 상품 업로드 중...")
                
                # 배치 업로드 (10개씩)
                batch_size = 10
                for i in range(0, len(products), batch_size):
                    batch = products[i:i + batch_size]
                    
                    try:
                        # 아임웹 API로 업로드
                        for product in batch:
                            await self.imweb_client.create_product(product.to_imweb_format())
                            upload_results['total_products_uploaded'] += 1
                        
                        # 배치 간 딜레이
                        await asyncio.sleep(1)
                        
                    except Exception as e:
                        logger.warning(f"⚠️ {site_key} 배치 업로드 실패: {e}")
                        upload_results['upload_errors'].append({
                            'site': site_key,
                            'batch_start': i,
                            'error': str(e)
                        })
                        upload_results['failed_uploads'] += len(batch)
                        continue
                
                upload_results['successful_uploads'] += 1
                logger.success(f"✅ {site_key} 업로드 완료")
                
            except Exception as e:
                logger.error(f"❌ {result['site']} 업로드 처리 실패: {e}")
                upload_results['failed_uploads'] += 1
                upload_results['upload_errors'].append({
                    'site': result['site'],
                    'error': str(e)
                })
        
        logger.info(f"📊 아임웹 업로드 완료:")
        logger.info(f"  - 성공 사이트: {upload_results['successful_uploads']}개")
        logger.info(f"  - 실패 사이트: {upload_results['failed_uploads']}개") 
        logger.info(f"  - 총 업로드 상품: {upload_results['total_products_uploaded']}개")
        
        return upload_results
    
    async def run_complete_pipeline(self) -> Dict[str, Any]:
        """완전 자동화 파이프라인 실행"""
        logger.info("🎯 완전 자동화 파이프라인 시작 - 29개 사이트 ultrathink 모드")
        
        pipeline_results = {
            'initialization': None,
            'scraping': None,
            'upload': None,
            'total_duration': 0,
            'success_rate': 0
        }
        
        start_time = datetime.now()
        
        try:
            # 1단계: 모든 사이트 초기화
            logger.info("🔧 1단계: 사이트 초기화")
            init_results = await self.initialize_all_sites()
            pipeline_results['initialization'] = init_results
            
            if not self.active_scrapers:
                logger.error("❌ 초기화된 스크래퍼가 없어 파이프라인 중단")
                return pipeline_results
            
            # 2단계: 모든 사이트 스크래핑
            logger.info("🕷️ 2단계: 대량 스크래핑 실행")
            scraping_results = await self.run_all_scrapers()
            pipeline_results['scraping'] = scraping_results
            
            # 3단계: 아임웹 업로드
            logger.info("📤 3단계: 아임웹 업로드")
            upload_results = await self.upload_all_to_imweb(scraping_results)
            pipeline_results['upload'] = upload_results
            
            # 전체 통계 계산
            end_time = datetime.now()
            pipeline_results['total_duration'] = (end_time - start_time).total_seconds()
            
            # 성공률 계산
            total_attempts = self.manager_stats['total_sites']
            successful_sites = len(scraping_results['completed'])
            pipeline_results['success_rate'] = (successful_sites / total_attempts) * 100 if total_attempts > 0 else 0
            
            logger.success(f"🎉 완전 자동화 파이프라인 완료!")
            logger.info(f"📊 최종 결과:")
            logger.info(f"  - 전체 사이트: {total_attempts}개")
            logger.info(f"  - 성공 사이트: {successful_sites}개")
            logger.info(f"  - 성공률: {pipeline_results['success_rate']:.1f}%")
            logger.info(f"  - 총 상품: {scraping_results['total_products']}개")
            logger.info(f"  - 업로드 상품: {upload_results['total_products_uploaded']}개")
            logger.info(f"  - 총 소요시간: {pipeline_results['total_duration']:.1f}초")
            
        except Exception as e:
            logger.error(f"❌ 파이프라인 실행 실패: {e}")
            pipeline_results['error'] = str(e)
        
        return pipeline_results
    
    def get_manager_stats(self) -> Dict[str, Any]:
        """템플릿 매니저 통계 반환"""
        return {
            **self.manager_stats,
            'sites_config': self.sites_config,
            'active_scrapers_count': len(self.active_scrapers),
            'site_types_distribution': self._get_site_types_distribution()
        }
    
    def _get_site_types_distribution(self) -> Dict[str, int]:
        """사이트 타입별 분포"""
        distribution = {}
        for config in self.sites_config.values():
            site_type = config['type']
            distribution[site_type] = distribution.get(site_type, 0) + 1
        return distribution

# 편의 함수
async def run_template_manager_pipeline(imweb_client, stealth_manager) -> Dict[str, Any]:
    """템플릿 매니저 전체 파이프라인 실행"""
    manager = TemplateManager(imweb_client, stealth_manager)
    return await manager.run_complete_pipeline()

if __name__ == "__main__":
    # 템플릿 매니저 테스트
    async def test_template_manager():
        logger.info("🧪 템플릿 매니저 테스트 시작")
        
        from unittest.mock import Mock
        
        # Mock 클라이언트들
        imweb_client = Mock()
        stealth_manager = Mock()
        stealth_manager.is_initialized = True
        
        # 템플릿 매니저 생성
        manager = TemplateManager(imweb_client, stealth_manager)
        
        # 통계 확인
        stats = manager.get_manager_stats()
        logger.info(f"📊 관리 대상 사이트: {stats['total_sites']}개")
        logger.info(f"📊 사이트 타입 분포: {stats['site_types_distribution']}")
        
        # 초기화 테스트 (일부 사이트만)
        test_sites = dict(list(manager.sites_config.items())[:3])  # 처음 3개만 테스트
        manager.sites_config = test_sites
        manager.manager_stats['total_sites'] = len(test_sites)
        
        init_results = await manager.initialize_all_sites()
        logger.info(f"✅ 테스트 초기화 완료: {len(init_results['successful'])}개 성공")
        
        logger.success("✅ 템플릿 매니저 테스트 완료")
    
    asyncio.run(test_template_manager())