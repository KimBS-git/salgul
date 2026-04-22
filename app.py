"""
app.py
─────────────────────────────────────────────
Streamlit 진입점 파일.

역할은 최대한 가볍게 유지:
1) 페이지 설정 + 테마 CSS 적용
2) 상단 헤더 + 사이드바 UI
3) 사용자가 고른 "가설" 에 맞는 렌더러 호출 (dispatch)

실제 기능은 아래 모듈에 나뉘어 있다:
    - config.py     : 상수/색상/페이지 설정
    - hypotheses.py : 가설 데이터 정의
    - ui.py         : 테마 CSS, 헤더, 차트 공통 스타일
    - data.py       : Yahoo Finance 데이터 조회/전처리
    - charts.py     : Plotly 차트 생성
    - renderers.py  : 가설별 화면 렌더링 함수
"""

import streamlit as st

from config import PAGE_CONFIG
from hypotheses import hypotheses
from renderers import (
    render_covid,
    render_multi_war,
    render_single_event,
    render_ten_year,
)
from ui import apply_toss_theme, render_page_header

# Streamlit 의 set_page_config 는 "가장 먼저" 호출되어야 한다.
st.set_page_config(**PAGE_CONFIG)


# ── 가설 타입 → 렌더러 매핑 ──────────────────────────────
# 새로운 가설 타입을 추가할 땐 여기에 한 줄만 등록하면 된다.
RENDERERS = {
    "multi_war": render_multi_war,
    "ten_year":  render_ten_year,
    "covid":     render_covid,
}


def main() -> None:
    # 1) 전체 테마 CSS 적용
    apply_toss_theme()

    # 2) 상단 타이틀 카드
    render_page_header(
        "시장 충격 요인별 주가 변동성 분석",
        "특정 경제적·정치적 사건이 핵심 지수 및 관련 주식에 미치는 영향을 비교합니다. "
        "모든 주가는 사건 발생 당일을 100으로 정규화합니다.",
    )

    # 3) 사이드바: 가설 선택
    st.sidebar.header("분석 가설 선택")
    selected = st.sidebar.radio(
        "확인할 가설을 선택하세요:",
        list(hypotheses.keys()),
    )
    st.sidebar.markdown("---")
    st.sidebar.markdown("**데이터 출처**: Yahoo Finance")
    st.sidebar.caption("차트 위에 마우스를 올리면 상세 수치를 확인할 수 있습니다.")

    # 4) 선택된 가설에 맞는 렌더러를 찾아 호출
    hypo_data = hypotheses[selected]
    st.subheader(selected)

    renderer = RENDERERS.get(hypo_data.get("type"))
    if renderer:
        renderer(hypo_data)
    else:
        # 지정된 type 이 없으면 범용(단일 이벤트) 렌더러를 사용
        render_single_event(hypo_data)


if __name__ == "__main__":
    main()
