"""데이터 처리 담당: 수학 강의 목록, 추천 점수 계산, 대화 기록, CSV 변환.

강의 정보는 2028 수능(대수·미적분Ⅰ·확률과 통계 공통) 기준으로 정리한 자료를 옮긴 것이다.
순위·커리큘럼은 나무위키와 각 사이트 공지를 참고했고, 난이도(1~5)는 그 자료를 바탕으로 한 추정치다.
"""

import pandas as pd

STAGES = ["기초", "개념", "기출", "N제", "실전"]

# 강사 정보: 소속, 맞는 학생, 특징·주의
TEACHERS = {
    "현우진": {"platform": "메가스터디", "fit": "최상위권까지 갈 학생",
              "note": "시발점에서 뉴런이 벅차면 수분감 STEP 1로 3점~쉬운 4점을 먼저 푸세요."},
    "김기현": {"platform": "메가스터디", "fit": "4점에서 막히는 학생",
              "note": "공식보다 문제를 보고 무엇을 떠올릴지 훈련합니다."},
    "김성은": {"platform": "메가스터디", "fit": "노베이스, 확통 보강",
              "note": "1등급이 목표라면 무기백 뒤에 다른 강사의 고난도 N제를 더하는 편이 안전합니다."},
    "엄소연": {"platform": "메가스터디", "fit": "풀이 기준을 하나로 잡고 싶은 학생",
              "note": "3점과 4점을 같은 방법으로 풉니다. .ZERO100 이후는 세부 정보가 아직 적습니다."},
    "이미지": {"platform": "대성마이맥", "fit": "쉬운 시작과 촘촘한 단계",
              "note": "미친개념 수2, N티켓 시즌2, 하루4점10개는 어렵다는 후기가 많습니다."},
    "김범준": {"platform": "대성마이맥", "fit": "고난도를 뚫으려는 상위권",
              "note": "업로드 지연·폐강 비판이 있으니 결제 전에 완강 일정을 확인하세요."},
    "한석원": {"platform": "대성마이맥", "fit": "정석 풀이를 원하는 학생",
              "note": "커리큘럼은 이전 연도 기준이며 2028 구성은 확인되지 않았습니다."},
}

# 강의 목록: (강사, 강의명, 단계, 난이도 1~5, 확통 전용 여부)
# 같은 강사 안에서는 듣는 순서대로 적는다
_LECTURES = [
    ("현우진", "노베", "기초", 1.0, False),
    ("현우진", "시발점", "개념", 2.0, False),
    ("현우진", "수분감", "기출", 2.5, False),
    ("현우진", "뉴런", "개념", 4.0, False),
    ("현우진", "드릴제로", "N제", 3.5, False),
    ("현우진", "드릴", "N제", 4.5, False),
    ("현우진", "킬링캠프", "실전", 5.0, False),
    ("김기현", "파운데이션", "기초", 1.5, False),
    ("김기현", "킥오프", "개념", 2.0, False),
    ("김기현", "기출생각집 2·3점", "기출", 2.0, False),
    ("김기현", "아이디어", "개념", 3.0, False),
    ("김기현", "기출생각집 4점", "기출", 3.5, False),
    ("김기현", "싱글커넥션", "N제", 3.0, False),
    ("김기현", "커넥션", "N제", 3.5, False),
    ("김기현", "더블커넥션", "N제", 4.0, False),
    ("김기현", "컬렉션", "실전", 4.0, False),
    ("김기현", "파이널", "실전", 4.0, False),
    ("김성은", "시불개", "기초", 1.0, False),
    ("김성은", "무불개", "개념", 1.5, False),
    ("김성은", "시기백", "기출", 2.0, False),
    ("김성은", "무기백", "기출", 3.0, False),
    ("김성은", "확통 전용 N제", "N제", 2.5, True),
    ("엄소연", "MONO", "기초", 2.0, False),
    ("엄소연", "TRI", "개념", 2.5, False),
    ("엄소연", ".ZERO100", "기출", 3.0, False),
    ("엄소연", "HEXA", "N제", 4.0, False),
    ("엄소연", "DECA", "실전", 4.5, False),
    ("이미지", "세젤쉬", "기초", 1.0, False),
    ("이미지", "미친개념", "개념", 2.0, False),
    ("이미지", "미친기분", "기출", 2.5, False),
    ("이미지", "N티켓", "N제", 3.5, False),
    ("이미지", "하루4점10개", "N제", 4.0, False),
    ("이미지", "파이널", "실전", 4.0, False),
    ("김범준", "Starting Block", "개념", 3.5, False),
    ("김범준", "KICE Anatomy", "기출", 4.0, False),
    ("김범준", "The Hurdling", "N제", 5.0, False),
    ("김범준", "모의고사", "실전", 5.0, False),
    ("한석원", "생각의 질서", "개념", 3.0, False),
    ("한석원", "알파테크닉", "개념", 4.0, False),
    ("한석원", "4의 규칙 시즌1", "N제", 4.0, False),
    ("한석원", "4의 규칙 시즌2", "N제", 5.0, False),
    ("한석원", "화룡점정", "실전", 5.0, False),
    ("한석원", "모의고사", "실전", 5.0, False),
]


def build_catalog() -> list:
    """강의 목록을 딕셔너리 리스트로 만든다. order는 그 강사 커리큘럼에서 몇 번째인지다."""
    catalog, orders = [], {}
    for teacher, title, stage, difficulty, prob_only in _LECTURES:
        orders[teacher] = orders.get(teacher, 0) + 1
        catalog.append({
            "teacher": teacher,
            "platform": TEACHERS[teacher]["platform"],
            "title": title,
            "stage": stage,
            "difficulty": difficulty,
            "prob_only": prob_only,
            "order": orders[teacher],
        })
    return catalog


CATALOG = build_catalog()

# 자료에 나온 등급별 추천 강의 (점수 가산용)
GRADE_PICKS = {
    "1": {("현우진", "드릴"), ("김범준", "The Hurdling")},
    "2": {("현우진", "뉴런"), ("한석원", "알파테크닉")},
    "3~4": {("김기현", "아이디어"), ("엄소연", "TRI")},
    "5이하": {("김성은", "시불개"), ("이미지", "세젤쉬")},
}


def grade_band(grade):
    """등급을 추천 구간 이름으로 바꾼다 (모르면 None)."""
    if not grade:
        return None
    if grade == 1:
        return "1"
    if grade == 2:
        return "2"
    return "3~4" if grade <= 4 else "5이하"


def target_difficulty(cond: dict) -> float:
    """학생에게 맞는 난이도(1~5)를 정한다: 노베 → 현재 등급 → 목표 등급(한 단계 쉽게) → 중간값."""
    if cond.get("no_base"):
        return 1.0
    table = {1: 4.75, 2: 4.0, 3: 3.0, 4: 2.5}
    if cond.get("current_grade"):
        return table.get(cond["current_grade"], 1.0)
    if cond.get("target_grade"):
        return table.get(min(cond["target_grade"] + 1, 9), 1.0)
    return 2.5


def score_lecture(lecture: dict, cond: dict, target: float) -> tuple:
    """추천 점수와 이유를 계산한다.

    - 난이도 적합도: 10 - 3 × |강의 난이도 - 맞는 난이도|
    - 원하는 단계(기초·개념·기출·N제·실전)와 같으면 +5
    - 자료의 등급별 추천 강의면 +2
    - 원하는 강사면 +5, 확통 보강을 원하면 확통 전용 강의 +3
    - 현역(고3)이면 개념·기출 강의 +2
    """
    gap = abs(lecture["difficulty"] - target)
    score = 10 - 3 * gap
    reasons = [f"난이도 {lecture['difficulty']:g} (맞는 난이도 {target:g})"]

    if cond.get("stage") and lecture["stage"] == cond["stage"]:
        score += 5
        reasons.append(f"원하는 단계({cond['stage']})")
    band = grade_band(cond.get("current_grade"))
    if band and (lecture["teacher"], lecture["title"]) in GRADE_PICKS[band]:
        score += 2
        reasons.append(f"{band}등급 추천 강의")
    if cond.get("teacher") and lecture["teacher"] == cond["teacher"]:
        score += 5
        reasons.append("원하는 강사")
    if cond.get("focus_prob") and lecture["prob_only"]:
        score += 3
        reasons.append("확통 보강")
    # 현역(고3)은 내신과 병행해 시간이 부족하니 개념·기출을 먼저 권한다
    if cond.get("senior") and lecture["stage"] in ("개념", "기출"):
        score += 2
        reasons.append("현역: 개념·기출 우선")
    return round(score, 2), reasons


def recommend(cond: dict, top_n: int = 3) -> list:
    """조건에 맞는 강의를 점수 순으로 고른다.

    - 패스(메가스터디·대성마이맥)를 정했으면 그 사이트 강의만 본다
    - 특정 종류(N제·실전 모의고사·개념 강의·기출 분석)를 콕 집어 요청하면 그 단계 강의만 본다
    - 비교해 볼 수 있도록 강사가 겹치지 않게 top_n개를 고른다
    - 점수가 같으면 커리큘럼 앞쪽 강의를 먼저 둔다
    """
    target = target_difficulty(cond)
    candidates = [l for l in CATALOG
                  if not cond.get("platform") or l["platform"] == cond["platform"]]

    # N제·실전 모의고사·개념 강의·기출 분석을 콕 집어 요청하면 그 단계 강의만 본다
    # (개념 강의 요청에는 기초 강의도 포함한다)
    if cond.get("stage_only") and cond.get("stage"):
        allowed = ("기초", "개념") if cond["stage"] == "개념" else (cond["stage"],)
        only = [l for l in candidates if l["stage"] in allowed]
        candidates = only or candidates  # 맞는 강의가 없으면 조건을 풀어 준다

    scored = []
    for lecture in candidates:
        score, reasons = score_lecture(lecture, cond, target)
        scored.append({**lecture, "score": score, "reasons": reasons})
    scored.sort(key=lambda r: (-r["score"], r["order"]))

    picked, used = [], set()
    for lecture in scored:
        if lecture["teacher"] in used:
            continue
        picked.append(lecture)
        used.add(lecture["teacher"])
        if len(picked) == top_n:
            break
    return picked


def curriculum(teacher: str) -> str:
    """강사의 커리큘럼 순서를 '시발점 → 뉴런 → ...' 형태로 돌려준다."""
    return " → ".join(l["title"] for l in CATALOG if l["teacher"] == teacher)


def add_record(history: list, question: str, cond: dict, lectures: list) -> None:
    """대화 기록에 질문, 분석 결과, 추천 강의를 추가한다."""
    history.append({
        "질문": question,
        "현재 등급": cond.get("current_grade") or "",
        "목표 등급": cond.get("target_grade") or "",
        "단계": cond.get("stage") or "",
        "패스": cond.get("platform") or "",
        "추천 강의": " / ".join(f"{l['teacher']} {l['title']}" for l in lectures),
        "분석": cond.get("source", ""),
        "cond": cond,          # 화면 표시용 (CSV에는 넣지 않는다)
        "lectures": lectures,  # 화면 표시용
    })


CSV_COLUMNS = ["질문", "현재 등급", "목표 등급", "단계", "패스", "추천 강의", "분석"]


def to_dataframe(history: list) -> pd.DataFrame:
    """대화 기록을 표로 바꾼다 (화면 표시용 열은 뺀다)."""
    return pd.DataFrame([{k: h[k] for k in CSV_COLUMNS} for h in history], columns=CSV_COLUMNS)


def count_by_teacher(history: list) -> pd.Series:
    """사이드바 차트용: 강사별 추천 횟수."""
    counts = pd.Series(0, index=list(TEACHERS))
    for h in history:
        for l in h["lectures"]:
            counts[l["teacher"]] += 1
    return counts


def to_csv_bytes(history: list) -> bytes:
    """엑셀에서 한글이 깨지지 않도록 utf-8-sig로 CSV를 만든다."""
    return to_dataframe(history).to_csv(index=False).encode("utf-8-sig")
