import re
import time
from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright

INPUT_FILE = "tonight.txt"
PROFILE_DIR = "./fb_browser_profile"

def extract_fb_posts(filename):
    with open(filename, "r", encoding="utf-8") as f:
        text = f.read()

    text = text.replace("\r\n", "\n")

    # Matches FACEBOOK (or FACEBOOK POST) sections ending with #ITN
    pattern = r"(?:^|\|)\s*FACEBOOK(?:\s*POST)?\s*(?:\||\n)\s*(.*?#ITN)\s*(?:\||$|\n)"
    matches = re.findall(pattern, text, re.DOTALL | re.MULTILINE)

    cleaned_posts = []
    for raw in matches:
        lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw.strip().split("\n")]
        post = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
        if post:
            cleaned_posts.append(post)

    return cleaned_posts

def calculate_schedule_times(num_posts):
    # Target: finish all posts by 04:15 AM EET tomorrow (= 07:45 AM IST, before 8 AM IST)
    now = datetime.now()
    tomorrow = now + timedelta(days=1)
    end_time = tomorrow.replace(hour=4, minute=15, second=0, microsecond=0)

    # Space posts by 30 minutes (or 20 minutes if more than 12 posts)
    gap_minutes = 30 if num_posts <= 12 else 20
    times = []
    for i in range(num_posts):
        post_time = end_time - timedelta(minutes=gap_minutes * (num_posts - 1 - i))
        if post_time <= now + timedelta(minutes=25):
            # Meta Business Suite requires scheduled posts to be at least 20 mins in the future
            post_time = now + timedelta(minutes=25 + 15 * i)
        times.append(post_time)
    return times

def main():
    print("🚀 Running Facebook Auto-Scheduler (Meta Business Suite)...")
    posts = extract_fb_posts(INPUT_FILE)
    if not posts:
        print("❌ No FACEBOOK posts found in tonight.txt.")
        return

    schedule_times = calculate_schedule_times(len(posts))

    print(f"\n✅ Found {len(posts)} valid Facebook posts. Planned schedule:\n")
    for idx, (post, dt_eet) in enumerate(zip(posts, schedule_times), 1):
        dt_ist = dt_eet + timedelta(hours=3, minutes=30)
        preview = post.replace("\n", " ")[:75]
        print(f"{idx:02d}. [{dt_eet.strftime('%b %d %H:%M')} EET / {dt_ist.strftime('%H:%M')} IST] ({len(post)} chars) -> {preview}...")

    confirm = input("\nType 'yes' to launch browser and schedule all posts on Facebook: ").strip().lower()
    if confirm != "yes":
        print("Cancelled.")
        return

    with sync_playwright() as p:
        browser = p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_DIR,
            channel="chrome",
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
            viewport={"width": 1366, "height": 900}
        )
        page = browser.pages[0] if browser.pages else browser.new_page()
        page.goto("https://facebook.com", wait_until="domcontentloaded", timeout=45000)
        time.sleep(5)

        print("\n🔐 Check the Chrome window:")
        print("👉 Make sure you are logged into Meta Business Suite and ITN's Facebook Page is selected.")
        input("Once you see the 'Create post' button on Meta Business Suite, press ENTER here...")

        page = browser.pages[-1]
        page.bring_to_front()

        for idx, (post, dt_eet) in enumerate(zip(posts, schedule_times), 1):
            print(f"⏳ Scheduling FB post {idx}/{len(posts)} for {dt_eet.strftime('%d/%m/%Y %H:%M')} EET...")

            # 1. Click "Create post" button on Meta Business Suite
            create_btn = page.locator('div[role="button"]:has-text("Create post"), a:has-text("Create post"), button:has-text("Create post")').first
            create_btn.click()
            time.sleep(3)

            # 2. Click inside the post text box and insert the Facebook story
            textbox = page.locator('div[role="textbox"]').first
            textbox.wait_for(state="visible", timeout=20000)
            textbox.click()
            time.sleep(0.5)
            page.keyboard.insert_text(post)
            time.sleep(1.5)

            # 3. Toggle "Set date and time" switch ON under Scheduling options
            schedule_toggle = page.locator('input[type="checkbox"][aria-label*="Set date and time" i], [role="switch"][aria-label*="Set date and time" i], label:has-text("Set date and time")').first
            schedule_toggle.scroll_into_view_if_needed()
            schedule_toggle.click()
            time.sleep(2)

            # 4. Fill Date (DD/MM/YYYY for Finland locale), Hour (HH), and Minute (MM)
            date_str = dt_eet.strftime("%d/%m/%Y")
            hour_str = f"{dt_eet.hour:02d}"
            min_str = f"{dt_eet.minute:02d}"

            date_input = page.locator('input[placeholder*="DD/MM/YYYY" i], input[aria-label*="Date" i]').first
            date_input.click()
            page.keyboard.press("Control+A")
            page.keyboard.insert_text(date_str)
            page.keyboard.press("Enter")
            time.sleep(0.5)

            hour_input = page.locator('input[aria-label*="Hour" i], input[placeholder*="HH" i]').first
            hour_input.click()
            page.keyboard.press("Control+A")
            page.keyboard.insert_text(hour_str)
            time.sleep(0.3)

            min_input = page.locator('input[aria-label*="Minute" i], input[placeholder*="MM" i]').first
            min_input.click()
            page.keyboard.press("Control+A")
            page.keyboard.insert_text(min_str)
            time.sleep(1)

            # 5. Click the final "Schedule" button
            sched_btn = page.locator('div[role="button"]:has-text("Schedule"), button:has-text("Schedule")').last
            sched_btn.click()
            print(f"✅ Scheduled FB post {idx}/{len(posts)}!")
            time.sleep(5)

        print("\n🎉 All Facebook posts are queued in Meta Business Suite!")
        time.sleep(3)
        browser.close()

if __name__ == "__main__":
    main()
