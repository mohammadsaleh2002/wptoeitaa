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
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager

# --- Selectors Dictionary (XPath) ---
SELECTORS = {
    'folder_tab': "//div[contains(@class, 'menu-horizontal-div-item')][.//span[contains(normalize-space(.), '{}')]]",
    'chat_list_items': "//li[contains(@class,'chatlist-chat')]",
    'chat_title': ".//span[contains(@class, 'peer-title')]",
    'close_pin_btn': "//div[@id='TopicListHeader']//button[@title='Close']",
    'input_box': "//div[@contenteditable='true' and contains(@class, 'input-message-input') and not(contains(@class, 'fake'))]",
    'send_btn': "//button[contains(@class, 'btn-send')]",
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

# --- Main Bot Class ---
class Bot:
    def __init__(self, driver: webdriver.Chrome):
        self.driver = driver
        self.wait = WebDriverWait(self.driver, 15)

    def send_to_folder(self, folder_name: str, title: str, link: str):
        """پیام را به تمام چت‌های پوشه ارسال می‌کند."""
        print(f"🔄 Opening folder: {folder_name}")

        try:
            folder_xpath = SELECTORS['folder_tab'].format(folder_name)
            folder_el = self.wait.until(EC.element_to_be_clickable((By.XPATH, folder_xpath)))
            folder_el.click()
            print(f"📂 Folder '{folder_name}' selected.")
            time.sleep(3)
        except Exception as e:
            print(f"❌ Error finding folder '{folder_name}': {e}")
            return

        try:
            initial_chats = self.driver.find_elements(By.XPATH, SELECTORS['chat_list_items'])
            count = len(initial_chats)
            print(f"✅ Found {count} chats in this folder.")
        except:
            print("❌ No chats found.")
            return

        for i in range(count):
            try:
                current_chats = self.driver.find_elements(By.XPATH, SELECTORS['chat_list_items'])
                if i >= len(current_chats):
                    print("⚠️ Index out of range, stopping loop.")
                    break

                chat_el = current_chats[i]
                self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", chat_el)
                time.sleep(1)

                try:
                    chat_title = chat_el.find_element(By.XPATH, SELECTORS['chat_title']).text
                except:
                    chat_title = f"Chat #{i+1}"

                print(f"👉 Processing {i+1}/{count}: {chat_title}")

                chat_el.click()
                input_box = self.wait.until(EC.presence_of_element_located((By.XPATH, SELECTORS['input_box'])))

                try:
                    close_pin = self.driver.find_element(By.XPATH, SELECTORS['close_pin_btn'])
                    close_pin.click()
                    time.sleep(0.5)
                except:
                    pass

                # --- تغییرات اصلی اینجاست ---
                input_box.click()
                input_box.clear()

                # 1. نوشتن تیتر
                input_box.send_keys(title)
                time.sleep(0.2)

                # 2. خط بعد (Shift+Enter)
                input_box.send_keys(Keys.SHIFT, Keys.ENTER)
                time.sleep(0.2)

                # 3. نوشتن لینک
                input_box.send_keys(link)
                time.sleep(0.2)

                # 4. خط بعد (Shift+Enter) - اضافه شده
                input_box.send_keys(Keys.SHIFT, Keys.ENTER)
                time.sleep(0.2)

                # 5. نوشتن شماره تلفن - اضافه شده
                input_box.send_keys("تبلیغات و بازاریابی اینترنتی  شماره تماس:09911004472")
                time.sleep(0.5)

                # 6. زدن دکمه اینتر برای ارسال نهایی
                input_box.send_keys(Keys.ENTER)

                print(f"   ✅ Sent to: {chat_title}")
                time.sleep(random.uniform(2, 4))

            except Exception as e:
                pass

        print(f"\n✅ Finished cycle for folder '{folder_name}'.")

    def broadcast_from_csv(self, folder_name: str, csv_path: str):
        if not os.path.exists(csv_path):
            print(f"❌ Error: CSV file not found at {csv_path}")
            return

        rows = []
        with open(csv_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            rows = list(reader)

        processed_count = 0

        if not {'title', 'link', 'status'}.issubset(set(fieldnames)):
            print("❌ CSV Headers missing. Required: title, link, status")
            return

        print(f"📊 Total rows in CSV: {len(rows)}")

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

                print(f"💾 CSV Saved. Waiting 10s before next article...")
                time.sleep(10)
            else:
                pass

        print(f"\n🎉 All pending articles processed. Total sent: {processed_count}")

# --- Execution ---
if __name__ == "__main__":
    FOLDER_NAME = "Test"
    PHONE = "09109804116"
    CSV_FILE = "articles.csv"

    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['title', 'link', 'status'])
            writer.writerow(['آموزش پایتون مقدماتی', 'https://example.com/python', 'pending'])
            writer.writerow(['اخبار تکنولوژی امروز', 'https://example.com/news', 'pending'])
        print("⚠️ Sample CSV created.")

    driver = get_driver(f"eitaa-{PHONE}")
    driver.get("https://web.eitaa.com/")

    print("⏳ Waiting 15s for login...")
    time.sleep(15)

    bot = Bot(driver)
    bot.broadcast_from_csv(FOLDER_NAME, CSV_FILE)
