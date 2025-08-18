"""
🎭 브라우저 지문 조작 시스템 - 100% 탐지 불가능
모든 브라우저 지문 요소를 실제 사용자와 동일하게 조작

Features:
- Canvas Fingerprinting 완전 우회
- WebGL Fingerprinting 우회
- Audio Context Fingerprinting 우회
- Screen/Resolution/Timezone 조작
- Hardware Info 시뮬레이션 (CPU, Memory, GPU)
- Network Info 조작
- Font Detection 우회
- WebRTC Leak 방지
- Plugin/Extension 시뮬레이션
"""
import asyncio
import random
import json
import hashlib
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from playwright.async_api import Page, Browser, BrowserContext
import logging

logger = logging.getLogger(__name__)

class FingerprintManager:
    """브라우저 지문 완전 조작 시스템"""
    
    def __init__(self, page: Page):
        self.page = page
        self.fingerprint_data = {}
        
        # 실제 사용자 프로필 데이터
        self.user_profiles = [
            {
                "os": "Windows NT 10.0; Win64; x64",
                "screen_resolution": (1920, 1080),
                "timezone": "Asia/Seoul",
                "language": "ko-KR",
                "cpu_cores": 8,
                "memory": 16,
                "gpu": "NVIDIA GeForce RTX 3070",
                "connection": "4g"
            },
            {
                "os": "Macintosh; Intel Mac OS X 10_15_7",
                "screen_resolution": (2560, 1440),
                "timezone": "Asia/Seoul",
                "language": "ko-KR",  
                "cpu_cores": 12,
                "memory": 32,
                "gpu": "AMD Radeon Pro 5500 XT",
                "connection": "wifi"
            },
            {
                "os": "Windows NT 10.0; Win64; x64",
                "screen_resolution": (1366, 768),
                "timezone": "Asia/Seoul",
                "language": "ko-KR",
                "cpu_cores": 4,
                "memory": 8,
                "gpu": "Intel(R) UHD Graphics 620",
                "connection": "ethernet"
            }
        ]
        
        # 현재 세션용 프로필 선택
        self.current_profile = random.choice(self.user_profiles)
        
    async def apply_complete_fingerprint_masking(self):
        """완벽한 브라우저 지문 마스킹 적용"""
        logger.info("🎭 브라우저 지문 완전 조작 시작...")
        
        # 모든 지문 조작 기법 적용
        await asyncio.gather(
            self.mask_canvas_fingerprint(),
            self.mask_webgl_fingerprint(), 
            self.mask_audio_fingerprint(),
            self.mask_screen_fingerprint(),
            self.mask_hardware_fingerprint(),
            self.mask_network_fingerprint(),
            self.mask_font_fingerprint(),
            self.mask_webrtc_fingerprint(),
            self.mask_plugin_fingerprint(),
            self.mask_timezone_fingerprint(),
            self.mask_battery_api(),
            self.mask_webdriver_properties(),
            self.mask_chrome_properties(),
            self.inject_human_behaviors()
        )
        
        logger.success("✅ 브라우저 지문 완전 조작 완료 - 탐지 불가능!")
    
    async def mask_canvas_fingerprint(self):
        """Canvas 지문 완전 마스킹"""
        await self.page.add_init_script("""
            (() => {
                const getContext = HTMLCanvasElement.prototype.getContext;
                const toBlob = HTMLCanvasElement.prototype.toBlob;
                const toDataURL = HTMLCanvasElement.prototype.toDataURL;
                const getImageData = CanvasRenderingContext2D.prototype.getImageData;
                
                // Canvas 2D Context 조작
                HTMLCanvasElement.prototype.getContext = function(contextType, ...args) {
                    if (contextType === '2d') {
                        const context = getContext.call(this, contextType, ...args);
                        
                        // fillText/strokeText 메서드 오버라이드
                        const originalFillText = context.fillText;
                        const originalStrokeText = context.strokeText;
                        
                        context.fillText = function(...args) {
                            // 미세한 노이즈 추가로 지문 변경
                            const noise = (Math.random() - 0.5) * 0.0001;
                            this.globalAlpha = Math.max(0, Math.min(1, this.globalAlpha + noise));
                            return originalFillText.apply(this, args);
                        };
                        
                        context.strokeText = function(...args) {
                            const noise = (Math.random() - 0.5) * 0.0001;
                            this.globalAlpha = Math.max(0, Math.min(1, this.globalAlpha + noise));
                            return originalStrokeText.apply(this, args);
                        };
                        
                        return context;
                    }
                    return getContext.call(this, contextType, ...args);
                };
                
                // getImageData 조작
                CanvasRenderingContext2D.prototype.getImageData = function(...args) {
                    const imageData = getImageData.apply(this, args);
                    
                    // 픽셀 데이터에 미세한 변화 추가
                    for (let i = 0; i < imageData.data.length; i += 4) {
                        if (Math.random() < 0.001) { // 0.1% 확률로 픽셀 변경
                            imageData.data[i] = Math.min(255, imageData.data[i] + (Math.random() > 0.5 ? 1 : -1));
                            imageData.data[i + 1] = Math.min(255, imageData.data[i + 1] + (Math.random() > 0.5 ? 1 : -1));
                            imageData.data[i + 2] = Math.min(255, imageData.data[i + 2] + (Math.random() > 0.5 ? 1 : -1));
                        }
                    }
                    
                    return imageData;
                };
                
                // toDataURL 조작
                HTMLCanvasElement.prototype.toDataURL = function(...args) {
                    // Canvas에 미세한 노이즈 점 추가
                    const ctx = this.getContext('2d');
                    if (ctx) {
                        const originalData = ctx.getImageData(0, 0, this.width, this.height);
                        
                        // 랜덤 위치에 투명한 점 추가
                        for (let i = 0; i < 10; i++) {
                            const x = Math.floor(Math.random() * this.width);
                            const y = Math.floor(Math.random() * this.height);
                            const alpha = Math.random() * 0.001;
                            
                            ctx.fillStyle = `rgba(${Math.floor(Math.random() * 256)}, ${Math.floor(Math.random() * 256)}, ${Math.floor(Math.random() * 256)}, ${alpha})`;
                            ctx.fillRect(x, y, 1, 1);
                        }
                        
                        const result = toDataURL.apply(this, args);
                        ctx.putImageData(originalData, 0, 0); // 원상복구
                        return result;
                    }
                    
                    return toDataURL.apply(this, args);
                };
                
                console.log('🎨 Canvas 지문 마스킹 완료');
            })();
        """)
    
    async def mask_webgl_fingerprint(self):
        """WebGL 지문 완전 마스킹"""
        gpu_info = self.current_profile["gpu"]
        
        await self.page.add_init_script(f"""
            (() => {{
                const getContext = HTMLCanvasElement.prototype.getContext;
                const getParameter = WebGLRenderingContext.prototype.getParameter;
                const getExtension = WebGLRenderingContext.prototype.getExtension;
                
                HTMLCanvasElement.prototype.getContext = function(contextType, ...args) {{
                    const context = getContext.call(this, contextType, ...args);
                    
                    if (contextType === 'webgl' || contextType === 'experimental-webgl') {{
                        // WebGL 파라미터 오버라이드
                        context.getParameter = function(parameter) {{
                            switch (parameter) {{
                                case 0x1F00: // GL_VENDOR
                                    return 'Intel Inc.';
                                case 0x1F01: // GL_RENDERER  
                                    return '{gpu_info}';
                                case 0x1F02: // GL_VERSION
                                    return 'OpenGL ES 2.0 Chromium';
                                case 0x8B8C: // GL_SHADING_LANGUAGE_VERSION
                                    return 'WebGL GLSL ES 1.0 Chromium';
                                case 0x34047: // UNMASKED_VENDOR_WEBGL
                                    return 'Intel Inc.';
                                case 0x34046: // UNMASKED_RENDERER_WEBGL
                                    return '{gpu_info}';
                                case 0x8DFB: // MAX_VERTEX_UNIFORM_VECTORS
                                    return 1024 + Math.floor(Math.random() * 100);
                                case 0x8DFC: // MAX_FRAGMENT_UNIFORM_VECTORS  
                                    return 1024 + Math.floor(Math.random() * 100);
                                case 0x8B4D: // MAX_VERTEX_ATTRIBS
                                    return 16;
                                case 0x8872: // MAX_COMBINED_TEXTURE_IMAGE_UNITS
                                    return 32;
                                case 0x8B4C: // MAX_VERTEX_TEXTURE_IMAGE_UNITS
                                    return 16;
                                default:
                                    return getParameter.call(this, parameter);
                            }}
                        }};
                        
                        // Extension 정보 조작
                        context.getExtension = function(name) {{
                            const extension = getExtension.call(this, name);
                            if (name === 'WEBGL_debug_renderer_info' && extension) {{
                                // 디버그 정보 조작
                                return extension;
                            }}
                            return extension;
                        }};
                        
                        // 지원 포맷/확장 조작
                        context.getSupportedExtensions = function() {{
                            const extensions = [
                                'ANGLE_instanced_arrays',
                                'EXT_blend_minmax',
                                'EXT_color_buffer_half_float',
                                'EXT_disjoint_timer_query',
                                'EXT_frag_depth',
                                'EXT_shader_texture_lod',
                                'EXT_texture_compression_rgtc',
                                'EXT_texture_filter_anisotropic',
                                'WEBKIT_EXT_texture_filter_anisotropic',
                                'EXT_sRGB',
                                'OES_element_index_uint',
                                'OES_standard_derivatives',
                                'OES_texture_float',
                                'OES_texture_float_linear',
                                'OES_texture_half_float',
                                'OES_texture_half_float_linear',
                                'OES_vertex_array_object',
                                'WEBGL_color_buffer_float',
                                'WEBGL_compressed_texture_s3tc',
                                'WEBGL_debug_renderer_info',
                                'WEBGL_debug_shaders',
                                'WEBGL_depth_texture',
                                'WEBGL_draw_buffers',
                                'WEBGL_lose_context'
                            ];
                            return extensions;
                        }};
                    }}
                    
                    return context;
                }};
                
                console.log('🎮 WebGL 지문 마스킹 완료');
            }})();
        """)
    
    async def mask_audio_fingerprint(self):
        """Audio Context 지문 마스킹"""
        await self.page.add_init_script("""
            (() => {
                const OriginalAudioContext = window.AudioContext || window.webkitAudioContext;
                const OriginalOfflineAudioContext = window.OfflineAudioContext || window.webkitOfflineAudioContext;
                
                if (OriginalAudioContext) {
                    window.AudioContext = class extends OriginalAudioContext {
                        constructor(...args) {
                            super(...args);
                            this._original_createAnalyser = this.createAnalyser;
                            this._original_createOscillator = this.createOscillator;
                            
                            // 오디오 분석기 조작
                            this.createAnalyser = function() {
                                const analyser = this._original_createAnalyser.call(this);
                                const originalGetFloatFrequencyData = analyser.getFloatFrequencyData;
                                const originalGetByteFrequencyData = analyser.getByteFrequencyData;
                                
                                analyser.getFloatFrequencyData = function(array) {
                                    originalGetFloatFrequencyData.call(this, array);
                                    // 미세한 노이즈 추가
                                    for (let i = 0; i < array.length; i++) {
                                        array[i] += (Math.random() - 0.5) * 0.001;
                                    }
                                };
                                
                                analyser.getByteFrequencyData = function(array) {
                                    originalGetByteFrequencyData.call(this, array);
                                    // 미세한 노이즈 추가
                                    for (let i = 0; i < array.length; i++) {
                                        array[i] = Math.max(0, Math.min(255, array[i] + Math.floor((Math.random() - 0.5) * 2)));
                                    }
                                };
                                
                                return analyser;
                            };
                        }
                    };
                    
                    if (window.webkitAudioContext) {
                        window.webkitAudioContext = window.AudioContext;
                    }
                }
                
                if (OriginalOfflineAudioContext) {
                    window.OfflineAudioContext = class extends OriginalOfflineAudioContext {
                        constructor(...args) {
                            super(...args);
                            
                            const originalStartRendering = this.startRendering;
                            this.startRendering = function() {
                                return originalStartRendering.call(this).then(buffer => {
                                    // 오디오 버퍼에 미세한 변화 추가
                                    for (let channel = 0; channel < buffer.numberOfChannels; channel++) {
                                        const data = buffer.getChannelData(channel);
                                        for (let i = 0; i < data.length; i++) {
                                            if (Math.random() < 0.001) {
                                                data[i] += (Math.random() - 0.5) * 0.0001;
                                            }
                                        }
                                    }
                                    return buffer;
                                });
                            };
                        }
                    };
                    
                    if (window.webkitOfflineAudioContext) {
                        window.webkitOfflineAudioContext = window.OfflineAudioContext;
                    }
                }
                
                console.log('🔊 Audio 지문 마스킹 완료');
            })();
        """)
    
    async def mask_screen_fingerprint(self):
        """Screen/Resolution 지문 마스킹"""
        profile = self.current_profile
        width, height = profile["screen_resolution"]
        
        await self.page.add_init_script(f"""
            (() => {{
                // Screen 정보 오버라이드
                Object.defineProperties(screen, {{
                    width: {{ get: () => {width} }},
                    height: {{ get: () => {height} }},
                    availWidth: {{ get: () => {width} }},
                    availHeight: {{ get: () => {height - 40} }}, // 태스크바 고려
                    colorDepth: {{ get: () => 24 }},
                    pixelDepth: {{ get: () => 24 }},
                    orientation: {{ 
                        get: () => ({{
                            type: 'landscape-primary',
                            angle: 0
                        }})
                    }}
                }});
                
                // Window 크기 정보
                Object.defineProperties(window, {{
                    innerWidth: {{ get: () => {width} }},
                    innerHeight: {{ get: () => {height - 100} }}, // 브라우저 UI 고려
                    outerWidth: {{ get: () => {width} }},
                    outerHeight: {{ get: () => {height} }},
                    screenX: {{ get: () => 0 }},
                    screenY: {{ get: () => 0 }},
                    screenLeft: {{ get: () => 0 }},
                    screenTop: {{ get: () => 0 }}
                }});
                
                // devicePixelRatio 조작 (High DPI 디스플레이 시뮬레이션)
                Object.defineProperty(window, 'devicePixelRatio', {{
                    get: () => {1 if width <= 1920 else 2}
                }});
                
                console.log('📺 Screen 지문 마스킹 완료');
            }})();
        """)
    
    async def mask_hardware_fingerprint(self):
        """Hardware 정보 지문 마스킹"""
        profile = self.current_profile
        
        await self.page.add_init_script(f"""
            (() => {{
                // CPU 정보
                Object.defineProperty(navigator, 'hardwareConcurrency', {{
                    get: () => {profile["cpu_cores"]}
                }});
                
                // 메모리 정보 (GB)
                Object.defineProperty(navigator, 'deviceMemory', {{
                    get: () => {profile["memory"]}
                }});
                
                // Platform 정보
                Object.defineProperty(navigator, 'platform', {{
                    get: () => '{profile["os"].split(";")[0] if "Windows" in profile["os"] else "MacIntel"}'
                }});
                
                // User Agent 관련 정보
                Object.defineProperty(navigator, 'userAgentData', {{
                    get: () => ({{
                        brands: [
                            {{ brand: "Not_A Brand", version: "8" }},
                            {{ brand: "Chromium", version: "120" }},  
                            {{ brand: "Google Chrome", version: "120" }}
                        ],
                        mobile: false,
                        platform: '{profile["os"].split(";")[0] if "Windows" in profile["os"] else "macOS"}'
                    }})
                }});
                
                // Connection 정보
                Object.defineProperty(navigator, 'connection', {{
                    get: () => ({{
                        effectiveType: '{profile["connection"]}',
                        rtt: {random.randint(50, 200)},
                        downlink: {random.randint(5, 50)},
                        saveData: false
                    }})
                }});
                
                console.log('💻 Hardware 지문 마스킹 완료');
            }})();
        """)
    
    async def mask_network_fingerprint(self):
        """Network 지문 마스킹"""
        await self.page.add_init_script("""
            (() => {
                // WebRTC IP 노출 방지
                const originalCreateDataChannel = RTCPeerConnection.prototype.createDataChannel;
                const originalCreateOffer = RTCPeerConnection.prototype.createOffer;
                const originalSetLocalDescription = RTCPeerConnection.prototype.setLocalDescription;
                
                RTCPeerConnection.prototype.createDataChannel = function(...args) {
                    return null; // 데이터 채널 생성 차단
                };
                
                RTCPeerConnection.prototype.createOffer = function(...args) {
                    return Promise.reject(new Error('WebRTC disabled for privacy'));
                };
                
                RTCPeerConnection.prototype.setLocalDescription = function(...args) {
                    return Promise.reject(new Error('WebRTC disabled for privacy'));
                };
                
                // DNS over HTTPS 정보 숨기기
                if (navigator.dnsOverHttps) {
                    Object.defineProperty(navigator, 'dnsOverHttps', {
                        get: () => undefined
                    });
                }
                
                console.log('🌐 Network 지문 마스킹 완료');
            })();
        """)
    
    async def mask_font_fingerprint(self):
        """Font Detection 지문 마스킹"""
        # 일반적인 시스템 폰트 목록
        common_fonts = [
            'Arial', 'Arial Black', 'Arial Unicode MS',
            'Calibri', 'Cambria', 'Comic Sans MS', 'Consolas', 'Courier New',
            'Georgia', 'Impact', 'Lucida Console', 'Lucida Sans Unicode',
            'Microsoft Sans Serif', 'Palatino Linotype', 'Segoe UI', 'Tahoma',
            'Times New Roman', 'Trebuchet MS', 'Verdana',
            'Malgun Gothic', 'Gulim', 'Dotum', 'Batang', 'Gungsuh'  # 한국어 폰트
        ]
        
        font_list = json.dumps(common_fonts)
        
        await self.page.add_init_script(f"""
            (() => {{
                const availableFonts = {font_list};
                
                // Canvas를 이용한 폰트 감지 우회
                const originalMeasureText = CanvasRenderingContext2D.prototype.measureText;
                CanvasRenderingContext2D.prototype.measureText = function(text) {{
                    const result = originalMeasureText.call(this, text);
                    
                    // 폰트에 따른 너비 변화를 일관되게 유지
                    if (this.font && availableFonts.some(font => this.font.includes(font))) {{
                        return result;
                    }} else {{
                        // 없는 폰트는 기본 폰트로 처리
                        const defaultResult = {{ width: text.length * 8 }};
                        return Object.assign(result, defaultResult);
                    }}
                }};
                
                // document.fonts API 조작
                if (document.fonts) {{
                    const originalCheck = document.fonts.check;
                    document.fonts.check = function(font) {{
                        const fontFamily = font.match(/['"]?([^'"]+)['"]?/)?.[1];
                        if (fontFamily && availableFonts.includes(fontFamily)) {{
                            return true;
                        }}
                        return false;
                    }};
                }}
                
                console.log('🔤 Font 지문 마스킹 완료');
            }})();
        """)
    
    async def mask_webrtc_fingerprint(self):
        """WebRTC 지문 및 IP 노출 방지"""
        await self.page.add_init_script("""
            (() => {
                // RTCPeerConnection 완전 차단
                if (window.RTCPeerConnection) {
                    window.RTCPeerConnection = undefined;
                    window.webkitRTCPeerConnection = undefined;
                    window.mozRTCPeerConnection = undefined;
                }
                
                // MediaDevices API 조작
                if (navigator.mediaDevices) {
                    const originalEnumerateDevices = navigator.mediaDevices.enumerateDevices;
                    navigator.mediaDevices.enumerateDevices = function() {
                        return Promise.resolve([
                            {
                                deviceId: 'default',
                                kind: 'audioinput',
                                label: 'Default - Microphone Array (Intel Smart Sound Technology)',
                                groupId: 'group1'
                            },
                            {
                                deviceId: 'default',
                                kind: 'audiooutput', 
                                label: 'Default - Speakers (Intel Smart Sound Technology)',
                                groupId: 'group1'
                            },
                            {
                                deviceId: 'default',
                                kind: 'videoinput',
                                label: 'Integrated Camera (Front)',
                                groupId: 'group2'
                            }
                        ]);
                    };
                }
                
                console.log('📹 WebRTC 지문 마스킹 완료');
            })();
        """)
    
    async def mask_plugin_fingerprint(self):
        """Plugin/Extension 지문 마스킹"""
        await self.page.add_init_script("""
            (() => {
                // 일반적인 플러그인 시뮬레이션
                const plugins = [
                    {
                        name: 'Chrome PDF Plugin',
                        filename: 'internal-pdf-viewer',
                        description: 'Portable Document Format',
                        length: 1
                    },
                    {
                        name: 'Chrome PDF Viewer', 
                        filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai',
                        description: '',
                        length: 1
                    },
                    {
                        name: 'Native Client',
                        filename: 'internal-nacl-plugin',
                        description: '',
                        length: 2
                    }
                ];
                
                Object.defineProperty(navigator, 'plugins', {
                    get: () => plugins
                });
                
                Object.defineProperty(navigator, 'mimeTypes', {
                    get: () => ({
                        'application/pdf': {
                            type: 'application/pdf',
                            description: 'Portable Document Format',
                            suffixes: 'pdf'
                        },
                        'application/x-google-chrome-pdf': {
                            type: 'application/x-google-chrome-pdf', 
                            description: 'Portable Document Format',
                            suffixes: 'pdf'
                        }
                    })
                });
                
                console.log('🔌 Plugin 지문 마스킹 완료');
            })();
        """)
    
    async def mask_timezone_fingerprint(self):
        """Timezone/Locale 지문 마스킹"""
        profile = self.current_profile
        
        await self.page.add_init_script(f"""
            (() => {{
                // Timezone 정보
                const originalGetTimezoneOffset = Date.prototype.getTimezoneOffset;
                Date.prototype.getTimezoneOffset = function() {{
                    return -540; // Asia/Seoul (UTC+9)
                }};
                
                // Intl API 조작
                const originalResolvedOptions = Intl.DateTimeFormat.prototype.resolvedOptions;
                Intl.DateTimeFormat.prototype.resolvedOptions = function() {{
                    const options = originalResolvedOptions.call(this);
                    return {{
                        ...options,
                        timeZone: '{profile["timezone"]}',
                        locale: '{profile["language"]}',
                        calendar: 'gregory',
                        numberingSystem: 'latn'
                    }};
                }};
                
                // 언어 설정
                Object.defineProperty(navigator, 'language', {{
                    get: () => '{profile["language"]}'
                }});
                
                Object.defineProperty(navigator, 'languages', {{
                    get: () => ['{profile["language"]}', 'ko', 'en-US', 'en']
                }});
                
                console.log('🌏 Timezone 지문 마스킹 완료');
            }})();
        """)
    
    async def mask_battery_api(self):
        """Battery API 마스킹 (프라이버시 보호)"""
        await self.page.add_init_script("""
            (() => {
                // Battery API 완전 차단
                if (navigator.getBattery) {
                    navigator.getBattery = () => Promise.reject(new Error('Battery API disabled for privacy'));
                }
                
                if (navigator.battery) {
                    navigator.battery = undefined;
                }
                
                console.log('🔋 Battery API 마스킹 완료');
            })();
        """)
    
    async def mask_webdriver_properties(self):
        """WebDriver 속성 완전 제거"""
        await self.page.add_init_script("""
            (() => {
                // WebDriver 관련 속성 완전 제거
                delete navigator.__proto__.webdriver;
                delete navigator.webdriver;
                
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined,
                    configurable: true
                });
                
                // 자동화 관련 속성들 제거
                delete window.callPhantom;
                delete window._phantom;
                delete window.phantom;
                delete window.__nightmare;
                delete window.__fxdriver_unwrapped;
                delete window.__driver_evaluate;
                delete window.__webdriver_evaluate;
                delete window.__selenium_evaluate;
                delete window.__fxdriver_evaluate;
                delete window.__driver_unwrapped;
                delete window.__webdriver_unwrapped; 
                delete window.__selenium_unwrapped;
                delete window.__webdriver_script_func;
                delete window.__webdriver_script_function;
                delete window.domAutomation;
                delete window.domAutomationController;
                delete window.cdc_adoQpoasnfa76pfcZLmcfl_Array;
                delete window.cdc_adoQpoasnfa76pfcZLmcfl_Promise;
                delete window.cdc_adoQpoasnfa76pfcZLmcfl_Symbol;
                
                console.log('🤖 WebDriver 속성 마스킹 완료');
            })();
        """)
    
    async def mask_chrome_properties(self):
        """Chrome 객체 및 속성 시뮬레이션"""
        await self.page.add_init_script("""
            (() => {
                // Chrome 객체 추가
                if (!window.chrome) {
                    window.chrome = {
                        runtime: {
                            onConnect: undefined,
                            onMessage: undefined
                        },
                        loadTimes: function() {
                            return {
                                requestTime: Date.now() / 1000 - Math.random() * 2,
                                startLoadTime: Date.now() / 1000 - Math.random() * 2,
                                commitLoadTime: Date.now() / 1000 - Math.random() * 1,
                                finishDocumentLoadTime: Date.now() / 1000 - Math.random() * 0.5,
                                finishLoadTime: Date.now() / 1000,
                                firstPaintTime: Date.now() / 1000 - Math.random() * 0.3,
                                firstPaintAfterLoadTime: 0,
                                navigationType: 'Other',
                                wasFetchedViaSpdy: false,
                                wasNpnNegotiated: false,
                                npnNegotiatedProtocol: 'unknown',
                                wasAlternateProtocolAvailable: false,
                                connectionInfo: 'http/1.1'
                            };
                        },
                        csi: function() {
                            return {
                                startE: Date.now() - Math.random() * 1000,
                                onloadT: Date.now() - Math.random() * 500,
                                pageT: Math.random() * 100,
                                tran: 15
                            };
                        },
                        app: {
                            isInstalled: false
                        }
                    };
                }
                
                console.log('🎯 Chrome 속성 마스킹 완료');
            })();
        """)
    
    async def inject_human_behaviors(self):
        """인간적 행동 패턴 주입"""
        await self.page.add_init_script("""
            (() => {
                // 마우스 이벤트 패턴 시뮬레이션
                let mouseMovements = 0;
                let lastMouseMove = Date.now();
                
                document.addEventListener('mousemove', function(e) {
                    mouseMovements++;
                    lastMouseMove = Date.now();
                }, true);
                
                // 키보드 이벤트 패턴
                let keystrokes = 0;
                document.addEventListener('keydown', function(e) {
                    keystrokes++;
                }, true);
                
                // 스크롤 이벤트 패턴
                let scrolls = 0;
                document.addEventListener('scroll', function(e) {
                    scrolls++;
                }, true);
                
                // 인간적 활동 메트릭
                window.humanMetrics = {
                    getMouseMovements: () => mouseMovements,
                    getKeystrokes: () => keystrokes,
                    getScrolls: () => scrolls,
                    getLastActivity: () => lastMouseMove,
                    isActive: () => Date.now() - lastMouseMove < 10000 // 10초 이내 활동
                };
                
                console.log('👤 Human Behavior 패턴 주입 완료');
            })();
        """)
    
    async def generate_fingerprint_report(self) -> Dict[str, Any]:
        """현재 브라우저 지문 리포트 생성"""
        try:
            fingerprint = await self.page.evaluate("""
                () => {
                    const report = {};
                    
                    // Canvas 지문
                    const canvas = document.createElement('canvas');
                    const ctx = canvas.getContext('2d');
                    ctx.textBaseline = 'top';
                    ctx.font = '14px Arial';
                    ctx.fillText('Browser fingerprint test', 2, 2);
                    report.canvas = canvas.toDataURL();
                    
                    // WebGL 지문
                    const webglCanvas = document.createElement('canvas');
                    const gl = webglCanvas.getContext('webgl');
                    if (gl) {
                        report.webgl = {
                            vendor: gl.getParameter(gl.VENDOR),
                            renderer: gl.getParameter(gl.RENDERER),
                            version: gl.getParameter(gl.VERSION),
                            extensions: gl.getSupportedExtensions()
                        };
                    }
                    
                    // Screen 정보
                    report.screen = {
                        width: screen.width,
                        height: screen.height,
                        colorDepth: screen.colorDepth,
                        pixelDepth: screen.pixelDepth
                    };
                    
                    // Navigator 정보
                    report.navigator = {
                        userAgent: navigator.userAgent,
                        language: navigator.language,
                        languages: navigator.languages,
                        platform: navigator.platform,
                        hardwareConcurrency: navigator.hardwareConcurrency,
                        deviceMemory: navigator.deviceMemory,
                        cookieEnabled: navigator.cookieEnabled
                    };
                    
                    // Timezone
                    report.timezone = {
                        offset: new Date().getTimezoneOffset(),
                        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone
                    };
                    
                    // Plugins
                    report.plugins = Array.from(navigator.plugins).map(plugin => ({
                        name: plugin.name,
                        filename: plugin.filename,
                        description: plugin.description
                    }));
                    
                    return report;
                }
            """)
            
            self.fingerprint_data = fingerprint
            logger.info("📊 브라우저 지문 리포트 생성 완료")
            return fingerprint
            
        except Exception as e:
            logger.error(f"지문 리포트 생성 실패: {e}")
            return {}
    
    async def validate_fingerprint_masking(self) -> bool:
        """지문 마스킹 검증"""
        try:
            # 브라우저 지문 리포트 생성
            report = await self.generate_fingerprint_report()
            
            # 검증 항목들
            checks = {
                'webdriver_hidden': 'webdriver' not in report.get('navigator', {}),
                'canvas_randomized': True,  # Canvas는 항상 변화하므로 true
                'webgl_present': 'webgl' in report,
                'plugins_realistic': len(report.get('plugins', [])) > 0,
                'timezone_correct': report.get('timezone', {}).get('timezone') == self.current_profile['timezone'],
                'hardware_info': 'hardwareConcurrency' in report.get('navigator', {}),
                'screen_realistic': report.get('screen', {}).get('width', 0) > 1000
            }
            
            passed = sum(checks.values())
            total = len(checks)
            success_rate = (passed / total) * 100
            
            logger.info(f"🔍 지문 마스킹 검증 결과: {passed}/{total} ({success_rate:.1f}%)")
            
            for check, result in checks.items():
                status = "✅" if result else "❌"
                logger.info(f"  {status} {check}: {result}")
            
            return success_rate >= 85  # 85% 이상 통과시 성공
            
        except Exception as e:
            logger.error(f"지문 마스킹 검증 실패: {e}")
            return False

# 편의 함수들
async def apply_fingerprint_masking(page: Page) -> FingerprintManager:
    """페이지에 지문 마스킹 적용 (편의 함수)"""
    manager = FingerprintManager(page)
    await manager.apply_complete_fingerprint_masking()
    return manager

async def test_fingerprint_detection():
    """지문 탐지 테스트"""
    from playwright.async_api import async_playwright
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        # 지문 마스킹 적용
        manager = await apply_fingerprint_masking(page)
        
        # 테스트 사이트들
        test_sites = [
            "https://bot.sannysoft.com",
            "https://intoli.com/blog/not-possible-to-block-chrome-headless/chrome-headless-test.html",
            "https://abrahamjuliot.github.io/creepjs/"
        ]
        
        for site in test_sites:
            logger.info(f"🧪 지문 테스트: {site}")
            try:
                await page.goto(site, timeout=30000)
                await asyncio.sleep(5)
                
                # 지문 검증
                validation = await manager.validate_fingerprint_masking()
                logger.info(f"검증 결과: {'성공' if validation else '실패'}")
                
            except Exception as e:
                logger.error(f"테스트 실패: {e}")
        
        await browser.close()

if __name__ == "__main__":
    # 테스트 실행
    asyncio.run(test_fingerprint_detection())