import re
import time
from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright

INPUT_FILE = "tonight.txt"
PROFILE_DIR = "./x_browser_profile"

def extract_x_posts(filename):
    with open(filename, "r", encoding="utf-8") as f:
        text = f.read()

    text = text.replace("\r\n", "\n")
    pattern = r"(?:^|\|)\s*X POST\s*(?:\||\n)\s*(.*?)\s*\d+/280\s*characters\s*(?:\||$|\n)"
    matches = re.findall(pattern, text, re.DOTALL | re.MULTILINE)

    cleaned_posts = []
    for raw in matches:
        lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw.strip().split("\n")]
        post = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()

        if len(post) > 280:
            print(f"⚠️ WARNING: Post is {len(post)} chars (over 280), skipping:\n{post}\n")
        elif post:
            cleaned_posts.append(post)

    return cleaned_posts

def calculate_schedule_times(num_posts):
    # Target: finish all posts by 04:15 AM EET tomorrow (= 07:45 AM IST, before 8 AM IST)
    # Uses clean 15-minute aligned slots so every time matches X's picker list
    now = datetime.now()
    tomorrow = now + timedelta(days=1)
    end_time = tomorrow.replace(hour=4, minute=15, second=0, microsecond=0)

    gap_minutes = 30 if num_posts <= 12 else 15
    times = []
    for i in range(num_posts):
        post_time = end_time - timedelta(minutes=gap_minutes * (num_posts - 1 - i))
        if post_time <= now + timedelta(minutes=15):
            # Round up to next 15-minute mark
            mins_to_add = 15 - (now.minute % 15)
            base = (now + timedelta(minutes=mins_to_add)).replace(second=0, microsecond=0)
            post_time = base + timedelta(minutes=15 * i)
        times.append(post_time)
    return times

def format_12h_slot(dt):
    # Formats 23:30 -> "11:30 PM", 00:15 -> "12:15 AM", 04:15 -> "4:15 AM"
    hour_12 = dt.hour % 12
    if hour_12 == 0:
        hour_12 = 12
    ampm = "AM" if dt.hour < 12 else "PM"
    return f"{hour_12}:{dt.minute:02d} {ampm}"

def main():
    print("🚀 Running V6 Script (New X Calendar UI)...")
    posts = extract_x_posts(INPUT_FILE)
    if not posts:
        print("❌ No X POST items found in tonight.txt. Make sure tonight.txt is saved!")
        return

    schedule_times = calculate_schedule_times(len(posts))

    print(f"\n✅ Found {len(posts)} valid X posts. Planned schedule:\n")
    for idx, (post, dt_eet) in enumerate(zip(posts, schedule_times), 1):
        dt_ist = dt_eet + timedelta(hours=3, minutes=30)
        preview = post.replace("\n", " ")[:70]
        print(f"{idx:02d}. [{dt_eet.strftime('%b %d %H:%M')} EET / {dt_ist.strftime('%H:%M')} IST] ({len(post)} chars) -> {preview}...")

    confirm = input("\nType 'yes' to launch browser: ").strip().lower()
    if confirm != "yes":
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
        page.goto("https://x.com", wait_until="domcontentloaded", timeout=45000)
        time.sleep(4)

        input("\n👉 Make sure you are logged into ITN's X Home feed in Chrome, then press ENTER here...")
        page = browser.pages[-1]
        page.bring_to_front()

        for idx, (post, dt_eet) in enumerate(zip(posts, schedule_times), 1):
            time_12h = format_12h_slot(dt_eet)
            time_24h_dot = f"{dt_eet.hour:02d}.{dt_eet.minute:02d}"
            print(f"⏳ Scheduling post {idx}/{len(posts)} for {dt_eet.strftime('%b %d')} at {time_12h} EET...")

            # 1. Open Post modal
            page.locator('a[href="/compose/post"]').first.click()
            time.sleep(2)

            # 2. Type post text
            page.keyboard.insert_text(post)
            time.sleep(1)

            # 3. Open Schedule calendar popup
            page.locator('[aria-label*="Schedule" i], [data-testid*="schedule" i]').last.click()
            time.sleep(2)

            # 4. Click the day number on the calendar grid (e.g., "20" or "21")
            day_str = str(dt_eet.day)
            # Match calendar day cell with exact day number
            day_cells = page.locator(f'div[role="button"]:text-is("{day_str}"), button:text-is("{day_str}"), span:text-is("{day_str}")')
            # If day <= 7 and appears twice (current month vs next month greyed out), pick first; if day >= 25, pick last
            if dt_eet.day <= 14:
                day_cells.first.click()
            else:
                day_cells.last.click()
            time.sleep(1)

            # 5. Select the time (try clicking the 12h slot in the list, or typing into the time input)
            slot_btn = page.locator(f'text="{time_12h}"')
            if slot_btn.count() > 0:
                slot_btn.first.scroll_into_view_if_needed()
                slot_btn.first.click()
            else:
                # Fallback: fill the HH.MM time input box directly
                time_input = page.locator('input[type="text"], input[type="time"]').last
                time_input.click()
                page.keyboard.press("Control+A")
                page.keyboard.insert_text(time_24h_dot)
                page.keyboard.press("Enter")
            time.sleep(1.5)

            # 6. Click Confirm / Schedule button to finalize
            confirm_btn = page.locator('button:has-text("Confirm"), button:has-text("Schedule")').last
            confirm_btn.click()
            time.sleep(1.5)

            # If a second "Schedule" button appears on the main compose modal, click it too
            final_sched = page.locator('[data-testid="tweetButton"], button:has-text("Schedule")')
            if final_sched.count() > 0 and final_sched.last.is_visible():
                final_sched.last.click()

            print(f"✅ Scheduled post {idx}/{len(posts)}!")
            time.sleep(4)

        print("\n🎉 All posts scheduled! Check your Scheduled tab on X to verify.")
        time.sleep(3)
        browser.close()

if __name__ == "__main__":
    main()
