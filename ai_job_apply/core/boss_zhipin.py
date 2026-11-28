"""
Boss直聘/拉勾网自动投递模块
"""
import json
import time
from pathlib import Path
from typing import Dict, List, Optional

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from ai_job_apply.core.config import get_config
from ai_job_apply.utils.helpers import format_greeting


class BossZhipinAutoApply:
    """Boss直聘自动投递"""

    # 城市代码
    CITY_CODES = {
        "北京": "101010100",
        "上海": "101020100",
        "深圳": "101280600",
        "杭州": "101210100",
        "广州": "101280100",
        "成都": "101270100",
        "南京": "101190100",
        "武汉": "101200100",
        "西安": "101110100",
        "苏州": "101190400",
    }

    def __init__(self, headless: bool = False):
        config = get_config()

        chrome_options = Options()
        if headless:
            chrome_options.add_argument("--headless")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)

        self.driver = webdriver.Chrome(options=chrome_options)
        self.wait = WebDriverWait(self.driver, 10)
        self.applied_jobs = set()
        self.log_file = config.data_dir / "boss_applied.json"

        # 确保目录存在
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

        if self.log_file.exists():
            self.applied_jobs = set(json.loads(self.log_file.read_text()))

    def login(self):
        """手动登录 - 等待用户扫码"""
        print("\n=== Boss直聘登录 ===")
        self.driver.get("https://www.zhipin.com/web/user/")
        print("请扫码登录...")
        input("登录完成后按Enter继续...")

    def search_jobs(self, keywords: str = "AI Agent", city: str = "101010100"):
        """搜索职位"""
        url = f"https://www.zhipin.com/job_detail/?query={keywords}&city={city}"
        self.driver.get(url)
        time.sleep(2)

    def get_job_cards(self) -> List[Dict]:
        """提取当前页面的职位卡片"""
        jobs = []
        try:
            job_cards = self.driver.find_elements(By.CSS_SELECTOR, ".job-card-wrapper")

            for card in job_cards:
                try:
                    job_name = card.find_element(By.CSS_SELECTOR, ".job-name").text
                    company_name = card.find_element(By.CSS_SELECTOR, ".company-name").text
                    salary = card.find_element(By.CSS_SELECTOR, ".salary").text
                    job_link = card.find_element(By.CSS_SELECTOR, ".job-card-left").get_attribute("href")

                    jobs.append(
                        {
                            "job_name": job_name,
                            "company_name": company_name,
                            "salary": salary,
                            "link": job_link,
                        }
                    )
                except NoSuchElementException:
                    continue

        except Exception as e:
            print(f"提取职位出错: {e}")

        return jobs

    def apply_job(self, job_link: str, greeting_msg: Optional[str] = None) -> bool:
        """投递职位"""
        if job_link in self.applied_jobs:
            return False

        try:
            self.driver.get(job_link)
            time.sleep(1)

            # 点击"立即沟通"按钮
            chat_btn = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".btn-startchat")))
            chat_btn.click()
            time.sleep(1)

            # 发送问候语
            if greeting_msg:
                try:
                    input_box = self.driver.find_element(By.CSS_SELECTOR, ".chat-conversation")
                    input_box.send_keys(greeting_msg)
                    time.sleep(0.5)

                    send_btn = self.driver.find_element(By.CSS_SELECTOR, ".btn-send")
                    send_btn.click()
                    time.sleep(1)
                except NoSuchElementException:
                    pass

            # 标记为已投递
            self.applied_jobs.add(job_link)
            self._save_progress()

            return True

        except TimeoutException:
            return False
        except Exception as e:
            print(f"  - 投递出错: {e}")
            return False

    def auto_apply_batch(
        self,
        keywords: str = "AI Agent",
        cities: Optional[List[str]] = None,
        max_jobs: int = 50,
        greeting_template: Optional[str] = None,
        callback=None,
    ) -> Dict[str, int]:
        """批量自动投递"""
        config = get_config()

        if cities is None:
            cities = config.get("boss_zhipin", "default_cities", default=["101010100"])

        results = {"applied": 0, "skipped": 0, "failed": 0}

        self.login()

        for city in cities:
            # 支持城市名称或代码
            city_code = self.CITY_CODES.get(city, city)

            if callback:
                callback(f"搜索城市: {city} ({city_code})")

            self.search_jobs(keywords, city_code)
            time.sleep(2)

            page = 1
            while results["applied"] < max_jobs:
                jobs = self.get_job_cards()

                if not jobs:
                    break

                for job in jobs:
                    if results["applied"] >= max_jobs:
                        break

                    if callback:
                        callback(f"[{results['applied'] + 1}] {job['company_name']} - {job['job_name']}")

                    # 生成自定义问候语
                    greeting = None
                    if greeting_template:
                        greeting = format_greeting(
                            greeting_template, company_name=job["company_name"], job_name=job["job_name"]
                        )

                    success = self.apply_job(job["link"], greeting)

                    if success:
                        results["applied"] += 1
                    elif job["link"] in self.applied_jobs:
                        results["skipped"] += 1
                    else:
                        results["failed"] += 1

                    time.sleep(2)  # 频率限制

                # 下一页
                try:
                    next_btn = self.driver.find_element(By.CSS_SELECTOR, ".next")
                    next_btn.click()
                    time.sleep(2)
                    page += 1
                except NoSuchElementException:
                    break

        return results

    def _save_progress(self):
        """保存投递进度"""
        self.log_file.write_text(json.dumps(list(self.applied_jobs), indent=2))

    def close(self):
        """关闭浏览器"""
        self.driver.quit()


class LagouAutoApply:
    """拉勾网自动投递"""

    def __init__(self, headless: bool = False):
        config = get_config()

        chrome_options = Options()
        if headless:
            chrome_options.add_argument("--headless")
        self.driver = webdriver.Chrome(options=chrome_options)
        self.wait = WebDriverWait(self.driver, 10)
        self.applied_jobs = set()
        self.log_file = config.data_dir / "lagou_applied.json"

        self.log_file.parent.mkdir(parents=True, exist_ok=True)

        if self.log_file.exists():
            self.applied_jobs = set(json.loads(self.log_file.read_text()))

    def login(self):
        """手动登录"""
        print("\n=== 拉勾网登录 ===")
        self.driver.get("https://www.lagou.com/")
        input("请手动登录后按Enter继续...")

    def search_jobs(self, keywords: str = "AI Agent", city: str = "北京"):
        """搜索职位"""
        url = f"https://www.lagou.com/jobs/list_{keywords}?city={city}"
        self.driver.get(url)
        time.sleep(2)

    def apply_job(self, job_link: str) -> bool:
        """投递职位"""
        if job_link in self.applied_jobs:
            return False

        try:
            self.driver.get(job_link)
            time.sleep(1)

            apply_btn = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".apply-btn")))
            apply_btn.click()
            time.sleep(1)

            self.applied_jobs.add(job_link)
            self._save_progress()
            return True

        except Exception as e:
            print(f"  - 投递出错: {e}")
            return False

    def _save_progress(self):
        self.log_file.write_text(json.dumps(list(self.applied_jobs), indent=2))

    def close(self):
        self.driver.quit()
