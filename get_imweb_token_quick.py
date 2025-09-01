#!/usr/bin/env python3
"""
빠른 아임웹 토큰 생성기
"""
import requests
import sys

def get_imweb_token():
    """아임웹 API 토큰 발급"""
    api_key = "9674d338f29047b65ee092ae62e4196d81fddfa835"
    secret_key = "a089015f7a997a5b17292f"
    
    url = "https://api.imweb.me/v2/auth"
    data = {
        "key": api_key,
        "secret": secret_key
    }
    
    try:
        response = requests.post(url, data=data, timeout=10)
        result = response.json()
        
        print(f"📋 응답: {result}")
        
        if result.get('code') == 200 and 'access_token' in result:
            token = result['access_token']
            print(f"✅ 토큰 발급 성공: {token}")
            
            # .env 파일에 추가
            with open('.env', 'a') as f:
                f.write(f"\n# 아임웹 액세스 토큰\n")
                f.write(f"IMWEB_ACCESS_TOKEN={token}\n")
            
            print("✅ .env 파일에 토큰 추가 완료!")
            return token
        else:
            print(f"❌ 토큰 발급 실패: {result}")
            return None
    
    except Exception as e:
        print(f"❌ 오류: {str(e)}")
        return None

if __name__ == "__main__":
    print("🔑 아임웹 토큰 발급 중...")
    token = get_imweb_token()
    if token:
        print("🎉 토큰 발급 완료! 이제 테스트를 실행할 수 있습니다.")
    else:
        sys.exit(1)