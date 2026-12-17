"""slang.normalize()와 mock_ai 연동을 확인한다."""

import sys
from pathlib import Path

import pytest

# 프로젝트 폴더를 import 경로에 추가한다
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import mock_ai  # noqa: E402
from slang import SLANG, normalize  # noqa: E402


@pytest.mark.parametrize("word, standard", list(SLANG.items()))
def test_용어마다_표준어로_바뀜(word, standard):
    assert normalize(f"{word} 질문") == f"{standard} 질문"


def test_필수_용어_포함():
    for word in ["노베", "노베이스", "1타", "일타", "커리", "풀커리", "확통", "현강", "인강"]:
        assert word in SLANG


def test_긴_단어부터_바꿈():
    assert normalize("노베이스예요") == "기초 없음예요"  # "기초 없음이스"가 되면 안 된다
    assert normalize("풀커리 타요") == "전체 커리큘럼 타요"  # "풀커리큘럼"이 되면 안 된다


@pytest.mark.parametrize("text", ["커리큘럼", "커리어 고민", "미적분", "대성마이맥", "일타쌍피", "준킬러", "기출생각집"])
def test_이미_표준어인_단어는_그대로(text):
    assert normalize(text) == text


def test_두_번_바꿔도_같음():
    text = "노베인데 1타 쌤 풀커리랑 확통 인강 추천해줘"
    once = normalize(text)
    assert once == "기초 없음인데 인기 1위 선생님 전체 커리큘럼랑 확률과 통계 인터넷 강의 추천해줘"
    assert normalize(once) == once


def test_preprocess는_공백도_정리():
    assert mock_ai.preprocess("  실모 추천  ") == "실전 모의고사 추천"


def test_mock_ai가_은어를_알아들음():
    cond = mock_ai.ask("노베인데 풀커리 타고 싶고 확통이 약해요")
    assert cond["no_base"] and cond["stage"] == "기초" and cond["focus_prob"]


def test_은어로_단계와_패스_파악():
    assert mock_ai.ask("2등급인데 실모 뭐 풀까요")["stage"] == "실전"
    assert mock_ai.ask("엔제 추천해줘")["stage"] == "N제"
    assert mock_ai.ask("수포자인데 마이맥 써요")["platform"] == "대성마이맥"
    assert mock_ai.ask("수포자인데 마이맥 써요")["no_base"]
