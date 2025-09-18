"""
Pytest配置文件 - 配置Playwright测试环境
"""
import pytest
from playwright.sync_api import Playwright
import time

@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    """配置浏览器上下文参数"""
    return {
        **browser_context_args,
        "viewport": {"width": 1920, "height": 1080},
        "locale": "ja-JP",  # 日语环境
    }

@pytest.fixture(scope="function")
def page(page):
    """为每个测试提供一个新页面"""
    # 设置默认超时时间
    page.set_default_timeout(30000)  # 30秒
    page.set_default_navigation_timeout(30000)
    
    # 添加控制台日志监听
    page.on("console", lambda msg: print(f"[Console {msg.type}]: {msg.text}"))
    
    # 添加页面错误监听
    page.on("pageerror", lambda err: print(f"[Page Error]: {err}"))
    
    yield page

@pytest.fixture(scope="session")
def base_url():
    """基础URL"""
    return "http://localhost:8080"

@pytest.fixture(scope="session") 
def api_url():
    """API URL"""
    return "http://localhost:5002"

@pytest.fixture(autouse=True)
def setup_teardown():
    """每个测试前后的设置和清理"""
    print("\n[Test Setup] 开始测试...")
    yield
    print("[Test Teardown] 测试结束")
    time.sleep(0.5)  # 避免测试过快

@pytest.fixture
def expected_counts():
    """预期的数据数量"""
    return {
        "total_papers": 886,
        "high_score_papers": 61,  # score >= 80
        "s_grade_papers": 19,     # score >= 85
        "categories": {
            "agent-framework": 9,
            "computer-vision": 9,
            "multimodal": 11,
            "nlp": 7,
            "speech-audio": 2,
            "reasoning": 1,
            "machine-learning": 2,
            "retrieval": 13
        }
    }