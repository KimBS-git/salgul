"""
charts.py
─────────────────────────────────────────────
Plotly 로 차트를 "만들기만" 하는 파일.
데이터 수집(data.py) 과 화면 렌더링(renderers.py) 의
중간 계층 역할을 한다.

모든 함수는 go.Figure 를 반환하며,
마지막에 ui.style_figure() 로 공통 스타일을 적용한다.
"""

import plotly.graph_objects as go

from config import (
    BORDER_LIGHT,
    DOWN_COLORS,
    PRIMARY_BLUE,
    SERIES_COLORS,
    TEXT_SECONDARY,
    UP_COLORS,
)
from ui import fmt_man, style_figure


# ── 전쟁 3건 비교 ────────────────────────────────────────
def plot_multi_war(series_list, title: str | None = None):
    """
    전쟁별 + 벤치마크 지수별(D-Day 기준) 정규화 지수를 한 차트에 겹쳐 그린다.
    series_list 원소 예시:
        {
            "df": DataFrame,
            "label": "이라크전쟁 - S&P 500",
            "war_idx": 0,
            "benchmark_idx": 0,
        }
    """
    fig = go.Figure()
    # 색상은 전쟁 기준, 선 스타일은 지수 기준으로 분리해서 가독성을 높인다.
    war_colors = [SERIES_COLORS[0], SERIES_COLORS[1], SERIES_COLORS[3]]
    benchmark_dashes = ["solid", "dot", "dash", "dashdot"]
    unique_benchmarks = {
        series["benchmark_name"]
        for series in series_list
        if "benchmark_name" in series
    }

    for series in series_list:
        df = series["df"]
        if df is None or df.empty:
            continue
        label = series["label"]
        color = war_colors[series["war_idx"] % len(war_colors)]
        # 한 차트 안에 벤치마크가 1개면 선 스타일은 통일(가독성 개선)
        if len(unique_benchmarks) <= 1:
            dash = "solid"
        else:
            dash = benchmark_dashes[series["benchmark_idx"] % len(benchmark_dashes)]

        # 마우스 호버 시 상세 정보 문자열
        hover_text = df.apply(
            lambda row: (
                f"구분: {label}<br>"
                f"날짜: {row['Date'].strftime('%Y-%m-%d')}<br>"
                f"D-Day: {int(row['D-Day'])}<br>"
                f"정규화 지수: {row['Normalized_Close']:.2f}"
            ),
            axis=1,
        )
        fig.add_trace(go.Scatter(
            x=df["D-Day"], y=df["Normalized_Close"],
            mode="lines", name=label,
            line=dict(width=3, color=color, dash=dash),
            hoverinfo="text", text=hover_text,
        ))

    # D-Day 0 위치에 세로 점선 (전쟁 발발 시점)
    fig.add_shape(
        type="line", x0=0, y0=0, x1=0, y1=1,
        yref="paper", xref="x",
        line=dict(color=PRIMARY_BLUE, width=2, dash="dash"),
    )
    fig.add_annotation(
        x=0, y=1.07, yref="paper", xref="x",
        text="전쟁 발발일", showarrow=False,
        font=dict(color="white", size=12),
        bgcolor=PRIMARY_BLUE, borderpad=4,
    )
    # 기준선(100) 수평 점선
    dday_values = []
    for series in series_list:
        df = series.get("df")
        if df is None or df.empty:
            continue
        dday_values.extend(int(v) for v in df["D-Day"])
    min_dday = min(dday_values) if dday_values else -50
    max_dday = max(dday_values) if dday_values else 50
    fig.add_shape(
        type="line", x0=min_dday, y0=100, x1=max_dday, y1=100,
        xref="x", yref="y",
        line=dict(color=BORDER_LIGHT, width=1, dash="dot"),
    )

    chart_title = title or "세 가지 전쟁 전후 S&P 500 / NASDAQ 100 변동 비교 (발발일=100)"
    fig = style_figure(
        fig,
        chart_title,
        "전쟁 발발일로부터 경과한 거래일 (D-Day)",
        "정규화 지수 (발발일 종가 = 100)",
    )
    # 가설 1 차트는 제목이 길고 범례 항목이 많아 상단 겹침이 발생하므로
    # 범례를 하단으로 내리고 하단 여백을 늘려 가독성을 확보한다.
    fig.update_layout(
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.22,
            xanchor="left",
            x=0,
        ),
        margin=dict(b=95),
    )
    return fig


# ── 10년 적립식: 라인 차트 ───────────────────────────────
def plot_ten_year_line(results, initial_krw):
    """
    종목별 평가금액(만원) 추이를 라인 차트로 표현.
    기준선으로 초기 투자금을 점선으로 함께 그려준다.
    """
    colors = SERIES_COLORS
    fig = go.Figure()

    for idx, (name, rows) in enumerate(results.items()):
        if not rows:
            continue
        years = [r["연도"] for r in rows]
        values = [r["평가금액(원)"] / 10_000 for r in rows]  # 만원 단위
        hover = [
            f"{name}<br>{r['날짜']}<br>"
            f"평가금액: {fmt_man(r['평가금액(원)'])}<br>"
            f"누적수익률: {r['누적수익률(%)']:+.1f}%"
            for r in rows
        ]
        fig.add_trace(go.Scatter(
            x=years, y=values,
            mode="lines+markers", name=name,
            line=dict(width=3, color=colors[idx % len(colors)]),
            marker=dict(size=8),
            hoverinfo="text", text=hover,
        ))

    # 초기 투자금 기준선 (수평 점선)
    base_y = initial_krw / 10_000
    fig.add_shape(
        type="line",
        x0=2016, y0=base_y, x1=2026, y1=base_y,
        xref="x", yref="y",
        line=dict(color=BORDER_LIGHT, width=1, dash="dot"),
    )
    fig.add_annotation(
        x=2016.2, y=base_y * 1.05,
        xref="x", yref="y",
        text="초기 투자금 400만원", showarrow=False,
        font=dict(color=TEXT_SECONDARY, size=11),
    )

    style_figure(
        fig,
        "400만원 투자 시 10년간 평가금액 변화 (2016.02 ~ 2026.02)",
        "연도 (매년 2월 기준)",
        "평가금액 (만원)",
    )
    # x축을 1년 간격으로 고정
    fig.update_xaxes(tickmode="linear", dtick=1)
    return fig


# ── 10년 적립식: 최종 평가금액 바 차트 ───────────────────
def plot_ten_year_bar(results):
    """마지막 시점(2026년)의 평가금액을 종목별로 정렬해 바 차트로 표시."""
    colors = SERIES_COLORS
    names, finals, growths = [], [], []

    # 각 종목의 마지막 값만 추출
    for name, rows in results.items():
        if not rows:
            continue
        last = rows[-1]
        names.append(name)
        finals.append(last["평가금액(원)"] / 10_000)
        growths.append(last["누적수익률(%)"])

    # 평가금액 내림차순 정렬
    sorted_data = sorted(
        zip(finals, growths, names, colors[:len(names)]),
        reverse=True,
    )
    finals_s, growths_s, names_s, colors_s = zip(*sorted_data)

    fig = go.Figure(go.Bar(
        x=list(names_s),
        y=list(finals_s),
        marker_color=list(colors_s),
        text=[f"{fmt_man(v*10_000)}<br>({g:+.0f}%)"
              for v, g in zip(finals_s, growths_s)],
        textposition="outside",
        hovertemplate="%{x}<br>최종 평가금액: %{y:,.0f}만원<extra></extra>",
    ))

    style_figure(
        fig,
        "10년 후 최종 평가금액 비교 (초기 투자 400만원)",
        "",
        "최종 평가금액 (만원)",
    )
    fig.update_layout(showlegend=False)
    return fig


# ── 코로나: 상승/하락 각각의 차트 ────────────────────────
def plot_covid_chart(data_dict, title, colors):
    """
    코로나 수혜/피해 종목들의 정규화 주가 추이를 그린다.
    colors 는 그룹별(UP/DOWN) 로 다른 팔레트를 넘겨 구분한다.
    """
    fig = go.Figure()
    dash_styles = ["solid", "dot", "dash", "dashdot"]

    for idx, (name, df) in enumerate(data_dict.items()):
        hover_text = df.apply(
            lambda row: (
                f"{name}<br>"
                f"날짜: {row['Date'].strftime('%Y-%m-%d')}<br>"
                f"D-Day: {int(row['D-Day'])}<br>"
                f"지수: {row['Normalized_Close']:.1f}"
            ),
            axis=1,
        )
        fig.add_trace(go.Scatter(
            x=df["D-Day"], y=df["Normalized_Close"],
            mode="lines", name=name,
            line=dict(
                width=3,
                color=colors[idx % len(colors)],
                dash=dash_styles[idx % len(dash_styles)],
            ),
            hoverinfo="text", text=hover_text,
        ))

    # 팬데믹 선언일(D-Day 0) 세로 점선
    fig.add_shape(
        type="line", x0=0, y0=0, x1=0, y1=1,
        yref="paper", xref="x",
        line=dict(color=PRIMARY_BLUE, width=2, dash="dash"),
    )
    fig.add_annotation(
        x=0, y=1.08, yref="paper", xref="x",
        text="팬데믹 선언<br>(2020.03.11)", showarrow=False,
        font=dict(color="white", size=11),
        bgcolor=PRIMARY_BLUE, borderpad=3,
    )
    # 100 기준선 (현재 데이터 범위 끝까지 그린다)
    max_dday = max(
        int(df["D-Day"].max())
        for df in data_dict.values()
        if df is not None and not df.empty
    )
    fig.add_shape(
        type="line", x0=-30, y0=100, x1=max_dday, y1=100,
        xref="x", yref="y",
        line=dict(color=BORDER_LIGHT, width=1, dash="dot"),
    )

    return style_figure(
        fig, title,
        "팬데믹 선언일로부터 경과한 거래일",
        "정규화 주가 (선언일=100)",
    )


# ── 단일 이벤트 (범용, 기본 렌더러용) ────────────────────
def plot_data(data_dict, case_name):
    """
    가설 type 이 특정되지 않은 "단일 이벤트" 형태를 그릴 때 사용하는
    범용 플로팅 함수. multi_war/covid/ten_year 외의 보조용.
    """
    fig = go.Figure()
    colors = SERIES_COLORS

    for idx, (name, df) in enumerate(data_dict.items()):
        color = colors[idx % len(colors)]
        hover_text = df.apply(
            lambda row: (
                f"Date: {row['Date'].strftime('%Y-%m-%d')}<br>"
                f"D-Day: {row['D-Day']}<br>"
                f"정규화 지수: {row['Normalized_Close']:.2f}"
            ),
            axis=1,
        )
        fig.add_trace(go.Scatter(
            x=df["D-Day"], y=df["Normalized_Close"],
            mode="lines", name=name,
            line=dict(width=3, color=color),
            hoverinfo="text", text=hover_text,
        ))

    fig.add_shape(
        type="line", x0=0, y0=0, x1=0, y1=1,
        yref="paper", xref="x",
        line=dict(color=PRIMARY_BLUE, width=2, dash="dash"),
    )
    fig.add_annotation(
        x=0, y=1.05, yref="paper", xref="x",
        text=f"이벤트 발생일<br>({case_name})", showarrow=False,
        font=dict(color="white", size=12),
        bgcolor=PRIMARY_BLUE, borderpad=4,
    )
    return style_figure(
        fig,
        "사건 발생 전후 주가 변동 지수 (발생일=100)",
        "기준일로부터 경과한 거래일 (D-Day)",
        "정규화된 주가 (발생일 종가 = 100)",
    )


# 외부에 명시적으로 재노출 (renderers.py 에서 쓰는 색상 팔레트)
__all__ = [
    "plot_multi_war",
    "plot_ten_year_line",
    "plot_ten_year_bar",
    "plot_covid_chart",
    "plot_data",
    "UP_COLORS",
    "DOWN_COLORS",
]
