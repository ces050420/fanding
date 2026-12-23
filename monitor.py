import os
import requests
from playwright.sync_api import sync_playwright

URL = "https://fanding.kr/@3plzePK8102t/events/2822/"
DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")

def send_discord_alert(msg):
    if not DISCORD_WEBHOOK_URL:
        print("웹훅 URL이 설정되지 않았습니다.")
        return
    requests.post(DISCORD_WEBHOOK_URL, json={"content": msg}, timeout=10)

def check_stock():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        try:
            page.goto(URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(3000)
            body_text = page.inner_text("body")
        finally:
            browser.close()

        # 로딩 오류 헛알림 방지 안전장치
        if len(body_text.strip()) < 50:
            print("페이지 내용이 너무 짧습니다. 로딩 오류로 간주합니다.")
            return False

        compact_text = body_text.replace(" ", "")
        if "인원마감" not in compact_text:
            return True
        return False

if __name__ == "__main__":
    if check_stock():
        send_discord_alert(f"🚨 '인원마감' 문구가 사라졌습니다! 지금 바로 확인하세요:\n{URL}")
        print("알림 발송 완료!")
    else:
        print("아직 인원마감 상태입니다.")
