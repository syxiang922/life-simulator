import json
import logging
from datetime import datetime
from redis_client import r_incr, r_get, r_set

logger = logging.getLogger(__name__)

MAX_CIRCUIT_BREAKER_FAILURES = 3
CIRCUIT_BREAKER_KEY = "circuit_breaker"

SAFE_EVENTS = [
    {
        "story": "平常的一天，没有什么特别的事发生。",
        "log": "平淡的一天过去了。",
        "attrChange": {},
        "money_change": 0,
        "stateChange": {},
        "tags": [],
        "nextEvent": {
            "age": 0,
            "title": "日常",
            "description": "今天和往常一样，按部就班地度过了。",
            "choices": [
                {"id": "a", "text": "继续前进", "type": "normal"},
                {"id": "b", "text": "休息一下", "type": "normal"},
                {"id": "c", "text": "换个方向", "type": "normal"},
            ]
        },
        "isDead": False,
    },
    {
        "story": "你遇到了一个老朋友，聊了聊天。",
        "log": "偶遇了老朋友。",
        "attrChange": {"social": 1},
        "money_change": 0,
        "stateChange": {},
        "tags": [],
        "nextEvent": {
            "age": 0,
            "title": "偶遇",
            "description": "在街上偶遇了一个许久未见的老朋友。",
            "choices": [
                {"id": "a", "text": "热情叙旧", "type": "social"},
                {"id": "b", "text": "简单寒暄", "type": "social"},
                {"id": "c", "text": "装没看见", "type": "normal"},
            ]
        },
        "isDead": False,
    },
]


def validate_ai_response(data, expected_choices_count=None, current_age=None):
    if not isinstance(data, dict):
        return False, "AI返回的不是JSON对象"

    if "story" not in data and "log" not in data and "background" not in data:
        if "nextEvent" not in data and "summary" not in data:
            return False, "AI返回缺少必要字段"

    if "nextEvent" in data:
        event = data["nextEvent"]
        if not isinstance(event, dict):
            return False, "nextEvent必须是对象"

        event_age = event.get("age", 0)
        if current_age is not None and isinstance(event_age, (int, float)):
            if event_age < current_age:
                return False, f"事件年龄({event_age})必须>=当前年龄({current_age})"

        choices = event.get("choices", [])
        if not isinstance(choices, list):
            return False, "choices必须是数组"

        if len(choices) > 0:
            valid_ids = {"a", "b", "c", "d"}
            for i, choice in enumerate(choices):
                if not isinstance(choice, dict):
                    return False, f"choices[{i}]不是对象"
                if "id" not in choice or "text" not in choice:
                    return False, f"choices[{i}]缺少id或text"
                if choice["id"] not in valid_ids:
                    return False, f"choices[{i}].id必须为a/b/c/d"
                if len(choice.get("text", "")) > 10:
                    logger.warning(f"choices[{i}].text超过10字: {choice['text']}")

        expected_ids = [chr(ord("a") + i) for i in range(len(choices))]
        for i, choice in enumerate(choices):
            if choice.get("id") != expected_ids[i]:
                return False, f"choices[{i}].id应为{expected_ids[i]}"

    if "attrChange" in data:
        attr_change = data["attrChange"]
        if not isinstance(attr_change, dict):
            return False, "attrChange必须是对象"
        for key, val in attr_change.items():
            if not isinstance(val, (int, float)):
                return False, f"attrChange.{key}的值必须是数字"
            if isinstance(val, (int, float)) and (val < -100 or val > 100):
                return False, f"attrChange.{key}的值({val})超出范围(0-100)"

    if "money_change" in data:
        if not isinstance(data["money_change"], (int, float)):
            return False, "money_change必须是数字"

    if "stateChange" in data:
        sc = data["stateChange"]
        if isinstance(sc, dict):
            if "add" in sc and not isinstance(sc["add"], list):
                return False, "stateChange.add必须是数组"
            if "remove" in sc and not isinstance(sc["remove"], list):
                return False, "stateChange.remove必须是数组"

    if "isDead" in data and not isinstance(data["isDead"], bool):
        return False, "isDead必须是布尔值"

    return True, ""


def validate_event_arrays(event):
    choices = event.get("choices", [])
    attr_changes = event.get("attr_changes", [])
    money_changes = event.get("money_changes", [])
    state_changes = event.get("state_changes", [])

    n = len(choices)
    if len(attr_changes) != n:
        return False, f"attr_changes长度({len(attr_changes)})与choices({n})不一致"
    if len(money_changes) != n:
        return False, f"money_changes长度({len(money_changes)})与choices({n})不一致"
    if len(state_changes) != n:
        return False, f"state_changes长度({len(state_changes)})与choices({n})不一致"

    for i, choice in enumerate(choices):
        if choice.get("id") != chr(ord("a") + i):
            return False, f"choices[{i}].id应为'{chr(ord('a') + i)}'"
        text = choice.get("text", "")
        if len(text) > 5:
            logger.warning(f"选项文案超过5字: {text}")

    return True, ""


def validate_requires_excludes(event):
    requires = event.get("requires", [])
    excludes = event.get("excludes", [])
    for r in requires:
        if r in excludes:
            return False, f"requires和excludes不能包含相同条件: {r}"
    return True, ""


def sanitize_ai_json(raw_text):
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines)

    json_start = text.find("{")
    json_end = text.rfind("}")
    if json_start >= 0 and json_end > json_start:
        text = text[json_end + 1:]
        text = raw_text[json_start:json_end + 1]

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    brace_count = 0
    start_idx = -1
    for i, ch in enumerate(raw_text):
        if ch == "{":
            if brace_count == 0:
                start_idx = i
            brace_count += 1
        elif ch == "}":
            brace_count -= 1
            if brace_count == 0 and start_idx >= 0:
                candidate = raw_text[start_idx:i + 1]
                try:
                    return json.loads(candidate)
                except json.JSONDecodeError:
                    continue

    return None


def validate_balance(event):
    choices = event.get("choices", [])
    attr_changes = event.get("attr_changes", [])
    rarity = event.get("rarity", "common")

    for i, choice in enumerate(choices):
        if i >= len(attr_changes):
            break
        changes = attr_changes[i] if isinstance(attr_changes[i], dict) else {}
        all_positive = all(v > 0 for v in changes.values()) if changes else False
        all_zero = all(v == 0 for v in changes.values()) if changes else True

        if all_positive and all_zero and rarity not in ("epic", "SS"):
            return False, f"选项{i}属性全为0，既不花钱也不扣属性"

    return True, ""


def record_circuit_failure(service_name="ai"):
    key = f"{CIRCUIT_BREAKER_KEY}:{service_name}"
    try:
        count = r_incr(key)
        if count == 1:
            from redis_client import r_expire
            r_expire(key, 300)
        return count
    except Exception:
        return 0


def reset_circuit_breaker(service_name="ai"):
    key = f"{CIRCUIT_BREAKER_KEY}:{service_name}"
    try:
        from redis_client import r_delete
        r_delete(key)
    except Exception:
        pass


def is_circuit_open(service_name="ai"):
    key = f"{CIRCUIT_BREAKER_KEY}:{service_name}"
    try:
        count = r_get(key)
        if count is not None and int(count) >= MAX_CIRCUIT_BREAKER_FAILURES:
            return True
    except Exception:
        pass
    return False


def get_safe_event():
    import random
    return random.choice(SAFE_EVENTS)
