Automated Editorial Social Scheduler (Python + Playwright)

A lightweight, zero-API-cost browser automation pipeline built to parse structured editorial news packs, validate character limits, calculate cross-timezone publishing intervals, and queue posts into X's native scheduler.

Problem & Business Context

Running a daily digital news operation across two time zones (Helsinki EET and New Delhi IST) requires publishing 15+ verified stories at 15–30 minute intervals before the 8:00 AM IST (4:30 AM EET) morning news window. Relying on manual scheduling takes ~45 minutes every night, while commercial social media scheduling APIs introduce unnecessary recurring costs for an early-stage media-tech startup.

Key Engineering Features

• Structured Text Parsing (re): Extracts clean post copy from multi-section editorial packs while stripping internal metadata tags and preserving paragraph formatting.
• Automated Validation: Enforces strict 280-character limits before launching the browser and flags oversized drafts automatically.
• Cross-Timezone Interval Math (datetime): Computes backward-scheduled publishing slots from a target IST deadline across midnight boundaries into local EET time.
• Persistent Browser Automation (Playwright): Uses a local persistent Chromium context so authentication cookies stay local, interacting directly with X's calendar grid and time-slot UI.
• Human-in-the-Loop Safety Gate: Displays a full terminal preview of every post and its scheduled EET/IST timestamp, requiring explicit confirmation before queuing.

Project Structure

├── schedule_x.py       # Core parser, timezone scheduler, and Playwright automation
├── sample_pack.txt     # Anonymized sample input for testing
├── requirements.txt    # Python dependencies
└── .gitignore          # Excludes live editorial packs and local browser session data

Quick Start (Demo Mode)

1. Install dependencies:bash
pip install -r requirements.txt
playwright install chromium
Use code with caution.
2. Copy sample_pack.txt to tonight.txt (or point INPUT_FILE to sample_pack.txt).
3. Run the scheduler:bash
python schedule_x.py
Use code with caution.