def _apply_attr(new_attrs, k, v):
    if k not in new_attrs:
        return
    if k == "money":
        new_attrs[k] = new_attrs.get(k, 0) + v
        if new_attrs["money"] <= 0 and new_attrs.get("wealth", 0) > 0:
            new_attrs["wealth"] = max(0, min(new_attrs["wealth"], 2))
    else:
        new_attrs[k] = max(0, new_attrs.get(k, 0) + v)


def _third_person(text, gender):
    if not text:
        return text
    pronoun = "她" if gender == "女" else "他"
    text = text.replace("你的", f"{pronoun}的")
    text = text.replace("你", pronoun)
    return text
