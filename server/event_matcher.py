import random
import re
import logging
from cache import get_all_events

logger = logging.getLogger(__name__)


class GameContext:
    def __init__(self, age, attrs, talents, life_state, world, tags=None):
        self.age = age
        self.attrs = attrs or {}
        self.talents = talents or []
        self.life_state = life_state or {}
        self.world = world
        self.tags = tags or []
        self.talent_tags = set()
        self.player_tags = set()
        for t in self.talents:
            if isinstance(t, dict):
                effect = t.get("effect", {})
                for tag in effect.get("tags_add", []):
                    self.talent_tags.add(tag)

        state_tags = self.life_state.get("player_tags", [])
        for pt in state_tags:
            self.player_tags.add(pt)

    def has_tag(self, tag):
        return tag in self.talent_tags or tag in self.tags or tag in self.player_tags

    def has_state(self, state):
        if state in self.life_state:
            return True
        if state in self.player_tags:
            return True
        return False

    def get_attr(self, key):
        return self.attrs.get(key, 0)


def _parse_age_requirement(req):
    match = re.match(r"age:(\d+)(?:-(\d+))?", req)
    if not match:
        return None, None
    min_age = int(match.group(1))
    max_age_str = match.group(2)
    max_age = int(max_age_str) if max_age_str else None
    return min_age, max_age


def _parse_attr_requirement(req):
    match = re.match(r"attr_(\w+)(?:_(\d+)|_lt_(\d+))", req)
    if not match:
        return None, None, None
    attr_name = match.group(1)
    min_val = int(match.group(2)) if match.group(2) else None
    max_val = int(match.group(3)) if match.group(3) else None
    return attr_name, min_val, max_val


def _check_hard_conditions(event, ctx):
    age_min = event.get("age_min", -1)
    age_max = event.get("age_max", 999)
    if age_min > ctx.age or age_max < ctx.age:
        return False

    requires = event.get("requires", [])
    for req in requires:
        min_age, max_age = _parse_age_requirement(req)
        if min_age is not None:
            if ctx.age < min_age:
                return False
            if max_age is not None and ctx.age > max_age:
                return False
            continue

        attr_name, min_val, max_val = _parse_attr_requirement(req)
        if attr_name is not None:
            val = ctx.get_attr(attr_name)
            if min_val is not None and val < min_val:
                return False
            if max_val is not None and val >= max_val:
                return False
            continue

        if not ctx.has_state(req):
            return False

    excludes = event.get("excludes", [])
    for exc in excludes:
        if ctx.has_state(exc):
            return False

    return True


def _calc_soft_score(event, ctx):
    score = 0
    tags = event.get("tags", [])
    category = event.get("category", "")

    for tag in tags:
        if tag.startswith("age:") or tag.startswith("stat:"):
            continue
        if tag.startswith("loc:"):
            score += 1
            continue
        if ctx.has_tag(tag):
            score += 2
        if tag in ctx.talent_tags:
            score += 3

    for t in ctx.talents:
        t_tags = t.get("effect", {}).get("tags_add", [])
        for tt in t_tags:
            if tt in tags:
                score += 2

    category_weights = ctx.life_state.get("category_weights", {})
    for tag in tags:
        if tag.startswith("category:"):
            cat = tag.split(":", 1)[1]
            if cat in category_weights:
                score += category_weights[cat]

    health = ctx.get_attr("health")
    if health <= 2 and category in ("health", "medical", "recovery"):
        score += 20
    elif health <= 3 and category in ("health", "medical", "recovery"):
        score += 10

    attr_changes = event.get("attr_changes", [])
    if health <= 2 and attr_changes:
        for ac in attr_changes:
            if isinstance(ac, dict) and ac.get("health", 0) > 0:
                score += 15

    return score


def match_events(ctx, top_n=3, event_type="choice"):
    all_events = get_all_events(ctx.world)
    candidates = []

    for event in all_events:
        if event.get("type") != event_type and event_type != "any":
            continue

        if not _check_hard_conditions(event, ctx):
            continue

        used = getattr(ctx, "_used_events", set())
        if event.get("id") in used:
            continue

        soft_score = _calc_soft_score(event, ctx)
        trigger_weight = event.get("trigger_weight", 100)
        final_score = (1 + soft_score) * (trigger_weight / 100.0)
        candidates.append((final_score, event))

    candidates.sort(key=lambda x: x[0], reverse=True)

    top_candidates = candidates[:max(top_n * 2, 6)]
    if not top_candidates:
        return None

    total_score = sum(score for score, _ in top_candidates)
    weights = [score / total_score for score, _ in top_candidates]

    r_val = random.random()
    cumulative = 0
    for i, (score, event) in enumerate(top_candidates):
        cumulative += weights[i]
        if r_val <= cumulative:
            return event

    return top_candidates[0][1]


def get_death_event(ctx):
    return match_events(ctx, top_n=1, event_type="ending")


def calculate_encounter_probability(ctx, location_traffic=0.3):
    social = ctx.get_attr("social")
    if ctx.world == "xianxia":
        social = ctx.get_attr("luck")
    age = ctx.age
    age_factor = 1.0
    if age > 50:
        age_factor = max(0.1, 1.0 - (age - 50) * 0.02)
    p = (social * 0.01) + (location_traffic * age_factor)
    return min(p, 0.6)
