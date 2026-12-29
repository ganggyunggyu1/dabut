"""다붓의 원고 요청 규칙을 작게 새로 쓴 예제."""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum


class Kind(Enum):
    POST = "본문"
    COMMENT = "댓글"
    REPLY = "답글"


REQUIRED_INPUTS = {
    Kind.POST: ("keyword",),
    Kind.COMMENT: ("keyword",),
    Kind.REPLY: ("keyword", "parent_comment"),
}


@dataclass(frozen=True)
class DraftRequest:
    kind: Kind
    keyword: str = ""
    parent_comment: str = ""


class MissingInput(ValueError):
    pass


class UnreadableAnswer(ValueError):
    pass


def collect_inputs(request: DraftRequest) -> dict[str, str]:
    names = REQUIRED_INPUTS[request.kind]
    inputs = {name: getattr(request, name).strip() for name in names}
    missing = [name for name, value in inputs.items() if not value]
    if missing:
        raise MissingInput(f"{request.kind.value}에 필요한 값이 없어요: {', '.join(missing)}")
    return inputs


def json_candidates(answer: str):
    yield answer
    fenced = re.search(r"```(?:json)?\s*(.*?)```", answer, re.DOTALL)
    if fenced:
        yield fenced.group(1)
    start, end = answer.find("{"), answer.rfind("}")
    if 0 <= start < end:
        yield answer[start : end + 1]


def read_json(answer: str) -> dict:
    for candidate in json_candidates(answer):
        try:
            value = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    raise UnreadableAnswer("답에서 JSON 객체를 찾지 못했어요")


def write_draft(request: DraftRequest, ask_model: Callable[[Kind, dict], str]) -> dict:
    # 입력이 모자라면 모델을 부르기 전에 멈춘다
    inputs = collect_inputs(request)
    return read_json(ask_model(request.kind, inputs))
