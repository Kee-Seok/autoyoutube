# AutoYouTube Daily Economy Shorts

매일 신뢰도 높은 경제 뉴스와 주요 국내외 주식 데이터를 모아, 1분 한국어 쇼츠 대본을 만들고, 음성 합성, 자막, 세로형 영상 편집, 유튜브 업로드까지 자동화하는 파이프라인입니다.

## 무엇을 자동화하나요

1. Reuters, CNBC, 연합뉴스 RSS에서 최근 경제 뉴스를 수집합니다.
2. `yfinance`로 주요 국내외 지수와 관심 종목의 최근 종가 변동을 확인합니다.
3. OpenAI로 1분 분량 한국어 경제 브리핑 대본과 장면별 영상 키워드를 생성합니다.
4. `edge-tts`로 한국어 음성을 만들고 자동으로 SRT 자막을 생성합니다.
5. Pexels 영상이 있으면 장면별 B-roll을 붙이고, 없으면 자동 카드형 슬라이드를 만들어 세로형 쇼츠 영상을 렌더링합니다.
6. YouTube Data API로 자동 업로드합니다.

## 폴더 구조

```text
config/
  news_feeds.json
  watchlists.json
scripts/
  register_daily_task.ps1
  run_daily.ps1
src/autoyoutube/
  services/
  cli.py
  pipeline.py
```

## 준비물

- Python 3.11+
- `.env` 파일
- OpenAI API 키
- YouTube OAuth 클라이언트 시크릿 JSON
- 선택 사항: Pexels API 키

## 설치

```powershell
cd C:\Users\tlsrl_5m\Desktop\autoyoutube
Copy-Item .env.example .env
C:\Users\tlsrl_5m\AppData\Local\Programs\Python\Python312\python.exe -m pip install -r requirements.txt
```

## 환경변수

핵심 항목만 설명하면 아래와 같습니다.

- `OPENAI_API_KEY`: 대본 생성용
- `OPENAI_MODEL`: 기본값은 `gpt-4o-mini`
- `PEXELS_API_KEY`: 장면용 실사 영상 다운로드에 사용, 없으면 자동 슬라이드 사용
- `YOUTUBE_CLIENT_SECRETS`: Google Cloud에서 발급한 OAuth 클라이언트 JSON 경로
- `YOUTUBE_TOKEN_FILE`: 최초 인증 뒤 토큰 저장 위치
- `YOUTUBE_PRIVACY_STATUS`: `private`, `unlisted`, `public`
- `VOICE_NAME`: Edge TTS 음성. 기본값 `ko-KR-SunHiNeural`
- `BGM_PATH`: 배경음악 파일 경로. 비워두면 나레이션만 사용

## 사용법

YouTube 최초 인증:

```powershell
$env:PYTHONPATH="C:\Users\tlsrl_5m\Desktop\autoyoutube\src"
C:\Users\tlsrl_5m\AppData\Local\Programs\Python\Python312\python.exe -m autoyoutube auth-youtube
```

한 번 실행해서 영상 생성:

```powershell
$env:PYTHONPATH="C:\Users\tlsrl_5m\Desktop\autoyoutube\src"
C:\Users\tlsrl_5m\AppData\Local\Programs\Python\Python312\python.exe -m autoyoutube run
```

생성과 동시에 업로드:

```powershell
$env:PYTHONPATH="C:\Users\tlsrl_5m\Desktop\autoyoutube\src"
C:\Users\tlsrl_5m\AppData\Local\Programs\Python\Python312\python.exe -m autoyoutube run --upload
```

## 자동 업로드 예약

Windows 작업 스케줄러 등록:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\register_daily_task.ps1 -Time "08:00"
```

기본적으로 매일 오전 8시에 `scripts/run_daily.ps1`가 실행되어 쇼츠를 만들고 업로드합니다.

## 출력물

각 실행은 `output/run_YYYYMMDD_HHMMSS/` 폴더를 만듭니다.

- `script.json`: 생성된 대본과 장면 계획
- `metadata.json`: 제목, 설명, 태그
- `narration.mp3`: 음성
- `subtitles.srt`: 자막
- `shorts_final.mp4`: 최종 쇼츠
- `manifest.json`: 전체 산출물 경로와 업로드 URL

## 커스터마이징 포인트

- 뉴스 소스 변경: `config/news_feeds.json`
- 관심 종목 변경: `config/watchlists.json`
- 업로드 공개 범위: `.env`의 `YOUTUBE_PRIVACY_STATUS`
- 음성 변경: `.env`의 `VOICE_NAME`

## 주의사항

- YouTube 업로드는 Google Cloud Console에서 YouTube Data API v3를 켜고 OAuth 클라이언트를 만들어야 동작합니다.
- 국내 종목은 `yfinance` 심볼 기준으로 조회합니다. 필요하면 `config/watchlists.json`에서 심볼을 교체하세요.
- RSS 또는 기사 본문 추출이 막히는 매체가 있으면 해당 뉴스는 제목/요약 기준으로만 사용됩니다.
- 이 파이프라인은 정보 제공용 콘텐츠를 만들도록 설계되어 있으며 투자 권유 목적이 아닙니다.
