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
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            " (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
    )
    page = context.new_page()

    try:
      page.goto(URL, wait_until="domcontentloaded", timeout=60000)
      page.wait_for_timeout(3000)

      # 1. '신청하기' 버튼 클릭
      apply_btn = page.get_by_text("신청하기", exact=False).first
      if apply_btn.count() == 0:
        print("화면에 '신청하기' 버튼이 없습니다.")
        return False

      apply_btn.click()
      page.wait_for_timeout(3000)  # 달력 팝업(일정 선택) 로딩 대기

      # 2. 달력이 '2027년 1월'을 가리키는지 확인
      body_text = page.inner_text("body")
      if "2027년 1월" not in body_text:
        print("달력 팝업이 열리지 않았거나 2027년 1월 화면이 아닙니다.")
        return False

      # 3. 달력의 각 주(행)에서 1월 1일(금요일)이 있는 첫 번째 주 확인
      # 현재 마감 상태라면 첫 번째 주에 27, 28, 29, 30, 31, 마감, 마감 형태로 보임
      # 1월 1일이 풀리면 '마감' 대신 숫자 '1'이 나타나거나 disabled가 해제됨
      lines = [line.strip() for line in body_text.splitlines() if line.strip()]
      jan_idx = -1
      for i, line in enumerate(lines):
        if "2027년 1월" in line:
          jan_idx = i
          break

      # '2027년 1월' 이후 약 35줄(달력 영역) 텍스트만 추출
      calendar_lines = lines[jan_idx : jan_idx + 40]
      calendar_text = " ".join(calendar_lines)
      print(f"추출된 달력 텍스트: {calendar_text}")

      # 달력에서 '금' 요일 바로 다음부터 시작하는 첫 번째 주에서 1월 1일 체크
      # 만약 '마감'이 4개 미만으로 줄어들었거나, '1'이 독립된 날짜 버튼으로 보이면 알림
      # 가장 정확한 방법: '1'이라는 텍스트를 가진 달력 버튼이 클릭 가능한지 확인
      date_1_buttons = page.locator(
          "button:not([disabled]), [role='button']:not([aria-disabled='true'])"
      ).filter(has_text="1")
      for idx in range(date_1_buttons.count()):
        txt = date_1_buttons.nth(idx).inner_text().strip()
        if txt == "1":
          print("클릭 가능한 '1' 날짜 버튼이 감지되었습니다!")
          return True

      print("아직 1월 1일(금)은 '마감' 상태입니다.")
      return False

    finally:
      browser.close()


if __name__ == "__main__":
  if check_stock():
    send_discord_alert(
        f"🚨 2027년 1월 1일(금) 마감이 풀렸습니다! 지금 바로 확인하세요:\n{URL}"
    )
    print("알림 발송 완료!")
  else:
    print("변동 없음 (마감 유지)")
