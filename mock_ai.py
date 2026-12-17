"""키워드 분석: Claude를 쓸 수 없을 때 학생의 문장에서 추천 조건과 조언을 만든다 (외부 API 호출 없음)."""

import re

import slang
from backend import TEACHERS

# 아래 키워드 표는 은어를 표준어로 바꾼 뒤의 문장에 맞춘다 (slang.py 참고)
# 단계 키워드: 위에서부터 먼저 맞는 것을 고른다
STAGE_KEYWORDS = [
    # "6월 모의평가 3등급"처럼 성적을 말할 때는 단계로 보지 않도록 '모의고사'만으로는 잡지 않는다
    ("실전", ["파이널", "실전", "수능 직전", "막판", "모의고사 추천", "모의고사 풀", "모의고사 강의"]),
    ("N제", ["N제", "문제집", "고난도", "준킬러", "킬러", "4점 연습", "문제 많이"]),
    ("기출", ["기출", "평가원 문제"]),
    ("기초", ["기초", "처음", "입문", "수학 포기자"]),  # "기초 없음"(노베)도 여기서 잡힌다
    ("개념", ["개념", "공식", "원리", "막혀", "막히", "안 풀려", "못 풀"]),
]
# 특정 종류의 강의를 콕 집어 요청하는 말 → 그 단계 강의만 추천한다
# (은어 변환 뒤 기준: '실모'→'실전 모의고사', '모고'→'모의고사', '인강'→'인터넷 강의')
REQUEST_KEYWORDS = [
    ("실전", ["실전 모의고사", "모의고사 추천", "모의고사 강의", "파이널 추천"]),
    ("N제", ["N제 추천", "N제 뭐", "N제 골라", "문제집 추천"]),
    ("기출", ["기출문제 분석", "기출 분석", "기출 강의", "기출 추천", "기출문제 추천"]),
    ("개념", ["개념 인터넷 강의", "개념 강의", "개념강", "개념 추천"]),
]
PLATFORM_KEYWORDS = {
    "메가스터디": ["메가", "메가스터디"],
    "대성마이맥": ["대성", "마이맥"],
}
NO_BASE_KEYWORDS = ["기초 없음", "수학 포기자", "처음부터", "하나도 모르", "아무것도 모르", "기본도 몰"]
PROB_KEYWORDS = ["확률과 통계", "확률", "통계", "경우의 수"]
# 현역: 은어 '현역'은 slang.py에서 '고3 수험생'으로 바뀐다
SENIOR_KEYWORDS = ["고3", "고삼"]
# 등급 바로 뒤에 오면 '목표 등급'으로 보는 말
TARGET_SUFFIXES = ("목표", "까지", "가", "받", "올리", "찍", "만들", "되", "따", "이 목표")
# 한글로 쓴 등급 숫자 ("삼등급")
KOREAN_NUMBERS = {"일": 1, "이": 2, "삼": 3, "사": 4, "오": 5, "육": 6, "칠": 7, "팔": 8, "구": 9}
_GRADE_PATTERN = re.compile(r"([1-9]|[일이삼사오육칠팔구])\s*등급")


def find_grades(text: str) -> tuple:
    """현재 등급과 목표 등급을 찾는다.

    - '3등급인데', '삼등급이에요' → 현재 등급
    - '1등급 목표', '1등급 가고', '목표는 2등급' → 목표 등급
    - '2등급에서 1등급'처럼 현재 등급 뒤에 '에서'로 이어지면 뒤쪽이 목표 등급
    """
    current = target = None
    for m in _GRADE_PATTERN.finditer(text):
        raw = m.group(1)
        grade = int(raw) if raw.isdigit() else KOREAN_NUMBERS[raw]
        before = text[max(0, m.start() - 4):m.start()]
        after = text[m.end():m.end() + 4].lstrip()
        is_target = (
            "목표" in before
            or after.startswith(TARGET_SUFFIXES)
            or (current is not None and ("에서" in before or "→" in before))
        )
        if is_target:
            target = target or grade
        else:
            current = current or grade
    return current, target


def first_match(text: str, table) -> str | None:
    """(이름, 키워드 목록) 표에서 처음 맞는 이름을 돌려준다."""
    items = table.items() if isinstance(table, dict) else table
    for name, keywords in items:
        if any(kw in text for kw in keywords):
            return name
    return None


def make_advice(cond: dict) -> str:
    """분석한 조건에 맞는 조언을 최대 2문장 만든다 (Claude의 advice를 흉내 낸다)."""
    tips = []
    current, target = cond["current_grade"], cond["target_grade"]

    if cond["no_base"]:
        tips.append("기초가 없다면 진도를 서두르기보다 한 강사의 기초 강의를 끝까지 듣는 게 먼저예요.")
    if cond["senior"]:
        tips.append("현역이라면 내신과 병행해야 하니 개념·기출을 한 강사로 빠르게 끝내는 게 좋아요.")
    if current and target and target < current:
        gap = current - target
        if gap >= 3:
            tips.append(f"{gap}등급을 올려야 하니 개념부터 기출까지 한 강사 커리큘럼을 꾸준히 따라가 보세요.")
        else:
            tips.append(f"{current}등급에서 {target}등급은 충분히 노려볼 만해요. 약한 단원 위주로 기출을 반복해 보세요.")
    if cond["stage"] == "N제" and current and current >= 4:
        tips.append("4등급 아래라면 N제보다 기출을 먼저 끝내는 편이 효율적일 수 있어요.")
    elif cond["stage"] == "실전":
        tips.append("실전 단계에서는 시간을 재고 푸는 연습과 오답 정리가 가장 중요해요.")
    elif cond["stage"] == "기출":
        tips.append("기출은 한 번 풀고 끝내지 말고 2~3번 반복하며 풀이 과정을 정리해 보세요.")
    elif cond["stage"] == "개념" and cond.get("stuck"):
        tips.append("4점에서 막힌다면 개념을 문제에 적용하는 연습을 해 주는 강의가 잘 맞아요.")
    if cond["focus_prob"]:
        tips.append("확률과 통계는 범위가 짧아서 전용 강의로 빠르게 보강하기 좋아요.")
    if cond["teacher"]:
        tips.append(f"{cond['teacher']} 선생님 강의를 먼저 골랐어요. 같은 단원 맛보기 강의를 비교해 보세요.")
    if not current and not target and not cond["no_base"]:
        tips.append("지금 등급과 목표 등급을 알려 주시면 더 정확하게 추천해 드릴게요.")
    if not tips:
        tips.append("추천 강의의 맛보기 강의를 먼저 들어 보고 결정해 보세요.")
    return " ".join(tips[:2])


def preprocess(question: str) -> str:
    """분석 전에 은어·줄임말을 표준어로 바꾸고 앞뒤 공백을 지운다."""
    return slang.normalize(question).strip()


def ask(question: str) -> dict:
    """문장을 분석해 추천 조건과 조언을 돌려준다."""
    question = preprocess(question)
    current, target = find_grades(question)
    request = first_match(question, REQUEST_KEYWORDS)  # 콕 집은 요청이 있으면 그 단계만
    cond = {
        "current_grade": current,
        "target_grade": target,
        "stage": request or first_match(question, STAGE_KEYWORDS),
        "stage_only": request is not None,
        "platform": first_match(question, PLATFORM_KEYWORDS),
        "teacher": next((name for name in TEACHERS if name in question), None),
        "no_base": any(kw in question for kw in NO_BASE_KEYWORDS),
        "focus_prob": any(kw in question for kw in PROB_KEYWORDS),
        "stuck": any(kw in question for kw in ["막혀", "막히", "안 풀려", "못 풀"]),
        "senior": any(kw in question for kw in SENIOR_KEYWORDS),
        "source": "키워드",
    }
    cond["advice"] = make_advice(cond)
    return cond
