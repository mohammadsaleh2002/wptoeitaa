import requests
import csv
import time

# --- تنظیمات ---
DOMAIN = "https://idiads.com"  # آدرس سایت مورد نظر را اینجا وارد کنید
API_URL = f"{DOMAIN}/wp-json/wp/v2/posts"
OUTPUT_FILE = "wordpress_posts.csv"
TARGET_COUNT = 1000
PER_PAGE = 100  # معمولاً حداکثر تعداد مجاز در هر درخواست وردپرس 100 است

def fetch_and_save_posts():
    all_posts_data = []
    page = 1

    print(f"شروع دریافت {TARGET_COUNT} مقاله آخر از {DOMAIN}...")

    while len(all_posts_data) < TARGET_COUNT:
        # پارامترهای درخواست
        params = {
            'per_page': PER_PAGE,
            'page': page,
            'orderby': 'date',
            'order': 'desc' # جدیدترین‌ها
        }

        try:
            # ارسال درخواست به API
            response = requests.get(API_URL, params=params, timeout=10)

            # بررسی وضعیت پاسخ
            if response.status_code != 200:
                print(f"خطا در دریافت صفحه {page}: {response.status_code}")
                break

            posts = response.json()

            # اگر پستی وجود نداشت (به انتهای مطالب رسیدیم)
            if not posts:
                print("تمامی مقالات موجود دریافت شد.")
                break

            # پردازش هر پست
            for post in posts:
                # اگر تعداد به 1000 رسید، حلقه را متوقف کن
                if len(all_posts_data) >= TARGET_COUNT:
                    break

                post_info = {
                    'title': post['title']['rendered'], # تیتر مقاله
                    'link': post['link'],               # لینک مقاله
                    'status': 'pending'                 # وضعیت ثابت
                }
                all_posts_data.append(post_info)

            print(f"صفحه {page} دریافت شد. مجموع: {len(all_posts_data)}")
            page += 1

        except Exception as e:
            print(f"ارور در ارتباط: {e}")
            break

    # ذخیره در فایل CSV
    # از encoding='utf-8-sig' استفاده می‌کنیم تا فارسی در اکسل درست نمایش داده شود
    with open(OUTPUT_FILE, mode='w', newline='', encoding='utf-8-sig') as file:
        writer = csv.DictWriter(file, fieldnames=['title', 'link', 'status'])

        writer.writeheader() # نوشتن هدر ستون‌ها
        writer.writerows(all_posts_data) # نوشتن داده‌ها

    print(f"\nپایان! تعداد {len(all_posts_data)} مقاله در فایل '{OUTPUT_FILE}' ذخیره شد.")

if __name__ == "__main__":
    fetch_and_save_posts()
