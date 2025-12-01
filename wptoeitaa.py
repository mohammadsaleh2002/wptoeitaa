import time
import random
import csv
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# --- Selectors ---
SELECTORS = {
    'folder_tab': "//div[contains(@class, 'menu-horizontal-div-item')][.//span[contains(normalize-space(.), '{}')]]",
    'chat_list_items': "//li[contains(@class,'chatlist-chat')]",
    'chat_title': ".//span[contains(@class, 'peer-title')]",
    'close_pin_btn': "//div[@id='TopicListHeader']//button[@title='Close']",
    'input_box': "//div[@contenteditable='true' and contains(@class, 'input-message-input') and not(contains(@class, 'fake'))]",
    # کانتینر اسکرول
    'chat_container_css': ".chatlist-parts",
}

# --- Driver Settings ---
def get_driver(profile_path=None):
    options = webdriver.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--start-maximized")

    if profile_path:
        options.add_argument(f"--user-data-dir={os.getcwd()}/chrome/{profile_path}")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.implicitly_wait(5)
    return driver

class Bot:
    def __init__(self, driver: webdriver.Chrome):
        self.driver = driver
        self.wait = WebDriverWait(self.driver, 15)

    def send_to_folder(self, folder_name: str, title: str, link: str):
        """
        ارسال پیام با متد رهگیری نام‌ها (بدون وابستگی به ایندکس)
        تضمین می‌کند همه چت‌ها پردازش شوند.
        """
        print(f"🔄 Opening folder: {folder_name}")

        # 1. باز کردن پوشه
        try:
            folder_xpath = SELECTORS['folder_tab'].format(folder_name)
            folder_el = self.wait.until(EC.element_to_be_clickable((By.XPATH, folder_xpath)))
            folder_el.click()
            print(f"📂 Folder '{folder_name}' selected.")
            time.sleep(3)
        except Exception as e:
            print(f"❌ Error finding folder: {e}")
            return

        # 2. متغیرهای کنترلی
        processed_chats = set()  # لیست چت‌هایی که انجام شده
        consecutive_scrolls_no_new_chat = 0 # شمارنده برای پایان کار
        MAX_SCROLL_ATTEMPTS = 15 # اگر ۱۵ بار اسکرول کرد و چت جدید ندید، تمام میکند

        print("🚀 Starting Smart Broadcast Loop...")

        while True:
            # الف) پیدا کردن المنت‌های چت که الان در صفحه دیده می‌شوند
            try:
                visible_chats = self.driver.find_elements(By.XPATH, SELECTORS['chat_list_items'])
            except:
                visible_chats = []

            target_chat_element = None
            target_chat_name = ""

            # ب) بررسی چت‌های موجود: آیا چتی هست که قبلا نفرستاده باشیم؟
            for chat_el in visible_chats:
                try:
                    name = chat_el.find_element(By.XPATH, SELECTORS['chat_title']).text
                    if name not in processed_chats:
                        target_chat_element = chat_el
                        target_chat_name = name
                        break # اولین چت جدید را پیدا کردیم، کافیست
                except:
                    continue

            # ج) تصمیم گیری: ارسال یا اسکرول؟
            if target_chat_element:
                # --- سناریوی ۱: چت جدید پیدا شد ---
                print(f"👉 Found new chat: {target_chat_name}")

                # ریست کردن شمارنده اسکرول چون چت جدید پیدا کردیم
                consecutive_scrolls_no_new_chat = 0

                try:
                    # اسکرول به خود المنت برای کلیک
                    self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'auto', block: 'center'});", target_chat_element)
                    time.sleep(0.5)

                    target_chat_element.click()

                    # پروسه ارسال پیام
                    self._send_message_logic(title, link)

                    print(f"   ✅ Sent to: {target_chat_name}")

                    # اضافه کردن به لیست انجام شده‌ها
                    processed_chats.add(target_chat_name)

                    # تاخیر برای جلوگیری از بلاک شدن
                    time.sleep(random.uniform(2, 4))

                except Exception as e:
                    print(f"⚠️ Error sending to {target_chat_name}: {e}")
                    # اگر ارور داد هم به لیست اضافه میکنیم که دوباره گیر نکند (یا میتوانید نکنید)
                    processed_chats.add(target_chat_name)

            else:
                # --- سناریوی ۲: همه چت‌های این صفحه قبلا انجام شده‌اند ---
                # پس باید اسکرول کنیم پایین
                print(f"🔄 All visible chats processed. Scrolling down... ({consecutive_scrolls_no_new_chat}/{MAX_SCROLL_ATTEMPTS})")

                try:
                    container = self.driver.find_element(By.CSS_SELECTOR, SELECTORS['chat_container_css'])
                    # اسکرول به اندازه ارتفاع کانتینر (یک صفحه پایین‌تر)
                    self.driver.execute_script("arguments[0].scrollTop += 300;", container)
                except:
                    self.driver.execute_script("window.scrollBy(0, 300)")

                time.sleep(2) # صبر برای لود شدن چت‌های جدید
                consecutive_scrolls_no_new_chat += 1

                # شرط پایان: اگر زیاد اسکرول کردیم و چیز جدیدی نیامد
                if consecutive_scrolls_no_new_chat >= MAX_SCROLL_ATTEMPTS:
                    print("✅ End of chat list reached.")
                    break

        print(f"\n🎉 Finished folder '{folder_name}'. Total unique chats processed: {len(processed_chats)}")

    def _send_message_logic(self, title, link):
        """تابع کمکی برای تایپ و ارسال پیام"""
        input_box = self.wait.until(EC.presence_of_element_located((By.XPATH, SELECTORS['input_box'])))

        try:
            close_pin = self.driver.find_element(By.XPATH, SELECTORS['close_pin_btn'])
            close_pin.click()
            time.sleep(0.2)
        except: pass

        input_box.click()
        input_box.clear()

        input_box.send_keys(title)
        input_box.send_keys(Keys.SHIFT, Keys.ENTER)
        input_box.send_keys(link)
        input_box.send_keys(Keys.SHIFT, Keys.ENTER)
        input_box.send_keys("تبلیغات و بازاریابی اینترنتی شماره تماس : 09124438174 ")
        time.sleep(0.5)
        input_box.send_keys(Keys.ENTER)

    def broadcast_from_csv(self, folder_name: str, csv_path: str):
        if not os.path.exists(csv_path):
            print(f"❌ CSV not found: {csv_path}")
            return

        rows = []
        with open(csv_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            rows = list(reader)

        processed_count = 0

        if not fieldnames or not {'title', 'link', 'status'}.issubset(set(fieldnames)):
            print("❌ CSV Headers missing.")
            return

        for index, row in enumerate(rows):
            if row['status'].strip().lower() != 'sent':
                title = row['title'].strip()
                link = row['link'].strip()

                print(f"\n🚀 [Article {index+1}] Starting broadcast: {title}")
                self.send_to_folder(folder_name, title, link)

                rows[index]['status'] = 'sent'
                processed_count += 1

                with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(rows)

                print(f"💾 CSV Saved. Waiting 10s...")
                time.sleep(10)

        print(f"\n🎉 Done. Sent: {processed_count}")

# --- Execution ---
if __name__ == "__main__":
    FOLDER_NAME = "Test"
    PHONE = "09109804116"
    CSV_FILE = "articles.csv"

    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['title', 'link', 'status'])
            writer.writerow(['تست', 'https://test.com', 'pending'])

    driver = get_driver(f"eitaa-{PHONE}")
    driver.get("https://web.eitaa.com/")

    print("⏳ Waiting 20s for login...")
    time.sleep(20)

    try:
        bot = Bot(driver)
        bot.broadcast_from_csv(FOLDER_NAME, CSV_FILE)
    except KeyboardInterrupt:
        print("🛑 Stopped.")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        driver.quit()
