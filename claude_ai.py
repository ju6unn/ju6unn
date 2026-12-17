"""AI 응답 담당: Claude가 학생의 문장을 읽고 추천 조건과 한마디 조언을 만든다.

Claude를 쓸 수 없으면(인증 정보 없음, 네트워크 오류 등) mock_ai의 키워드 분석으로 대신한다.
인증: 터미널에서 `ant auth login` 또는 ANTHROPIC_API_KEY 환경 변수.
"""

import json

import anthropic

import mock_ai
from backend import STAGES, TEACHERS

MODEL = "claude-opus-5-5"

SYSTEM_PROMPT = f"""너는 2028 수능 수학 인강 상담 도우미다.
고등학생이 쓴 고민 문장을 읽고 추천 조건을 JSON으로 정리한다.
2028 수능부터 선택과목이 없어지고 모두 대수·미적분Ⅰ·확률과 통계를 본다.

- current_grade: 지금 수학 등급(1~9). 문장에 없으면 0.
- target_grade: 목표 등급(1~9). 문장에 없으면 0.
- stage: 지금 들어야 할 단계. {", ".join(STAGES)} 중 하나, 판단할 수 없으면 "모름".
  예) 4점에서 막힌다 → 개념(4점용 개념) / 기출을 끝냈다 → N제 / 수능 직전 → 실전
- stage_only: 학생이 특정 종류의 강의(N제, 실전 모의고사, 개념 강의, 기출 분석)를 콕 집어 요청하면 true.
  이때 stage는 그 종류(N제·실전·개념·기출)로 적는다. 고민만 말했으면 false.
- platform: 쓰는 패스. "메가스터디", "대성마이맥", "상관없음" 중 하나.
- teacher: 학생이 콕 집어 원하는 강사. {", ".join(TEACHERS)} 중 하나, 없으면 "".
- no_base: 노베이스(기초가 거의 없음)면 true.
- focus_prob: 확률과 통계를 따로 보강하고 싶어 하면 true.
- senior: 현역(고3 수험생)이면 true. N수생·재수생이거나 알 수 없으면 false.
- advice: 학생에게 건네는 1~2문장 조언. 친근한 존댓말. 특정 강의 이름은 넣지 않는다.
"""

SCHEMA = {
    "type": "object",
    "properties": {
        "current_grade": {"type": "integer"},
        "target_grade": {"type": "integer"},
        "stage": {"type": "string", "enum": STAGES + ["모름"]},
        "stage_only": {"type": "boolean"},
        "platform": {"type": "string", "enum": ["메가스터디", "대성마이맥", "상관없음"]},
        "teacher": {"type": "string", "enum": list(TEACHERS) + [""]},
        "no_base": {"type": "boolean"},
        "focus_prob": {"type": "boolean"},
        "senior": {"type": "boolean"},
        "advice": {"type": "string"},
    },
    "required": ["current_grade", "target_grade", "stage", "stage_only", "platform",
                 "teacher", "no_base", "focus_prob", "senior", "advice"],
    "additionalProperties": False,
}


def to_condition(data: dict) -> dict:
    """Claude가 준 JSON을 backend.recommend()가 쓰는 조건 형식으로 바꾼다."""
    def grade(value):
        return value if isinstance(value, int) and 1 <= value <= 9 else None

    return {
        "current_grade": grade(data.get("current_grade")),
        "target_grade": grade(data.get("target_grade")),
        "stage": data.get("stage") if data.get("stage") in STAGES else None,
        "stage_only": bool(data.get("stage_only")) and data.get("stage") in STAGES,
        "platform": data.get("platform") if data.get("platform") != "상관없음" else None,
        "teacher": data.get("teacher") or None,
        "no_base": bool(data.get("no_base")),
        "focus_prob": bool(data.get("focus_prob")),
        "senior": bool(data.get("senior")),
        "advice": data.get("advice", ""),
        "source": "Claude",
    }


def call_claude(question: str) -> dict:
    """Claude에게 문장 분석을 요청하고 JSON 결과를 돌려준다."""
    client = anthropic.Anthropic()
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": question}],
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        # 안전 필터가 거절하면 서버가 다른 모델로 다시 시도한다
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude가 답변을 거절했어요")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("Claude 답변이 중간에 잘렸어요")
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)


def ask(question: str) -> dict:
    """문장을 분석해 추천 조건을 돌려준다. Claude가 안 되면 키워드 분석으로 대신한다."""
    try:
        return to_condition(call_claude(question))
    except anthropic.AuthenticationError:
        reason = "API 키가 올바르지 않아요"
    except anthropic.RateLimitError:
        reason = "요청이 많아 잠시 막혔어요"
    except anthropic.APIStatusError as e:
        reason = f"API 오류 ({e.status_code})"
    except anthropic.APIConnectionError:
        reason = "네트워크에 연결할 수 없어요"
    except (TypeError, RuntimeError, ValueError) as e:
        # 인증 정보가 아예 없으면 SDK가 TypeError를 낸다
        reason = str(e) if not isinstance(e, TypeError) else "Claude 인증 정보가 없어요"
    cond = mock_ai.ask(question)
    cond["note"] = f"{reason} → 키워드 분석으로 대신했어요"
    return cond
