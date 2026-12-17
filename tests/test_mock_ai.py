"""추천 알고리즘과 키워드 분석, Claude 응답 변환을 확인한다 (실제 API는 부르지 않는다)."""

import sys
from pathlib import Path

# 프로젝트 폴더를 import 경로에 추가한다
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import backend  # noqa: E402
import claude_ai  # noqa: E402
import mock_ai  # noqa: E402


def titles(lectures):
    return [f"{l['teacher']} {l['title']}" for l in lectures]


def test_예시1_노베_메가():
    cond = mock_ai.ask("수학 6등급 노베인데 메가스터디로 시작하고 싶어요")
    assert cond["current_grade"] == 6 and cond["no_base"] and cond["platform"] == "메가스터디"
    assert titles(backend.recommend(cond)) == ["김성은 시불개", "현우진 노베", "김기현 파운데이션"]


def test_예시2_3등급_4점에서_막힘():
    cond = mock_ai.ask("3등급인데 4점 문제에서 자꾸 막혀요")
    assert cond["current_grade"] == 3 and cond["target_grade"] is None
    assert titles(backend.recommend(cond))[0] == "김기현 아이디어"


def test_예시3_대성_N제():
    cond = mock_ai.ask("대성 패스 있고 2등급에서 1등급 가고 싶어요 N제 추천해줘")
    assert (cond["current_grade"], cond["target_grade"]) == (2, 1)
    assert cond["platform"] == "대성마이맥" and cond["stage"] == "N제"
    lectures = backend.recommend(cond)
    assert all(l["platform"] == "대성마이맥" and l["stage"] == "N제" for l in lectures)
    assert titles(lectures)[0] == "한석원 4의 규칙 시즌1"


def test_추천_강사는_겹치지_않음():
    lectures = backend.recommend(mock_ai.ask("2등급이에요"))
    assert len({l["teacher"] for l in lectures}) == 3
    assert set(titles(lectures)[:2]) == {"현우진 뉴런", "한석원 알파테크닉"}


def test_원하는_강사와_확통():
    lectures = backend.recommend(mock_ai.ask("김성은 쌤으로 확통 보강하고 싶어요"))
    assert titles(lectures)[0] == "김성은 확통 전용 N제"


def test_목표_등급_파악():
    assert mock_ai.find_grades("1등급 목표로 공부 중이에요") == (None, 1)
    assert mock_ai.find_grades("목표는 2등급, 지금 4등급") == (4, 2)


def test_Claude_응답_변환():
    data = {"current_grade": 0, "target_grade": 1, "stage": "모름", "platform": "상관없음",
            "teacher": "", "no_base": False, "focus_prob": False, "advice": "화이팅!"}
    cond = claude_ai.to_condition(data)
    assert cond["current_grade"] is None and cond["target_grade"] == 1
    assert cond["stage"] is None and cond["platform"] is None and cond["teacher"] is None
    assert cond["source"] == "Claude"


def test_Claude가_안되면_키워드로_대체(monkeypatch):
    def fail(question):
        raise TypeError("no credentials")
    monkeypatch.setattr(claude_ai, "call_claude", fail)
    cond = claude_ai.ask("3등급인데 기출 하고 싶어요")
    assert cond["source"] == "키워드" and cond["stage"] == "기출"
    assert "키워드 분석" in cond["note"]


def test_기록과_CSV():
    history = []
    for q in ["수학 6등급 노베인데 메가스터디로 시작하고 싶어요", "3등급인데 4점 문제에서 자꾸 막혀요"]:
        cond = mock_ai.ask(q)
        backend.add_record(history, q, cond, backend.recommend(cond))
    assert len(history) == 2
    assert backend.count_by_teacher(history)["김기현"] == 2
    assert list(backend.to_dataframe(history).columns) == backend.CSV_COLUMNS


# ---- 키워드 분석(mock) 확장 ----

import pytest  # noqa: E402


@pytest.mark.parametrize(
    "question, current, target",
    [
        ("삼등급인데 이등급 가고 싶어요", 3, 2),           # 한글 숫자
        ("6월 모의평가에서 3등급 나왔어요", 3, None),       # '에서' 앞에 현재 등급이 없으면 현재 등급
        ("4등급→2등급 만들고 싶어요", 4, 2),                # 화살표
        ("1등급 되고 싶어요", None, 1),                     # '되고'
    ],
)
def test_등급_표현_확장(question, current, target):
    cond = mock_ai.ask(question)
    assert (cond["current_grade"], cond["target_grade"]) == (current, target)


@pytest.mark.parametrize(
    "question, stage",
    [
        ("3등급인데 4점 문제에서 자꾸 막혀요", "개념"),
        ("준킬러 연습하고 싶어요", "N제"),
        ("수능 직전에 뭐 들을까요", "실전"),
        ("모고 추천해줘", "실전"),                 # 은어 '모고' → '모의고사 추천'
        ("6월 모의평가 3등급이에요", None),        # 성적 얘기는 단계가 아님
        ("평가원 문제 분석하고 싶어요", "기출"),
        ("공식이 안 외워져요", "개념"),
    ],
)
def test_단계_표현_확장(question, stage):
    assert mock_ai.ask(question)["stage"] == stage


def test_노베_표현_확장():
    assert mock_ai.ask("수학을 하나도 모르겠어요")["no_base"]
    assert mock_ai.ask("경우의 수가 약해요")["focus_prob"]


def test_조언_문장():
    assert "기초 강의를 끝까지" in mock_ai.ask("노베인데 뭐부터 들어요?")["advice"]
    assert "충분히 노려볼 만해요" in mock_ai.ask("3등급에서 2등급 가고 싶어요")["advice"]
    assert "4등급을 올려야" in mock_ai.ask("6등급인데 2등급 목표예요")["advice"]
    assert "기출을 먼저" in mock_ai.ask("5등급인데 N제 추천해줘")["advice"]
    assert "등급을 알려 주시면" in mock_ai.ask("수학 인강 추천해줘")["advice"]
    assert "적용하는 연습" in mock_ai.ask("3등급인데 4점 문제에서 자꾸 막혀요")["advice"]
    # 조언은 최대 2문장(팁 2개)
    advice = mock_ai.ask("노베인데 6등급에서 2등급 가고 싶고 확통도 약해요")["advice"]
    assert advice.count("요.") <= 3


# ---- 현역 반영 ----

def test_현역_파악():
    assert mock_ai.ask("현역인데 3등급이에요")["senior"]
    assert mock_ai.ask("고3이고 4등급이에요")["senior"]
    assert not mock_ai.ask("재수생인데 3등급이에요")["senior"]


def test_현역이면_개념_기출_가산점():
    plain = backend.recommend(mock_ai.ask("1등급이에요"))
    senior = backend.recommend(mock_ai.ask("현역인데 1등급이에요"))
    assert titles(plain)[2] == "한석원 4의 규칙 시즌2"
    assert titles(senior)[2] == "한석원 알파테크닉"
    assert "현역: 개념·기출 우선" in senior[2]["reasons"]


def test_원하는_단계가_현역_가산점보다_우선():
    lectures = backend.recommend(mock_ai.ask("현역인데 2등급이고 N제 추천해줘"))
    assert all(l["stage"] == "N제" for l in lectures)


def test_현역_조언과_Claude_변환():
    assert "내신과 병행" in mock_ai.ask("현역인데 3등급이에요")["advice"]
    data = {"current_grade": 3, "target_grade": 0, "stage": "모름", "platform": "상관없음",
            "teacher": "", "no_base": False, "focus_prob": False, "senior": True, "advice": ""}
    assert claude_ai.to_condition(data)["senior"]


# ---- 종류를 콕 집은 요청: N제·실전 모의고사·개념 인강·기출문제 분석 ----

@pytest.mark.parametrize(
    "question, stage, allowed",
    [
        ("6등급인데 N제 추천해줘", "N제", {"N제"}),
        ("2등급 실전 모의고사 추천", "실전", {"실전"}),
        ("실모 추천해줘", "실전", {"실전"}),                  # 은어
        ("5등급 개념 인강 추천", "개념", {"기초", "개념"}),    # 은어 '인강', 기초 포함
        ("4등급 기출문제 분석 강의", "기출", {"기출"}),
        ("기출 분석 추천해줘", "기출", {"기출"}),
    ],
)
def test_콕_집은_요청은_그_종류만(question, stage, allowed):
    cond = mock_ai.ask(question)
    assert cond["stage"] == stage and cond["stage_only"]
    lectures = backend.recommend(cond)
    assert len(lectures) == 3
    assert {l["stage"] for l in lectures} <= allowed


def test_요청_전후_비교():
    # 그냥 'N제' 단어만 있을 때는 가산점만 → 6등급이면 기초 강의가 1위
    assert not mock_ai.ask("6등급인데 N제도 들어야 하나요")["stage_only"]
    # 콕 집어 요청하면 N제만
    assert titles(backend.recommend(mock_ai.ask("6등급인데 N제 추천해줘")))[0] == "김성은 확통 전용 N제"


def test_맞는_강의가_없으면_조건을_풀어줌():
    cond = {"current_grade": 3, "target_grade": None, "stage": "N제", "stage_only": True,
            "platform": "없는 사이트", "teacher": None, "no_base": False, "focus_prob": False}
    # 패스 조건 때문에 후보가 0개여도 오류 없이 빈 목록
    assert backend.recommend(cond) == []
    cond["platform"] = "대성마이맥"
    assert all(l["stage"] == "N제" for l in backend.recommend(cond))


def test_Claude_stage_only_변환():
    data = {"current_grade": 3, "target_grade": 0, "stage": "N제", "stage_only": True,
            "platform": "상관없음", "teacher": "", "no_base": False, "focus_prob": False,
            "senior": False, "advice": ""}
    assert claude_ai.to_condition(data)["stage_only"]
    data["stage"] = "모름"
    assert not claude_ai.to_condition(data)["stage_only"]
