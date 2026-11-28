#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试DeepSeek API连接"""

import requests
import json

# API配置
API_KEY = "sk-CYQMqyHU28C3w4XmOomj55DQZvyWvPevO8uQqOSxpzmaxL0v"
BASE_URL = "https://api.tutorial.clouddreamai.com/v1"

def test_deepseek_api():
    """测试DeepSeek API"""

    print("=" * 60)
    print("[1] Testing DeepSeek API Connection")
    print("=" * 60)

    # 1. 测试API连通性
    print("\n[Step 1] Testing API connectivity...")
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    # 测试简单的对话
    test_data = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "user", "content": "你好，请用一句话介绍你自己。"}
        ],
        "max_tokens": 100,
        "temperature": 0.7
    }

    try:
        print(f"   API地址: {BASE_URL}/chat/completions")
        print(f"   API Key: {API_KEY[:20]}...{API_KEY[-10:]}")

        response = requests.post(
            f"{BASE_URL}/chat/completions",
            headers=headers,
            json=test_data,
            timeout=30
        )

        print(f"   状态码: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            content = result['choices'][0]['message']['content']
            print(f"   [OK] API connection successful!")
            print(f"   Response: {content}")

            # 显示使用情况
            if 'usage' in result:
                usage = result['usage']
                print(f"\n   Token usage:")
                print(f"   - Prompt tokens: {usage.get('prompt_tokens', 0)}")
                print(f"   - Completion tokens: {usage.get('completion_tokens', 0)}")
                print(f"   - Total tokens: {usage.get('total_tokens', 0)}")

            return True

        else:
            print(f"   [ERROR] API connection failed")
            print(f"   Error: {response.text}")

            # 解析错误信息
            try:
                error_data = response.json()
                if 'error' in error_data:
                    error_msg = error_data['error']
                    print(f"\n   Details:")
                    if isinstance(error_msg, dict):
                        for key, value in error_msg.items():
                            print(f"   - {key}: {value}")
                    else:
                        print(f"   - {error_msg}")
            except:
                pass

            return False

    except requests.exceptions.Timeout:
        print(f"   ❌ 请求超时（30秒）")
        return False
    except requests.exceptions.ConnectionError:
        print(f"   ❌ 网络连接失败，请检查网络或API地址")
        return False
    except Exception as e:
        print(f"   ❌ 发生错误: {str(e)}")
        return False

def test_models_list():
    """测试获取可用模型列表"""
    print("\n2️⃣ 测试获取模型列表...")

    headers = {
        "Authorization": f"Bearer {API_KEY}",
    }

    try:
        response = requests.get(
            f"{BASE_URL}/models",
            headers=headers,
            timeout=10
        )

        if response.status_code == 200:
            models = response.json()
            print(f"   ✅ 成功获取模型列表")
            if 'data' in models:
                print(f"   可用模型:")
                for model in models['data'][:5]:  # 只显示前5个
                    print(f"   - {model.get('id', 'unknown')}")
            return True
        else:
            print(f"   ⚠️  无法获取模型列表（可能接口不支持）")
            print(f"   状态码: {response.status_code}")
            return False

    except Exception as e:
        print(f"   ⚠️  获取模型列表失败: {str(e)}")
        return False

def check_balance():
    """检查账户余额（如果API支持）"""
    print("\n3️⃣ 检查账户余额...")

    headers = {
        "Authorization": f"Bearer {API_KEY}",
    }

    # 尝试多个可能的余额查询endpoint
    balance_endpoints = [
        "/dashboard/billing/credit_grants",
        "/account/balance",
        "/user/balance"
    ]

    for endpoint in balance_endpoints:
        try:
            response = requests.get(
                f"{BASE_URL}{endpoint}",
                headers=headers,
                timeout=10
            )

            if response.status_code == 200:
                balance = response.json()
                print(f"   ✅ 账户余额信息:")
                print(f"   {json.dumps(balance, indent=4, ensure_ascii=False)}")
                return True

        except:
            pass

    print(f"   ⚠️  无法查询余额（API可能不支持此功能）")
    return False

if __name__ == "__main__":
    import sys
    import io

    # Fix encoding for Windows console
    if sys.platform == 'win32':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    print("\n[TEST] DeepSeek API Testing Tool")
    print("=" * 60)

    # 执行测试
    test1 = test_deepseek_api()
    test2 = test_models_list()
    test3 = check_balance()

    # 总结
    print("\n" + "=" * 60)
    print("[SUMMARY] Test Results")
    print("=" * 60)

    if test1:
        print("[OK] API is working!")
        print("\nSuggestions:")
        print("- Ready to generate application content")
        print("- Recommended model: deepseek-chat")
    else:
        print("[ERROR] API not working")
        print("\nPossible reasons:")
        print("1. Invalid or expired API Key")
        print("2. Insufficient balance")
        print("3. API server issue")
        print("4. Network connection problem")
        print("\nSolutions:")
        print("- Check if API Key is correct")
        print("- Visit https://api.tutorial.clouddreamai.com to check account status")
        print("- Or use other AI services (OpenAI, Claude, etc.)")

    print("=" * 60)
