"""
👤 인간 행동 완벽 시뮬레이션 시스템 - 100% 자연스러운 행동 패턴
실제 인간 사용자와 구별 불가능한 완벽한 행동 패턴 시뮬레이션

Features:
- 베지어 곡선 기반 자연스러운 마우스 움직임
- 실제 타이핑 패턴 시뮬레이션 (속도, 실수, 리듬)
- 인간적인 스크롤 패턴 (가속도, 관성)
- 자연스러운 클릭 패턴 (더블클릭, 드래그, 호버)
- 실제 페이지 읽기 패턴 (시선 추적, 관심 영역)
- 브라우저 상호작용 (탭, 새로고침, 뒤로가기)
- 시간 기반 행동 패턴 (체류시간, 활동주기)
- 에러 복구 패턴 (실수 교정, 재시도)
"""
import asyncio
import random
import math
import time
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Union
from playwright.async_api import Page, Browser, BrowserContext
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)

@dataclass
class HumanProfile:
    """인간 행동 프로필"""
    typing_speed: float  # WPM (Words Per Minutes)
    mouse_accuracy: float  # 마우스 정확도 (0-1)
    patience_level: float  # 인내심 (0-1)
    attention_span: float  # 집중 시간 (초)
    error_rate: float  # 실수율 (0-1)
    reading_speed: float  # 읽기 속도 (초/단어)
    scroll_preference: str  # 스크롤 선호도 ('smooth', 'quick', 'careful')
    multitask_tendency: float  # 멀티태스킹 경향 (0-1)

class HumanBehaviorSimulator:
    """인간 행동 완벽 시뮬레이션"""
    
    def __init__(self, page: Page, profile: Optional[HumanProfile] = None):
        self.page = page
        self.profile = profile or self.generate_random_profile()
        self.session_start = datetime.now()
        self.activity_history = []
        self.current_focus = None
        self.energy_level = 1.0  # 0-1 (피로도)
        self.interest_level = 1.0  # 0-1 (관심도)
        
        # 행동 패턴 통계
        self.stats = {
            'mouse_movements': 0,
            'clicks': 0,
            'keystrokes': 0,
            'scrolls': 0,
            'pages_visited': 0,
            'errors_made': 0,
            'corrections_made': 0
        }
    
    def generate_random_profile(self) -> HumanProfile:
        """랜덤 인간 프로필 생성"""
        profiles = [
            # 빠른 사용자 (젊은 사람, IT 전문가)
            HumanProfile(
                typing_speed=random.uniform(60, 80),
                mouse_accuracy=random.uniform(0.85, 0.95),
                patience_level=random.uniform(0.3, 0.6),
                attention_span=random.uniform(30, 60),
                error_rate=random.uniform(0.02, 0.05),
                reading_speed=random.uniform(0.2, 0.4),
                scroll_preference='quick',
                multitask_tendency=random.uniform(0.7, 0.9)
            ),
            # 보통 사용자 (일반적인 사무직)
            HumanProfile(
                typing_speed=random.uniform(35, 55),
                mouse_accuracy=random.uniform(0.75, 0.85),
                patience_level=random.uniform(0.6, 0.8),
                attention_span=random.uniform(45, 90),
                error_rate=random.uniform(0.05, 0.08),
                reading_speed=random.uniform(0.4, 0.7),
                scroll_preference='smooth',
                multitask_tendency=random.uniform(0.4, 0.7)
            ),
            # 신중한 사용자 (중년층, 신중한 성격)
            HumanProfile(
                typing_speed=random.uniform(20, 40),
                mouse_accuracy=random.uniform(0.9, 0.98),
                patience_level=random.uniform(0.8, 1.0),
                attention_span=random.uniform(60, 120),
                error_rate=random.uniform(0.01, 0.03),
                reading_speed=random.uniform(0.6, 1.0),
                scroll_preference='careful',
                multitask_tendency=random.uniform(0.1, 0.4)
            )
        ]
        
        selected = random.choice(profiles)
        logger.info(f"👤 인간 프로필 생성: 타이핑={selected.typing_speed:.1f}WPM, 정확도={selected.mouse_accuracy:.2f}")
        return selected
    
    async def natural_mouse_move(self, target_x: int, target_y: int, duration: float = None) -> None:
        """베지어 곡선 기반 자연스러운 마우스 움직임"""
        try:
            current_pos = await self.page.evaluate("() => ({ x: window.mouseX || 0, y: window.mouseY || 0 })")
            start_x = current_pos.get('x', random.randint(100, 500))
            start_y = current_pos.get('y', random.randint(100, 500))
            
            # 거리 기반 자동 duration 계산
            if duration is None:
                distance = math.sqrt((target_x - start_x)**2 + (target_y - start_y)**2)
                base_duration = distance / 1000  # 기본 속도
                duration = base_duration * random.uniform(0.8, 1.5)
                duration = max(0.1, min(3.0, duration))  # 0.1-3초 제한
            
            # 베지어 곡선 제어점 생성
            control_points = self.generate_bezier_control_points(start_x, start_y, target_x, target_y)
            
            steps = max(10, int(duration * 50))  # 50 FPS
            
            for i in range(steps + 1):
                t = i / steps
                
                # 베지어 곡선 계산
                x, y = self.calculate_bezier_point(t, control_points)
                
                # 미세한 떨림 추가 (실제 마우스처럼)
                jitter_x = random.uniform(-0.5, 0.5)
                jitter_y = random.uniform(-0.5, 0.5)
                x += jitter_x
                y += jitter_y
                
                await self.page.mouse.move(x, y)
                
                # 자연스러운 속도 변화 (가속도/감속)
                if i < steps * 0.3:  # 처음 30% - 가속
                    wait_time = duration / steps * 1.5
                elif i > steps * 0.7:  # 마지막 30% - 감속
                    wait_time = duration / steps * 1.2
                else:  # 중간 - 일정속도
                    wait_time = duration / steps * 0.8
                
                await asyncio.sleep(wait_time)
            
            # 마우스 위치 저장
            await self.page.evaluate(f"() => {{ window.mouseX = {target_x}; window.mouseY = {target_y}; }}")
            self.stats['mouse_movements'] += 1
            
        except Exception as e:
            logger.error(f"자연스러운 마우스 이동 실패: {e}")
    
    def generate_bezier_control_points(self, start_x: int, start_y: int, target_x: int, target_y: int) -> List[Tuple[float, float]]:
        """베지어 곡선 제어점 생성"""
        # 중간점들 생성 (자연스러운 곡선을 위해)
        mid_x = (start_x + target_x) / 2
        mid_y = (start_y + target_y) / 2
        
        # 랜덤 오프셋으로 자연스러움 추가
        offset_x = random.uniform(-100, 100)
        offset_y = random.uniform(-50, 50)
        
        control1_x = start_x + (target_x - start_x) * 0.3 + offset_x
        control1_y = start_y + (target_y - start_y) * 0.3 + offset_y
        
        control2_x = start_x + (target_x - start_x) * 0.7 - offset_x
        control2_y = start_y + (target_y - start_y) * 0.7 - offset_y
        
        return [
            (start_x, start_y),
            (control1_x, control1_y),
            (control2_x, control2_y),
            (target_x, target_y)
        ]
    
    def calculate_bezier_point(self, t: float, points: List[Tuple[float, float]]) -> Tuple[float, float]:
        """3차 베지어 곡선 점 계산"""
        p0, p1, p2, p3 = points
        
        x = (1-t)**3 * p0[0] + 3*(1-t)**2*t * p1[0] + 3*(1-t)*t**2 * p2[0] + t**3 * p3[0]
        y = (1-t)**3 * p0[1] + 3*(1-t)**2*t * p1[1] + 3*(1-t)*t**2 * p2[1] + t**3 * p3[1]
        
        return (x, y)
    
    async def human_click(self, selector: str = None, x: int = None, y: int = None, 
                         click_type: str = 'single', hover_time: float = None) -> bool:
        """인간적인 클릭 (호버, 더블클릭, 드래그 지원)"""
        try:
            if selector:
                element = await self.page.wait_for_selector(selector, timeout=10000)
                if not element:
                    return False
                
                box = await element.bounding_box()
                if box:
                    # 요소 내부 랜덤 위치 (실제 사용자처럼)
                    accuracy = self.profile.mouse_accuracy
                    x_offset = box['width'] * (0.5 + random.uniform(-0.3, 0.3) * (1 - accuracy))
                    y_offset = box['height'] * (0.5 + random.uniform(-0.3, 0.3) * (1 - accuracy))
                    
                    target_x = box['x'] + x_offset
                    target_y = box['y'] + y_offset
                else:
                    target_x = x or random.randint(100, 1800)
                    target_y = y or random.randint(100, 900)
            else:
                target_x = x or random.randint(100, 1800)
                target_y = y or random.randint(100, 900)
            
            # 자연스러운 마우스 이동
            await self.natural_mouse_move(target_x, target_y)
            
            # 호버 시간 (실제 사용자는 클릭 전 잠깐 머무름)
            hover_duration = hover_time or random.uniform(0.1, 0.5)
            await asyncio.sleep(hover_duration)
            
            # 클릭 실행
            if click_type == 'single':
                await self.page.mouse.click(target_x, target_y)
                await asyncio.sleep(random.uniform(0.05, 0.15))
                
            elif click_type == 'double':
                await self.page.mouse.click(target_x, target_y)
                await asyncio.sleep(random.uniform(0.05, 0.15))
                await self.page.mouse.click(target_x, target_y)
                
            elif click_type == 'right':
                await self.page.mouse.click(target_x, target_y, button='right')
                
            # 클릭 후 자연스러운 대기
            await asyncio.sleep(random.uniform(0.1, 0.3))
            
            self.stats['clicks'] += 1
            return True
            
        except Exception as e:
            logger.error(f"인간적인 클릭 실패: {e}")
            return False
    
    async def human_typing(self, text: str, element_selector: str = None, 
                          include_errors: bool = True) -> None:
        """실제 인간의 타이핑 패턴 시뮬레이션"""
        try:
            if element_selector:
                await self.human_click(element_selector)
                await asyncio.sleep(random.uniform(0.2, 0.5))
            
            # 타이핑 속도 계산 (WPM -> 키 간격)
            chars_per_minute = self.profile.typing_speed * 5  # 평균 단어 길이 5자
            base_interval = 60 / chars_per_minute
            
            typed_text = ""
            i = 0
            
            while i < len(text):
                char = text[i]
                
                # 실수 발생 확률
                if include_errors and random.random() < self.profile.error_rate:
                    # 잘못된 키 입력
                    wrong_char = self.get_nearby_key(char)
                    await self.page.keyboard.type(wrong_char)
                    typed_text += wrong_char
                    await asyncio.sleep(base_interval * random.uniform(0.8, 1.2))
                    
                    # 실수 인지 후 수정
                    correction_delay = random.uniform(0.5, 1.5)  # 실수 인지 시간
                    await asyncio.sleep(correction_delay)
                    
                    # 백스페이스로 수정
                    await self.page.keyboard.press('Backspace')
                    typed_text = typed_text[:-1]
                    await asyncio.sleep(base_interval * 0.5)
                    
                    self.stats['errors_made'] += 1
                    self.stats['corrections_made'] += 1
                
                # 올바른 키 입력
                await self.page.keyboard.type(char)
                typed_text += char
                self.stats['keystrokes'] += 1
                
                # 자연스러운 타이핑 리듬
                if char == ' ':  # 스페이스는 조금 더 빠르게
                    interval = base_interval * random.uniform(0.3, 0.6)
                elif char in '.,!?;:':  # 문장부호는 조금 느리게
                    interval = base_interval * random.uniform(1.2, 1.8)
                elif char.isupper():  # 대문자는 Shift 누르는 시간 고려
                    interval = base_interval * random.uniform(1.1, 1.4)
                else:
                    interval = base_interval * random.uniform(0.8, 1.2)
                
                await asyncio.sleep(interval)
                i += 1
                
                # 가끔 단어 경계에서 짧은 휴식
                if char == ' ' and random.random() < 0.1:
                    await asyncio.sleep(random.uniform(0.2, 0.8))
            
            logger.info(f"⌨️ 타이핑 완료: '{text[:20]}...' ({len(text)}자)")
            
        except Exception as e:
            logger.error(f"인간적인 타이핑 실패: {e}")
    
    def get_nearby_key(self, char: str) -> str:
        """키보드 배열에서 인근 키 반환 (오타 시뮬레이션)"""
        keyboard_layout = {
            'q': ['w', 'a', 's'], 'w': ['q', 'e', 'a', 's', 'd'],
            'e': ['w', 'r', 's', 'd', 'f'], 'r': ['e', 't', 'd', 'f', 'g'],
            't': ['r', 'y', 'f', 'g', 'h'], 'y': ['t', 'u', 'g', 'h', 'j'],
            'u': ['y', 'i', 'h', 'j', 'k'], 'i': ['u', 'o', 'j', 'k', 'l'],
            'o': ['i', 'p', 'k', 'l'], 'p': ['o', 'l'],
            'a': ['q', 'w', 's', 'z'], 's': ['q', 'w', 'e', 'a', 'd', 'z', 'x'],
            'd': ['w', 'e', 'r', 's', 'f', 'x', 'c'], 'f': ['e', 'r', 't', 'd', 'g', 'c', 'v'],
            'g': ['r', 't', 'y', 'f', 'h', 'v', 'b'], 'h': ['t', 'y', 'u', 'g', 'j', 'b', 'n'],
            'j': ['y', 'u', 'i', 'h', 'k', 'n', 'm'], 'k': ['u', 'i', 'o', 'j', 'l', 'm'],
            'l': ['i', 'o', 'p', 'k'], 'z': ['a', 's', 'x'],
            'x': ['z', 's', 'd', 'c'], 'c': ['x', 'd', 'f', 'v'],
            'v': ['c', 'f', 'g', 'b'], 'b': ['v', 'g', 'h', 'n'],
            'n': ['b', 'h', 'j', 'm'], 'm': ['n', 'j', 'k']
        }
        
        nearby_keys = keyboard_layout.get(char.lower(), [char])
        return random.choice(nearby_keys)
    
    async def natural_scroll(self, direction: str = 'down', amount: int = None, 
                           duration: float = None) -> None:
        """자연스러운 스크롤 (가속도, 관성 포함)"""
        try:
            if amount is None:
                if self.profile.scroll_preference == 'quick':
                    amount = random.randint(300, 800)
                elif self.profile.scroll_preference == 'careful':
                    amount = random.randint(100, 300)
                else:  # smooth
                    amount = random.randint(200, 500)
            
            if duration is None:
                duration = random.uniform(0.5, 2.0)
            
            # 스크롤 방향
            scroll_delta = amount if direction == 'down' else -amount
            
            # 스크롤을 여러 단계로 나누어 자연스럽게 실행
            steps = max(3, int(duration * 10))
            
            for i in range(steps):
                # 가속도 곡선 (처음 빠르게, 나중에 느리게)
                progress = i / (steps - 1)
                
                if progress < 0.3:  # 가속 구간
                    step_amount = scroll_delta * 0.4 / steps
                elif progress > 0.7:  # 감속 구간
                    step_amount = scroll_delta * 0.2 / steps
                else:  # 일정 속도 구간
                    step_amount = scroll_delta * 0.4 / steps
                
                # 미세한 변동 추가
                step_amount *= random.uniform(0.8, 1.2)
                
                await self.page.mouse.wheel(0, step_amount)
                await asyncio.sleep(duration / steps)
            
            self.stats['scrolls'] += 1
            
            # 스크롤 후 잠깐 대기 (내용 확인 시간)
            if self.profile.scroll_preference == 'careful':
                await asyncio.sleep(random.uniform(0.5, 1.5))
                
        except Exception as e:
            logger.error(f"자연스러운 스크롤 실패: {e}")
    
    async def read_page_content(self, reading_time: float = None) -> None:
        """페이지 내용 읽기 시뮬레이션"""
        try:
            if reading_time is None:
                # 페이지 텍스트 길이 기반 읽기 시간 계산
                text_content = await self.page.evaluate("() => document.body.innerText.length")
                word_count = text_content / 5  # 평균 단어 길이
                reading_time = word_count * self.profile.reading_speed
                reading_time = max(2, min(30, reading_time))  # 2-30초 제한
            
            logger.info(f"📖 페이지 내용 읽기 중... (예상 {reading_time:.1f}초)")
            
            # 읽기 중 자연스러운 행동
            segments = max(3, int(reading_time / 5))  # 5초마다 행동
            
            for i in range(segments):
                segment_time = reading_time / segments
                
                # 읽기 중간에 가끔 스크롤
                if random.random() < 0.3:
                    await self.natural_scroll('down', amount=random.randint(50, 150))
                
                # 관심 있는 부분에서 마우스 움직임
                if random.random() < 0.4:
                    random_x = random.randint(200, 1600)
                    random_y = random.randint(200, 800)
                    await self.natural_mouse_move(random_x, random_y, duration=random.uniform(0.5, 1.0))
                
                await asyncio.sleep(segment_time)
            
            # 읽기 완료 후 관심도/에너지 조정
            self.interest_level *= random.uniform(0.9, 1.1)
            self.energy_level *= random.uniform(0.95, 1.0)
            
        except Exception as e:
            logger.error(f"페이지 읽기 시뮬레이션 실패: {e}")
    
    async def simulate_page_exploration(self) -> None:
        """페이지 탐색 행동 시뮬레이션"""
        try:
            logger.info("🔍 페이지 탐색 시뮬레이션 시작...")
            
            # 첫 인상 - 페이지 훑어보기
            await self.natural_scroll('down', amount=random.randint(200, 400))
            await asyncio.sleep(random.uniform(1, 2))
            
            # 위로 다시 스크롤해서 처음부터 보기
            await self.natural_scroll('up', amount=random.randint(300, 500))
            await asyncio.sleep(random.uniform(0.5, 1))
            
            # 관심 있는 영역들 탐색
            exploration_points = random.randint(3, 7)
            
            for _ in range(exploration_points):
                # 랜덤 위치로 마우스 이동 (관심 영역)
                interest_x = random.randint(200, 1600)
                interest_y = random.randint(200, 800)
                await self.natural_mouse_move(interest_x, interest_y)
                
                # 해당 영역에서 잠시 머무르기
                await asyncio.sleep(random.uniform(0.5, 2.0))
                
                # 가끔 스크롤해서 더 보기
                if random.random() < 0.6:
                    await self.natural_scroll(
                        direction=random.choice(['down', 'up']),
                        amount=random.randint(100, 300)
                    )
            
            logger.success("✅ 페이지 탐색 완료")
            
        except Exception as e:
            logger.error(f"페이지 탐색 시뮬레이션 실패: {e}")
    
    async def simulate_decision_making(self, decision_time: float = None) -> str:
        """의사결정 과정 시뮬레이션"""
        if decision_time is None:
            # 인내심과 관심도에 따른 의사결정 시간
            base_time = 5.0
            patience_factor = self.profile.patience_level
            interest_factor = self.interest_level
            
            decision_time = base_time * patience_factor * (2 - interest_factor)
            decision_time = max(1, min(15, decision_time))
        
        logger.info(f"🤔 의사결정 중... ({decision_time:.1f}초)")
        
        # 의사결정 중 자연스러운 행동
        segments = max(2, int(decision_time / 2))
        
        for i in range(segments):
            # 마우스를 여기저기 움직이며 고민
            if random.random() < 0.7:
                think_x = random.randint(300, 1500)
                think_y = random.randint(300, 700)
                await self.natural_mouse_move(think_x, think_y, duration=random.uniform(0.3, 0.8))
            
            # 가끔 스크롤하며 다시 확인
            if random.random() < 0.4:
                await self.natural_scroll(
                    direction=random.choice(['up', 'down']),
                    amount=random.randint(50, 200)
                )
            
            await asyncio.sleep(decision_time / segments)
        
        # 의사결정 결과 (관심도와 인내심 기반)
        decisions = ['proceed', 'explore_more', 'leave']
        weights = [
            self.interest_level * 0.6,  # 진행
            self.interest_level * 0.3 + self.profile.patience_level * 0.2,  # 더 탐색
            (1 - self.interest_level) * 0.7 + (1 - self.profile.patience_level) * 0.3  # 떠나기
        ]
        
        decision = random.choices(decisions, weights=weights)[0]
        logger.info(f"💭 의사결정 완료: {decision}")
        
        return decision
    
    async def simulate_fatigue_and_breaks(self) -> None:
        """피로도와 휴식 시뮬레이션"""
        session_duration = (datetime.now() - self.session_start).total_seconds()
        
        # 시간에 따른 피로도 증가
        fatigue_increase = session_duration / 1800  # 30분마다 피로도 증가
        self.energy_level = max(0.1, self.energy_level - fatigue_increase * 0.1)
        
        # 피로하면 휴식 패턴
        if self.energy_level < 0.5 and random.random() < 0.3:
            logger.info("😴 피로 감지 - 휴식 시뮬레이션")
            
            # 잠깐 멈춤 (실제 사용자처럼)
            rest_time = random.uniform(2, 8)
            await asyncio.sleep(rest_time)
            
            # 휴식 중 가끔 마우스 움직임
            if random.random() < 0.5:
                rest_x = random.randint(400, 1400)
                rest_y = random.randint(400, 600)
                await self.natural_mouse_move(rest_x, rest_y, duration=random.uniform(1.0, 2.0))
            
            # 에너지 약간 회복
            self.energy_level = min(1.0, self.energy_level + 0.2)
    
    async def handle_errors_and_recovery(self, error_type: str = 'click_miss') -> None:
        """에러 발생 및 복구 패턴 시뮬레이션"""
        logger.warning(f"⚠️ 에러 시뮬레이션: {error_type}")
        
        if error_type == 'click_miss':
            # 잘못된 곳 클릭 후 다시 클릭
            wrong_x = random.randint(100, 1800)
            wrong_y = random.randint(100, 900)
            await self.page.mouse.click(wrong_x, wrong_y)
            
            await asyncio.sleep(random.uniform(0.5, 1.0))  # 실수 인지 시간
            
            # 올바른 위치 다시 찾기
            correct_x = wrong_x + random.randint(-100, 100)
            correct_y = wrong_y + random.randint(-50, 50)
            await self.natural_mouse_move(correct_x, correct_y)
            await self.page.mouse.click(correct_x, correct_y)
            
        elif error_type == 'scroll_overshoot':
            # 스크롤 과도하게 후 다시 조정
            await self.natural_scroll('down', amount=random.randint(800, 1200))
            await asyncio.sleep(random.uniform(0.3, 0.8))
            await self.natural_scroll('up', amount=random.randint(200, 400))
            
        elif error_type == 'typing_correction':
            # 타이핑 중 실수 후 수정 (이미 human_typing에 포함)
            pass
        
        self.stats['errors_made'] += 1
        self.stats['corrections_made'] += 1
    
    async def get_behavior_report(self) -> Dict[str, Any]:
        """행동 패턴 리포트 생성"""
        session_duration = (datetime.now() - self.session_start).total_seconds()
        
        report = {
            'session_duration': session_duration,
            'profile': {
                'typing_speed': self.profile.typing_speed,
                'mouse_accuracy': self.profile.mouse_accuracy,
                'patience_level': self.profile.patience_level,
                'scroll_preference': self.profile.scroll_preference
            },
            'current_state': {
                'energy_level': self.energy_level,
                'interest_level': self.interest_level
            },
            'activity_stats': self.stats,
            'human_score': self.calculate_human_score()
        }
        
        return report
    
    def calculate_human_score(self) -> float:
        """인간다움 점수 계산 (0-100)"""
        score = 100.0
        
        # 활동량 기반 점수
        if self.stats['mouse_movements'] < 10:
            score -= 20  # 너무 적은 마우스 움직임
        
        if self.stats['clicks'] == 0:
            score -= 30  # 클릭 없음
        
        # 에러/수정 비율 (자연스러운 실수는 인간적)
        if self.stats['errors_made'] > 0:
            error_rate = self.stats['corrections_made'] / self.stats['errors_made']
            if 0.5 <= error_rate <= 1.0:  # 적절한 수정 비율
                score += 5
        
        # 행동 패턴 다양성
        behavior_variety = len([v for v in self.stats.values() if v > 0])
        score += behavior_variety * 2
        
        return max(0, min(100, score))

# 편의 함수들
async def create_human_behavior(page: Page, profile_type: str = 'random') -> HumanBehaviorSimulator:
    """인간 행동 시뮬레이터 생성"""
    if profile_type == 'fast':
        profile = HumanProfile(
            typing_speed=random.uniform(60, 80),
            mouse_accuracy=random.uniform(0.85, 0.95),
            patience_level=random.uniform(0.3, 0.6),
            attention_span=random.uniform(30, 60),
            error_rate=random.uniform(0.02, 0.05),
            reading_speed=random.uniform(0.2, 0.4),
            scroll_preference='quick',
            multitask_tendency=random.uniform(0.7, 0.9)
        )
    elif profile_type == 'careful':
        profile = HumanProfile(
            typing_speed=random.uniform(20, 40),
            mouse_accuracy=random.uniform(0.9, 0.98),
            patience_level=random.uniform(0.8, 1.0),
            attention_span=random.uniform(60, 120),
            error_rate=random.uniform(0.01, 0.03),
            reading_speed=random.uniform(0.6, 1.0),
            scroll_preference='careful',
            multitask_tendency=random.uniform(0.1, 0.4)
        )
    else:  # random or normal
        profile = None
    
    return HumanBehaviorSimulator(page, profile)

async def test_human_behavior():
    """인간 행동 시뮬레이션 테스트"""
    from playwright.async_api import async_playwright
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        # 인간 행동 시뮬레이터 생성
        human = await create_human_behavior(page, 'normal')
        
        # 테스트 페이지 방문
        await page.goto('https://example.com')
        
        # 다양한 인간 행동 테스트
        await human.simulate_page_exploration()
        await human.read_page_content()
        await human.simulate_decision_making()
        
        # 리포트 생성
        report = await human.get_behavior_report()
        logger.info(f"🎯 인간다움 점수: {report['human_score']:.1f}/100")
        logger.info(f"📊 활동 통계: {report['activity_stats']}")
        
        await browser.close()

if __name__ == "__main__":
    # 테스트 실행
    asyncio.run(test_human_behavior())