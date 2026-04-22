"""
config.py
─────────────────────────────────────────────
프로젝트 전역에서 사용하는 색상 팔레트와
Streamlit 페이지 기본 설정값을 모아놓은 파일.

여기만 수정하면 전체 앱의 색감/레이아웃 톤을
한 번에 바꿀 수 있도록 분리해 두었다.
"""

# ── Streamlit 페이지 기본 설정값 ─────────────────────────
# (app.py 에서 st.set_page_config 에 그대로 넘겨 사용)
PAGE_CONFIG = {
    "page_title": "주식 파급력 요인 분석",
    "layout": "wide",
    "initial_sidebar_state": "expanded",
}

# ── 기본 컬러 팔레트 (토스 느낌의 밝은 테마) ─────────────
WHITE           = "#FFFFFF"   # 배경
TEXT_PRIMARY    = "#191F28"   # 본문/제목 글자색
TEXT_SECONDARY  = "#8B95A1"   # 보조 설명 글자색
PRIMARY_BLUE    = "#3182F6"   # 버튼/강조 포인트
BORDER_LIGHT    = "#E5E8EB"   # 카드/차트 테두리
CARD_BG         = "#F9FAFB"   # 카드 배경

# 상승/하락 시 사용하는 대표 색 (%등락률 표시용)
POSITIVE = "#0CA678"
NEGATIVE = "#E03131"

# 일반적인 다중 시계열 비교에 쓰는 색상 목록
SERIES_COLORS = ["#3182F6", "#12B886", "#845EF7", "#FF922B", "#E64980", "#495057"]

# 코로나 차트처럼 "상승 그룹" 과 "하락 그룹" 을 동시에
# 그릴 때 사용하는 별도 색 세트
UP_COLORS   = ["#12B886", "#2F9E44", "#82C91E", "#66D9E8"]
DOWN_COLORS = ["#FA5252", "#E03131", "#F76707", "#C2255C"]
