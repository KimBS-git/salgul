"""
data.py
─────────────────────────────────────────────
Yahoo Finance 로부터 주가 데이터를 받아와
"D-Day 기준 정규화 주가" 형태로 가공해주는 함수들을 모아놓은 파일.

모든 fetcher 는
    - 공통 전처리 (MultiIndex 컬럼 평탄화, Date 컬럼 정리)
    - closest_idx 계산 (기준일 이전의 마지막 거래일)
    - window 만큼 앞뒤로 잘라서 D-Day 컬럼 생성
    - 기준일 종가 = 100 으로 정규화한 Normalized_Close 생성
를 수행한다.

@st.cache_data 를 사용해 같은 파라미터의 재조회를 캐싱한다.
"""

from datetime import datetime, timedelta

import pandas as pd
import streamlit as st
import yfinance as yf


def _normalize_df(df: pd.DataFrame) -> pd.DataFrame:
    """
    yfinance 가 돌려주는 DataFrame 의 공통 전처리.
    - MultiIndex 컬럼을 단일 레벨로 평탄화
    - 인덱스를 초기화하고 날짜 컬럼 이름을 'Date' 로 통일
    """
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.reset_index()
    date_col = "Date" if "Date" in df.columns else "index"
    return df.rename(columns={date_col: "Date"})


def _slice_around(
    df: pd.DataFrame,
    target_date: datetime,
    window_before: int,
    window_after: int,
) -> pd.DataFrame | None:
    """
    target_date 를 기준으로 앞뒤 window 거래일만큼 잘라서,
    D-Day 와 Normalized_Close 컬럼을 붙여 반환한다.

    기준일에 거래가 없는 경우(휴장/주말), 기준일 이전의 가장 가까운
    거래일을 "D-Day 0" 으로 사용한다.
    """
    df_past = df[df["Date"] <= pd.to_datetime(target_date)]
    if df_past.empty:
        return None

    closest_idx = df_past.index[-1]
    start_idx = max(0, closest_idx - window_before)
    end_idx = min(len(df), closest_idx + window_after + 1)

    sub_df = df.iloc[start_idx:end_idx].copy()
    sub_df["D-Day"] = sub_df.index - closest_idx

    # 기준일(D-Day 0) 종가를 100 으로 놓고 정규화
    base_price = df.loc[closest_idx, "Close"]
    if isinstance(base_price, pd.Series):
        base_price = base_price.iloc[0]
    sub_df["Normalized_Close"] = (sub_df["Close"] / float(base_price)) * 100
    return sub_df


# ── 단일 이벤트 (범용) ───────────────────────────────────
@st.cache_data(show_spinner=False)
def fetch_and_process_data(tickers_dict: dict, target_date_str: str, window: int = 30) -> dict:
    """
    여러 종목에 대해 "target_date 전후 ±window 거래일"의 정규화 데이터를 수집.
    반환값: {표시이름: DataFrame}
    """
    target_date = datetime.strptime(target_date_str, "%Y-%m-%d")
    start_date = target_date - timedelta(days=60)
    end_date = target_date + timedelta(days=60)

    processed_data: dict = {}
    for ticker, name in tickers_dict.items():
        try:
            df = yf.download(ticker, start=start_date, end=end_date, progress=False)
            if df.empty:
                continue
            df = _normalize_df(df)
            sub_df = _slice_around(df, target_date, window, window)
            if sub_df is None:
                continue
            processed_data[name] = sub_df
        except Exception as e:
            st.error(f"{name}({ticker}) 데이터를 가져오는 데 실패했습니다: {e}")
    return processed_data


# ── 전쟁 전용 (진행 중일 수 있음) ────────────────────────
@st.cache_data(show_spinner=False)
def fetch_war_data(
    war_name: str,
    ticker: str,
    target_date_str: str,
    window: int = 30,
    ongoing: bool = False,
) -> pd.DataFrame | None:
    """
    특정 전쟁 1건에 대한 S&P 500 정규화 데이터를 반환.
    ongoing=True 이면 종료일을 오늘까지로 확장해 "진행 중" 데이터를 지원한다.
    """
    target_date = datetime.strptime(target_date_str, "%Y-%m-%d")
    start_date = target_date - timedelta(days=90)
    end_date = datetime.today() if ongoing else target_date + timedelta(days=90)

    try:
        df = yf.download(ticker, start=start_date, end=end_date, progress=False)
        if df.empty:
            return None
        df = _normalize_df(df)
        sub_df = _slice_around(df, target_date, window, window)
        if sub_df is None:
            return None
        sub_df["War"] = war_name  # 차트 범례용
        return sub_df
    except Exception as e:
        st.error(f"{war_name} 데이터를 가져오는 데 실패했습니다: {e}")
        return None


# ── 10년 적립식 데이터 ───────────────────────────────────
@st.cache_data(show_spinner=False)
def fetch_ten_year_data(tickers_dict: dict, initial_krw: int = 3_000_000) -> dict:
    """
    2016 ~ 2026 각 해의 "2월 첫 거래일" 종가를 뽑아,
    2016 기준 상대 수익률로 평가금액을 계산한다.

    반환 형태:
        {
          "엔비디아": [
              {"연도": 2016, "날짜": "...", "가격(USD)": ..., "평가금액(원)": ..., "누적수익률(%)": ...},
              ...
          ],
          ...
        }
    """
    years = list(range(2016, 2027))
    results: dict = {}

    for ticker, name in tickers_dict.items():
        try:
            df = yf.download(
                ticker,
                start="2016-01-15",
                end="2026-03-01",
                progress=False,
            )
            if df.empty:
                continue
            df = _normalize_df(df)
            df["Date"] = pd.to_datetime(df["Date"])

            yearly_rows = []
            base_price = None
            for year in years:
                target = pd.Timestamp(f"{year}-02-01")
                # 2월 1일 이후 가장 가까운 거래일을 해당 연도의 "값" 으로 사용
                nearby = df[df["Date"] >= target]
                if nearby.empty:
                    # 데이터가 부족하면 이전 거래일로 대체
                    nearby = df[df["Date"] <= target].tail(1)
                if nearby.empty:
                    continue

                row = nearby.iloc[0]
                price = float(row["Close"])

                # 첫 해(2016) 가격을 기준점으로 고정
                if base_price is None:
                    base_price = price

                ratio = price / base_price
                value = initial_krw * ratio          # 평가금액
                growth_pct = (ratio - 1) * 100       # 누적 수익률(%)

                yearly_rows.append({
                    "연도": year,
                    "날짜": row["Date"].strftime("%Y-%m-%d"),
                    "가격(USD)": round(price, 2),
                    "평가금액(원)": round(value),
                    "누적수익률(%)": round(growth_pct, 2),
                })
            results[name] = yearly_rows
        except Exception as e:
            st.error(f"{name}({ticker}) 데이터 오류: {e}")
    return results


# ── 코로나 전용 (앞 30일, 뒤 120일 기본) ─────────────────
@st.cache_data(show_spinner=False)
def fetch_covid_data(
    tickers_dict: dict,
    target_date_str: str,
    window_before: int = 30,
    window_after: int = 120,
) -> dict:
    """
    코로나 팬데믹 선언일 기준으로 앞뒤 구간을 잘라,
    종목별 정규화 주가를 돌려준다. 앞/뒤 윈도우 크기를 달리 둘 수 있다.
    """
    target_date = datetime.strptime(target_date_str, "%Y-%m-%d")
    # 휴장일까지 감안해 조회 구간을 윈도우의 2배로 넉넉히 잡는다
    start_date = target_date - timedelta(days=window_before * 2)
    end_date = target_date + timedelta(days=window_after * 2)

    processed: dict = {}
    for ticker, name in tickers_dict.items():
        try:
            df = yf.download(ticker, start=start_date, end=end_date, progress=False)
            if df.empty:
                continue
            df = _normalize_df(df)
            sub_df = _slice_around(df, target_date, window_before, window_after)
            if sub_df is None:
                continue
            processed[name] = sub_df
        except Exception as e:
            st.error(f"{name}({ticker}) 데이터 오류: {e}")
    return processed
