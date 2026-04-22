# 시장 충격 요인별 주가 변동성 분석

Streamlit 기반의 데이터 시각화 프로젝트입니다.  
정치·경제 이벤트가 주가에 미치는 영향을 `D-Day 정규화` 방식으로 비교합니다.

- 가설 1: 전쟁 발생 전후 S&P 500 비교
- 가설 2: 10년 장기 투자(400만원) 시뮬레이션
- 가설 3: 코로나 팬데믹 수혜/피해 종목 비교

---

## 프로젝트 개요

이 앱은 Yahoo Finance 데이터를 불러와 사건 기준일(`D-Day 0`)의 종가를 `100`으로 맞춘 뒤,
시간 경과에 따른 상대 변화를 시각화합니다.

핵심 포인트:

- 서로 다른 시기/종목을 동일 기준(정규화 100)으로 비교 가능
- Plotly 인터랙티브 차트(hover 수치 확인)
- Streamlit 사이드바로 가설을 즉시 전환

---

## 기술 스택

- Python 3.10+
- Streamlit
- yfinance
- pandas
- plotly

---

## 폴더/파일 구조

```text
python_project/
├── app.py           # 앱 진입점 (레이아웃/사이드바/렌더러 라우팅)
├── config.py        # 색상/페이지 설정 등 상수
├── hypotheses.py    # 분석 가설 데이터 정의
├── data.py          # Yahoo Finance 데이터 조회 + 정규화 전처리
├── charts.py        # Plotly Figure 생성
├── renderers.py     # 가설별 화면 렌더링
├── ui.py            # 테마 CSS/공통 UI 유틸
└── requirements.txt # 의존성 목록
```

---

## 로컬 실행 방법

### 1) 저장소(프로젝트) 위치로 이동

```bash
cd /Users/kimbeomsoo/Desktop/KOSTA/python_project
```

### 2) 가상환경 생성 및 활성화 (권장)

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3) 의존성 설치

```bash
pip install -r requirements.txt
```

### 4) 앱 실행

```bash
streamlit run app.py
```

실행 후 브라우저에서 자동으로 앱이 열립니다.

---

## 배포 방법

## 1) Streamlit Community Cloud (추천)

이 프로젝트는 Python 실행이 필요한 Streamlit 앱이라, 정적 호스팅보다 Streamlit Cloud가 가장 간단합니다.

1. GitHub 저장소에 코드 푸시
2. [Streamlit Community Cloud](https://share.streamlit.io) 로그인
3. 배포할 저장소/브랜치 선택
4. Main file path를 `app.py`로 지정
5. Deploy

배포 완료 후 공유 가능한 URL이 생성됩니다.

## 2) GitHub Pages 가능 여부

`GitHub Pages`는 정적 파일(HTML/CSS/JS) 중심 호스팅입니다.  
현재 프로젝트는 Streamlit/Python 런타임이 필요하므로 **직접 배포 대상에 적합하지 않습니다**.

---

## 가설/분석 커스터마이징

- 가설 데이터 추가/수정: `hypotheses.py`
- 가설별 렌더링 로직 수정: `renderers.py`
- 데이터 수집/전처리 규칙 수정: `data.py`
- 차트 스타일/형태 수정: `charts.py`, `ui.py`

새 가설을 추가할 때 기본 흐름:

1. `hypotheses.py`에 새 항목 추가 (`type` 포함)
2. `renderers.py`에 해당 `type` 렌더러 함수 추가
3. `app.py`의 `RENDERERS` 매핑에 등록

---

## 문제 해결 (Troubleshooting)

- `ModuleNotFoundError`: `pip install -r requirements.txt` 재실행
- Yahoo Finance 데이터가 비어 있음: 티커 심볼/조회 기간 확인
- 차트가 안 보임: `streamlit run app.py` 재실행 후 콘솔 에러 확인

---

## 라이선스

학습 및 개인 프로젝트 용도로 작성된 예제입니다.  
필요 시 팀 정책에 맞게 라이선스 항목을 추가하세요.

