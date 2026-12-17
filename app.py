"""화면 담당: Streamlit으로 수학 인강 추천 봇 화면을 그린다."""

import streamlit as st

import backend
import claude_ai

st.set_page_config(page_title="수학 인강 추천 봇", page_icon="📐")

# 대화 기록은 세션 상태에 보관한다
if "history" not in st.session_state:
    st.session_state.history = []
history = st.session_state.history

st.title("📐 수학 인강 추천 봇")
st.caption(
    "2028 수능 수학(대수·미적분Ⅰ·확률과 통계) 기준. 지금 등급, 목표, 쓰는 패스를 적으면 Claude가 읽고 강의를 골라 드려요. "
    "강의 정보는 나무위키·사이트 공지 참고, 난이도는 추정치예요."
)


def describe(cond: dict) -> str:
    """분석한 조건을 한 줄로 보여 준다."""
    parts = []
    if cond["current_grade"]:
        parts.append(f"현재 {cond['current_grade']}등급")
    if cond["target_grade"]:
        parts.append(f"목표 {cond['target_grade']}등급")
    if cond["no_base"]:
        parts.append("노베이스")
    if cond.get("senior"):
        parts.append("현역")
    stage = cond["stage"] or "자동"
    parts.append(f"{stage}만 추천" if cond.get("stage_only") else f"단계 {stage}")
    parts.append(cond["platform"] or "패스 상관없음")
    if cond["teacher"]:
        parts.append(f"{cond['teacher']} 선호")
    if cond["focus_prob"]:
        parts.append("확통 보강")
    return f"**[{cond['source']} 분석]** " + " · ".join(parts)


def show_answer(cond: dict, lectures: list) -> None:
    """분석 결과, 조언, 추천 강의 3개를 보여 준다."""
    st.markdown(describe(cond))
    if cond.get("note"):
        st.caption(cond["note"])
    if cond.get("advice"):
        st.write(cond["advice"])
    for rank, lec in enumerate(lectures, start=1):
        info = backend.TEACHERS[lec["teacher"]]
        st.markdown(
            f"**{rank}위 {lec['teacher']} 「{lec['title']}」** ({lec['platform']} · {lec['stage']} · 점수 {lec['score']:g})  \n"
            f"추천 이유: {', '.join(lec['reasons'])}  \n"
            f"커리큘럼: {backend.curriculum(lec['teacher'])}  \n"
            f"💡 {info['note']}"
        )
    st.caption("개념부터 기출까지는 한 강사로 가고, N제부터 섞는 편이 좋아요. 후보 강사의 같은 단원 맛보기 강의를 비교해 보세요.")


# 사이드바: 강사별 추천 횟수 차트, CSV 다운로드, 기록 지우기
with st.sidebar:
    st.subheader("📊 강사별 추천 횟수")
    st.bar_chart(backend.count_by_teacher(history))

    st.download_button(
        "⬇️ 추천 기록 CSV 다운로드",
        data=backend.to_csv_bytes(history),
        file_name="recommend_history.csv",
        mime="text/csv",
        disabled=not history,
    )
    if st.button("🗑️ 대화 기록 지우기", disabled=not history):
        history.clear()
        st.rerun()

# AI 응답 영역: 높이를 고정한 상자 안에 대화를 반복해서 그린다
with st.container(height=520):
    if not history:
        st.info(
            "예: 3등급인데 4점 문제에서 자꾸 막혀요 / 대성 패스 있고 2등급에서 1등급 가고 싶어요\n\n"
            "콕 집어 요청하기: 3등급 N제 추천 / 2등급 실전 모의고사 추천 / 5등급 개념 인강 추천 / 4등급 기출문제 분석 강의"
        )
    for item in history:
        with st.chat_message("user"):
            st.write(item["질문"])
        with st.chat_message("assistant"):
            show_answer(item["cond"], item["lectures"])

# 입력창: 화면 아래에 고정된다
if question := st.chat_input("지금 등급, 목표, 고민을 적어 주세요"):
    with st.spinner("분석 중..."):
        cond = claude_ai.ask(question)
    lectures = backend.recommend(cond)
    backend.add_record(history, question, cond, lectures)
    st.rerun()
