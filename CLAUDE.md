# 수학 인강 추천 봇 프로젝트 규칙

- Streamlit 앱이다. 실행: `streamlit run app.py`
- 파일 역할
  - `app.py`: 화면 (Streamlit UI만)
  - `backend.py`: 데이터 처리 (강사·강의 목록, 추천 점수 계산, 대화 기록, CSV)
  - `claude_ai.py`: AI 응답 (Claude API로 문장 분석, 실패하면 `mock_ai.ask()`로 대체)
  - `mock_ai.py`: 키워드 분석 (외부 API 호출 없음). `preprocess()`에서 은어를 표준어로 바꾼 뒤 분석
  - `slang.py`: 은어·줄임말 → 표준어 사전과 `normalize()`
  - `tests/test_mock_ai.py`, `tests/test_slang.py`: 테스트
- AI 응답은 항상 `claude_ai.ask()`를 호출한다. Claude 호출은 `claude_ai.py` 안에서만 한다.
- 모델: `claude-opus-5-5`. 인증: `ant auth login` 또는 `ANTHROPIC_API_KEY`
- 테스트에서는 실제 API를 부르지 않는다 (`call_claude`를 바꿔 끼워 확인).
- 대화 기록과 상태는 `st.session_state`에 저장한다.
- 요구사항은 `REQUIREMENTS.md`를 따른다.
- 테스트: `python -m pytest`
- 코드에는 한국어 주석을 단다.
