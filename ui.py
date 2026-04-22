"""
ui.py
─────────────────────────────────────────────
화면에 보여지는 "모양"에 관련된 유틸들을 모아놓은 파일.

- fmt_man        : 원화 금액을 "만원" 단위 문자열로 변환
- apply_toss_theme: Streamlit 전체에 토스 스타일의 CSS 주입
- render_page_header: 상단 타이틀 카드를 그림
- style_figure   : Plotly 차트의 공통 레이아웃/폰트/축 스타일 적용

차트 생성 로직(plot_*) 이나 데이터 로직은 여기에 넣지 않고,
순수하게 "보여주는 방법" 만 담당한다.
"""

import streamlit as st

from config import (
    WHITE,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    PRIMARY_BLUE,
    BORDER_LIGHT,
    CARD_BG,
)


def fmt_man(krw: float) -> str:
    """원(KRW) 금액을 '만원' 단위의 읽기 좋은 문자열로 변환."""
    man = krw / 10_000
    return f"{man:,.0f}만원"


def apply_toss_theme() -> None:
    """
    Streamlit 페이지 전체에 토스 스타일의 밝은 테마 CSS를 주입한다.
    main() 초반에 한 번만 호출하면 된다.
    """
    st.markdown(
        f"""
        <style>
            /* 전체 배경 및 기본 글자색 */
            .stApp {{
                background-color: {WHITE};
                color: {TEXT_PRIMARY};
            }}
            /* 본문 컨테이너 여백 */
            .block-container {{
                padding-top: 1.5rem;
                padding-bottom: 2rem;
            }}
            /* 좌측 사이드바 */
            section[data-testid="stSidebar"] {{
                background: #FBFCFD;
                border-right: 1px solid {BORDER_LIGHT};
            }}
            /* 제목 폰트 스타일 */
            h1, h2, h3 {{
                color: {TEXT_PRIMARY};
                letter-spacing: -0.02em;
            }}
            /* st.metric 카드 형태로 다듬기 */
            div[data-testid="stMetric"] {{
                background: {CARD_BG};
                border: 1px solid {BORDER_LIGHT};
                border-radius: 16px;
                padding: 8px 12px;
            }}
            /* 알림 박스 라운드 처리 */
            div[data-testid="stAlert"] {{
                border-radius: 14px;
            }}
            /* 기본 버튼 = 파란색 CTA */
            .stButton > button {{
                background: {PRIMARY_BLUE};
                color: white;
                border: 0;
                border-radius: 14px;
                font-weight: 600;
                padding: 0.4rem 0.9rem;
            }}
            .stButton > button:hover {{
                background: #1F6FE0;
            }}
            /* 커스텀 카드 박스 (가설 설명/헤더에 사용) */
            .fin-card {{
                background: {CARD_BG};
                border: 1px solid {BORDER_LIGHT};
                border-radius: 16px;
                padding: 16px 18px;
                margin-bottom: 14px;
            }}
            .fin-title {{
                font-size: 26px;
                font-weight: 700;
                color: {TEXT_PRIMARY};
                margin-bottom: 4px;
                letter-spacing: -0.02em;
            }}
            .fin-sub {{
                color: {TEXT_SECONDARY};
                font-size: 14px;
                margin-bottom: 0;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str) -> None:
    """페이지 상단의 타이틀 카드 (제목 + 부제) 를 그린다."""
    st.markdown(
        f"""
        <div class="fin-card">
            <div class="fin-title">{title}</div>
            <p class="fin-sub">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_figure(fig, title: str, x_title: str, y_title: str):
    """
    Plotly Figure 에 공통 스타일(배경/축/폰트/범례)을 적용한다.

    모든 차트가 동일한 톤을 갖도록 한곳에서 관리한다.
    반환값은 입력 fig 그대로 (체이닝 용이).
    """
    fig.update_layout(
        title=dict(text=title, font=dict(size=19, color=TEXT_PRIMARY), x=0.01),
        xaxis_title=x_title,
        yaxis_title=y_title,
        hovermode="x unified",
        plot_bgcolor=WHITE,
        paper_bgcolor=WHITE,
        margin=dict(l=24, r=20, t=60, b=30),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            bgcolor="rgba(0,0,0,0)",
        ),
        font=dict(color=TEXT_PRIMARY, size=13),
    )
    # x/y 축 공통 스타일
    axis_style = dict(
        showgrid=False,
        zeroline=False,
        linecolor=BORDER_LIGHT,
        ticks="outside",
        tickcolor=BORDER_LIGHT,
    )
    fig.update_xaxes(**axis_style)
    fig.update_yaxes(**axis_style)
    return fig
