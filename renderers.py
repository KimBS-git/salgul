"""
renderers.py
─────────────────────────────────────────────
각 "가설 타입" 별로 실제 Streamlit 화면을 그리는 함수들을 모아놓은 파일.

- render_multi_war   : 전쟁 3건 비교
- render_ten_year    : 10년 적립식 투자 시뮬레이션
- render_covid       : 코로나 수혜/피해 종목 비교
- render_single_event: 기타(범용) 단일 이벤트

app.py(main) 는 hypotheses.type 값을 보고 여기의 함수 중 하나를 호출한다.
"""

from datetime import datetime

import pandas as pd
import streamlit as st

from charts import (
    DOWN_COLORS,
    UP_COLORS,
    plot_covid_chart,
    plot_data,
    plot_multi_war,
    plot_ten_year_bar,
    plot_ten_year_line,
)
from config import DISPLAY_USD_KRW, NEGATIVE, POSITIVE
from data import (
    fetch_and_process_data,
    fetch_covid_data,
    fetch_ten_year_data,
    fetch_war_data,
)
from ui import fmt_man


# ── 공통 유틸 ────────────────────────────────────────────
def _raw_table_krw_pct(df: pd.DataFrame) -> pd.DataFrame:
    """
    원시 데이터 표용: 종가는 표시용 환율로 원화 정수(소수 버림),
    기준일(D-Day 0) 종가 대비 등락률은 정수 % (소수 버림).
    """
    base_rows = df[df["D-Day"] == 0]
    if base_rows.empty:
        return pd.DataFrame()
    base_usd = float(base_rows["Close"].iloc[0])
    out = df[["Date", "D-Day", "Close"]].copy()
    out["Date"] = out["Date"].dt.date
    out["종가(원)"] = (out["Close"] * DISPLAY_USD_KRW).apply(int)
    out["기준일대비(%)"] = ((out["Close"] / base_usd - 1.0) * 100.0).apply(int)
    return out[["Date", "D-Day", "종가(원)", "기준일대비(%)"]]


def _render_description_card(description: str) -> None:
    """상단에 '가설 내용' 설명 카드를 공통으로 그려준다."""
    st.markdown(
        f"""
        <div class="fin-card">
            <b>가설 내용</b><br>{description}
        </div>
        """,
        unsafe_allow_html=True,
    )


# ── 가설 1: 전쟁 3건 비교 ────────────────────────────────
def render_multi_war(hypo_data: dict) -> None:
    _render_description_card(hypo_data["description"])

    wars = hypo_data["wars"]
    # 기본값은 S&P 500만 유지(하위 호환), 설정 시 여러 지수 비교 가능
    benchmarks = hypo_data.get("benchmarks", {"^GSPC": "S&P 500"})

    # 어떤 전쟁을 비교하는지 표 형태로 요약
    war_df = pd.DataFrame([
        {"전쟁": w["name"], "기준일": w["date"], "주요 사건": w["note"]}
        for w in wars
    ])
    st.table(war_df.set_index("전쟁"))
    st.caption(
        "비교 지수: " + ", ".join(benchmarks.values())
    )

    # 진행 중인 전쟁이 있다면 안내 메시지
    ongoing_wars = [w["name"] for w in wars if w.get("ongoing")]
    if ongoing_wars:
        st.info(
            f"⚠️ **{', '.join(ongoing_wars)}**은 현재 진행 중입니다. "
            f"데이터는 오늘({datetime.today().strftime('%Y-%m-%d')})까지만 표시됩니다."
        )

    # 전쟁 x 지수 조합으로 데이터 조회
    with st.spinner("야후 파이낸스에서 데이터를 불러오고 있습니다..."):
        series_list = []
        for war_idx, w in enumerate(wars):
            for benchmark_idx, (ticker, benchmark_name) in enumerate(benchmarks.items()):
                df = fetch_war_data(
                    w["name"],
                    ticker,
                    w["date"],
                    window=50,
                    ongoing=w.get("ongoing", False),
                )
                series_list.append({
                    "df": df,
                    "label": f"{w['name']} - {benchmark_name}",
                    "war_name": w["name"],
                    "benchmark_name": benchmark_name,
                    "war_idx": war_idx,
                    "benchmark_idx": benchmark_idx,
                })

    # 모든 조회가 실패했으면 종료
    if not any(s["df"] is not None for s in series_list):
        st.warning("데이터를 불러오지 못했습니다.")
        return

    # 비교 차트: 지수별로 분리해 가독성 개선
    st.markdown("### 전쟁별 지수 비교 차트")
    benchmark_order = list(benchmarks.values())
    grouped_series = {
        benchmark_name: [s for s in series_list if s["benchmark_name"] == benchmark_name]
        for benchmark_name in benchmark_order
    }

    # 벤치마크가 2개 이상이면 2열로 배치, 아니면 단일 컬럼 사용
    if len(grouped_series) >= 2:
        columns = st.columns(2)
        for idx, benchmark_name in enumerate(benchmark_order):
            with columns[idx % 2]:
                st.plotly_chart(
                    plot_multi_war(
                        grouped_series[benchmark_name],
                        title=f"세 가지 전쟁 전후 {benchmark_name} 변동 비교 (발발일=100)",
                    ),
                    use_container_width=True,
                )
    else:
        for benchmark_name in benchmark_order:
            st.plotly_chart(
                plot_multi_war(
                    grouped_series[benchmark_name],
                    title=f"세 가지 전쟁 전후 {benchmark_name} 변동 비교 (발발일=100)",
                ),
                use_container_width=True,
            )

    # 각 전쟁/지수 조합별 주요 등락률 요약
    st.markdown("### 전쟁 발발 전후 지수 등락률 요약")
    summary_rows = []
    for series in series_list:
        df = series["df"]
        if df is None or df.empty:
            summary_rows.append({
                "전쟁": series["war_name"],
                "지수": series["benchmark_name"],
                "D-5 → D-Day": "-",
                "D-Day → D+5": "-",
                "D-Day → D+20": "-",
                "D-Day → D+50": "-",
            })
            continue

        b5 = df[df["D-Day"] == -5]["Normalized_Close"]
        a5 = df[df["D-Day"] == 5]["Normalized_Close"]
        a20 = df[df["D-Day"] == 20]["Normalized_Close"]
        a50 = df[df["D-Day"] == 50]["Normalized_Close"]

        b5 = float(b5.iloc[0]) if not b5.empty else None
        a5 = float(a5.iloc[0]) if not a5.empty else None
        a20 = float(a20.iloc[0]) if not a20.empty else None
        a50 = float(a50.iloc[0]) if not a50.empty else None

        summary_rows.append({
            "전쟁": series["war_name"],
            "지수": series["benchmark_name"],
            "D-5 → D-Day": f"{(100 - b5):.2f}%" if b5 is not None else "-",
            "D-Day → D+5": f"{(a5 - 100):+.2f}%" if a5 is not None else "-",
            "D-Day → D+20": f"{(a20 - 100):+.2f}%" if a20 is not None else "-",
            "D-Day → D+50": f"{(a50 - 100):+.2f}%" if a50 is not None else "-",
        })

    st.dataframe(
        pd.DataFrame(summary_rows).set_index(["전쟁", "지수"]),
        use_container_width=True,
    )

    # 원시 데이터 확인용 expander
    with st.expander("원시 정규화 데이터 보기"):
        st.caption(
            f"종가는 표시용 환율 USD 1 = {DISPLAY_USD_KRW:,}원으로 환산한 정수(원)이며, "
            "기준일대비(%)는 D-Day 0일 종가 대비 변동률의 정수 부분입니다."
        )
        for series in series_list:
            df = series["df"]
            if df is None:
                continue
            st.markdown(f"**{series['war_name']} - {series['benchmark_name']}**")
            display_df = _raw_table_krw_pct(df)
            if display_df.empty:
                st.caption("D-Day 0 행이 없어 표를 만들 수 없습니다.")
                continue
            st.dataframe(display_df.set_index("D-Day"))


# ── 가설 2: 10년 적립식 시뮬레이션 ──────────────────────
def render_ten_year(hypo_data: dict) -> None:
    initial = hypo_data["initial_krw"]
    _render_description_card(hypo_data["description"])

    with st.spinner("야후 파이낸스에서 10년치 데이터를 불러오고 있습니다..."):
        results = fetch_ten_year_data(hypo_data["tickers"], initial)

    if not results:
        st.warning("데이터를 불러오지 못했습니다.")
        return

    # 1) 연도별 평가금액 라인 차트
    st.plotly_chart(plot_ten_year_line(results, initial), use_container_width=True)

    # 2) 10년 뒤 최종 평가금액 바 차트
    st.plotly_chart(plot_ten_year_bar(results), use_container_width=True)

    # 3) 종목별 연도별 요약 카드
    st.markdown("### 종목별 연도별 평가금액 및 누적수익률")
    cols = st.columns(len(results))
    for col, (name, rows) in zip(cols, results.items()):
        col.markdown(f"**{name}**")
        for r in rows:
            growth = r["누적수익률(%)"]
            arrow = "▲" if growth >= 0 else "▼"
            color = POSITIVE if growth >= 0 else NEGATIVE
            col.markdown(
                f"{r['연도']}년: {fmt_man(r['평가금액(원)'])} "
                f"<span style='color:{color};font-weight:600;'>"
                f"{arrow}{abs(growth):.1f}%</span>",
                unsafe_allow_html=True,
            )

    # 4) 연도별 상세 테이블 (접힘)
    with st.expander("연도별 상세 데이터 보기"):
        for name, rows in results.items():
            st.markdown(f"**{name}**")
            df_show = pd.DataFrame(rows).set_index("연도")
            df_show["평가금액(원)"] = df_show["평가금액(원)"].apply(fmt_man)
            df_show["누적수익률(%)"] = df_show["누적수익률(%)"].apply(lambda x: f"{x:+.2f}%")
            st.dataframe(df_show)


# ── 가설 3: 코로나 수혜/피해 종목 비교 ──────────────────
def render_covid(hypo_data: dict) -> None:
    _render_description_card(hypo_data["description"])

    with st.spinner("야후 파이낸스에서 데이터를 불러오고 있습니다..."):
        # D+150 요약까지 계산할 수 있도록 after 구간을 150일까지 확장
        up_data = fetch_covid_data(
            hypo_data["up_tickers"],
            hypo_data["date"],
            window_after=150,
        )
        down_data = fetch_covid_data(
            hypo_data["down_tickers"],
            hypo_data["date"],
            window_after=150,
        )

    if not up_data and not down_data:
        st.warning("데이터를 불러오지 못했습니다.")
        return

    # 상승/하락 차트를 좌우로 나란히 배치
    col_up, col_down = st.columns(2)
    with col_up:
        if up_data:
            st.plotly_chart(
                plot_covid_chart(up_data, "📈 코로나 수혜 종목 (떡상)", UP_COLORS),
                use_container_width=True,
            )
    with col_down:
        if down_data:
            st.plotly_chart(
                plot_covid_chart(down_data, "📉 코로나 피해 종목 (떡락)", DOWN_COLORS),
                use_container_width=True,
            )

    # 주요 시점별 등락률 요약 테이블
    st.markdown("### 주요 시점별 등락률 요약 (팬데믹 선언일 = 0%)")

    def get_change(data_dict: dict, dday: int) -> dict:
        """dday 시점의 (정규화가-100) 값을 종목별로 뽑아 반환."""
        result = {}
        for name, df in data_dict.items():
            row = df[df["D-Day"] == dday]["Normalized_Close"]
            result[name] = round(float(row.iloc[0]) - 100, 1) if not row.empty else None
        return result

    checkpoints = {"D+30": 30, "D+90": 90, "D+120": 120, "D+150": 150}
    summary_rows = []
    for label, dday in checkpoints.items():
        up_ch = get_change(up_data, dday)
        down_ch = get_change(down_data, dday)
        row = {"시점": label}
        row.update({k: (f"{v:+.1f}%" if v is not None else "-") for k, v in up_ch.items()})
        row.update({k: (f"{v:+.1f}%" if v is not None else "-") for k, v in down_ch.items()})
        summary_rows.append(row)

    st.dataframe(
        pd.DataFrame(summary_rows).set_index("시점"),
        use_container_width=True,
    )

    # 원시 데이터 보기
    with st.expander("원시 데이터 보기"):
        st.caption(
            f"종가는 표시용 환율 USD 1 = {DISPLAY_USD_KRW:,}원으로 환산한 정수(원)이며, "
            "기준일대비(%)는 D-Day 0일 종가 대비 변동률의 정수 부분입니다."
        )
        for label, data in [("📈 상승 종목", up_data), ("📉 하락 종목", down_data)]:
            st.markdown(f"**{label}**")
            for name, df in data.items():
                st.markdown(f"_{name}_")
                show = _raw_table_krw_pct(df)
                if show.empty:
                    st.caption("D-Day 0 행이 없어 표를 만들 수 없습니다.")
                    continue
                st.dataframe(show.set_index("D-Day"))


# ── (보조) 단일 이벤트 범용 렌더러 ───────────────────────
def render_single_event(hypo_data: dict) -> None:
    """
    가설이 multi_war/ten_year/covid 어느 것에도 해당하지 않을 때의
    기본 렌더러. hypo_data 에 'case', 'tickers', 'date' 가 있을 것을 가정한다.
    """
    st.info(f"💡 **가설 내용**: {hypo_data['description']}")
    st.markdown(
        f"""
        - **분석 대상 사례**: {hypo_data['case']}
        - **분석 종목**: {', '.join(hypo_data['tickers'].values())}
        """
    )

    with st.spinner("야후 파이낸스에서 데이터를 불러오고 있습니다..."):
        processed_data = fetch_and_process_data(hypo_data["tickers"], hypo_data["date"])

    if not processed_data:
        st.warning("데이터를 불러오지 못했습니다. Yahoo Finance 연결 상태를 확인해주세요.")
        return

    st.plotly_chart(
        plot_data(processed_data, hypo_data["case"]),
        use_container_width=True,
    )
    with st.expander("원시 정규화 데이터 보기"):
        for name, df in processed_data.items():
            st.markdown(f"**{name}**")
            display_df = df[["Date", "D-Day", "Close", "Normalized_Close"]].copy()
            display_df["Date"] = display_df["Date"].dt.date
            st.dataframe(display_df.set_index("D-Day"))
