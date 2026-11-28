from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import json
from pathlib import Path
from typing import Dict, List


class BossZhipinAutoApply:
    """Boss直聘自动投递"""

    def __init__(self, headless: bool = False):
        chrome_options = Options()
        if headless:
            chrome_options.add_argument('--headless')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)

        self.driver = webdriver.Chrome(options=chrome_options)
        self.wait = WebDriverWait(self.driver, 10)
        self.applied_jobs = set()
        self.log_file = Path("boss_applied.json")

        if self.log_file.exists():
            self.applied_jobs = set(json.loads(self.log_file.read_text()))

    def login(self):
        """Manual login - wait for user to scan QR code"""
        print("\n=== Boss直聘登录 ===")
        self.driver.get("https://www.zhipin.com/web/user/")
        print("请扫码登录...")
        input("登录完成后按Enter继续...")

    def search_jobs(self, keywords: str = "AI Agent", city: str = "101010100"):
        """Search jobs by keywords"""
        # city codes: 北京=101010100, 上海=101020100, 深圳=101280600, 杭州=101210100
        url = f"https://www.zhipin.com/job_detail/?query={keywords}&city={city}"
        self.driver.get(url)
        time.sleep(2)

    def get_job_cards(self) -> List[Dict]:
        """Extract job cards from current page"""
        jobs = []
        try:
            job_cards = self.driver.find_elements(By.CSS_SELECTOR, ".job-card-wrapper")

            for card in job_cards:
                try:
                    job_name = card.find_element(By.CSS_SELECTOR, ".job-name").text
                    company_name = card.find_element(By.CSS_SELECTOR, ".company-name").text
                    salary = card.find_element(By.CSS_SELECTOR, ".salary").text
                    job_link = card.find_element(By.CSS_SELECTOR, ".job-card-left").get_attribute("href")

                    jobs.append({
                        "job_name": job_name,
                        "company_name": company_name,
                        "salary": salary,
                        "link": job_link
                    })
                except NoSuchElementException:
                    continue

        except Exception as e:
            print(f"Error extracting jobs: {e}")

        return jobs

    def apply_job(self, job_link: str, greeting_msg: str = None) -> bool:
        """Apply to a job"""
        if job_link in self.applied_jobs:
            print("  - Already applied, skipping")
            return False

        try:
            self.driver.get(job_link)
            time.sleep(1)

            # Click "立即沟通" button
            chat_btn = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, ".btn-startchat"))
            )
            chat_btn.click()
            time.sleep(1)

            # Send greeting message if provided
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

            # Mark as applied
            self.applied_jobs.add(job_link)
            self._save_progress()

            return True

        except TimeoutException:
            print("  - Apply button not found or already applied")
            return False
        except Exception as e:
            print(f"  - Error applying: {e}")
            return False

    def auto_apply_batch(
        self,
        keywords: str = "AI Agent",
        cities: List[str] = ["101010100"],
        max_jobs: int = 50,
        greeting_template: str = None
    ):
        """Batch apply to jobs"""
        print(f"\n=== Auto Apply to Boss直聘 ===")
        print(f"Keywords: {keywords}")
        print(f"Max jobs: {max_jobs}\n")

        self.login()

        applied_count = 0

        for city in cities:
            print(f"\nSearching in city code: {city}")
            self.search_jobs(keywords, city)
            time.sleep(2)

            page = 1
            while applied_count < max_jobs:
                print(f"\n--- Page {page} ---")
                jobs = self.get_job_cards()

                if not jobs:
                    print("No more jobs found")
                    break

                for job in jobs:
                    if applied_count >= max_jobs:
                        break

                    print(f"\n[{applied_count + 1}] {job['company_name']} - {job['job_name']}")
                    print(f"  Salary: {job['salary']}")
                    print(f"  Link: {job['link']}")

                    # Generate custom greeting
                    greeting = greeting_template.format(
                        company_name=job['company_name'],
                        job_name=job['job_name']
                    ) if greeting_template else None

                    success = self.apply_job(job['link'], greeting)

                    if success:
                        applied_count += 1
                        print(f"  ✓ Applied ({applied_count}/{max_jobs})")
                    else:
                        print(f"  ✗ Failed or already applied")

                    time.sleep(2)  # Rate limiting

                # Next page
                try:
                    next_btn = self.driver.find_element(By.CSS_SELECTOR, ".next")
                    next_btn.click()
                    time.sleep(2)
                    page += 1
                except NoSuchElementException:
                    print("No more pages")
                    break

        print(f"\n=== Completed: {applied_count} jobs applied ===")

    def _save_progress(self):
        """Save applied jobs to file"""
        self.log_file.write_text(json.dumps(list(self.applied_jobs), indent=2))

    def close(self):
        """Close browser"""
        self.driver.quit()


class LagouAutoApply:
    """拉勾网自动投递 (similar structure to Boss)"""

    def __init__(self, headless: bool = False):
        chrome_options = Options()
        if headless:
            chrome_options.add_argument('--headless')
        self.driver = webdriver.Chrome(options=chrome_options)
        self.wait = WebDriverWait(self.driver, 10)
        self.applied_jobs = set()
        self.log_file = Path("lagou_applied.json")

        if self.log_file.exists():
            self.applied_jobs = set(json.loads(self.log_file.read_text()))

    def login(self):
        """Manual login"""
        print("\n=== 拉勾网登录 ===")
        self.driver.get("https://www.lagou.com/")
        input("请手动登录后按Enter继续...")

    def search_jobs(self, keywords: str = "AI Agent", city: str = "北京"):
        """Search jobs"""
        url = f"https://www.lagou.com/jobs/list_{keywords}?city={city}"
        self.driver.get(url)
        time.sleep(2)

    def apply_job(self, job_link: str) -> bool:
        """Apply to job on Lagou"""
        if job_link in self.applied_jobs:
            return False

        try:
            self.driver.get(job_link)
            time.sleep(1)

            apply_btn = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, ".apply-btn"))
            )
            apply_btn.click()
            time.sleep(1)

            self.applied_jobs.add(job_link)
            self._save_progress()
            return True

        except Exception as e:
            print(f"  - Error applying: {e}")
            return False

    def _save_progress(self):
        self.log_file.write_text(json.dumps(list(self.applied_jobs), indent=2))

    def close(self):
        self.driver.quit()


if __name__ == "__main__":
    # Example usage
    greeting_template = """您好，我对贵公司的{job_name}岗位非常感兴趣。

我是滕昌保，AI Agent开发工程师，有以下经历：
- 中国软件杯国家一等奖(队长)
- 科大讯飞实习 + 云梦智联AI工程师(在职)
- 《AI智能体核心技术剖析与实践》清华大学出版社核心编者
- 精通LangChain、LangGraph、CrewAI、RAG等技术

期待能进一步交流，简历见附件。"""

    bot = BossZhipinAutoApply()

    try:
        bot.auto_apply_batch(
            keywords="AI Agent",
            cities=["101010100", "101020100"],  # 北京、上海
            max_jobs=30,
            greeting_template=greeting_template
        )
    finally:
        bot.close()
