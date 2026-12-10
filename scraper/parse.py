"""Parse raw/<slug>.md card pages into data/cards.json."""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
OUT = ROOT / "data" / "cards.json"

AED = re.compile(r"AED\s*([\d,]+(?:\.\d+)?)", re.I)
ITEM = re.compile(r"^\s*[-*]\s+(?:\*\*(?P<label>.+?)\*\*\s*:?\s*)?(?P<rest>.*)$")
PCT = re.compile(r"^(?P<pct>\d+(?:\.\d+)?)%$")


def sections(text):
    out, name, buf = {}, "intro", []
    for line in text.splitlines():
        m = re.match(r"^(#{1,2})\s+(.*)", line)
        if m:
            out[name] = "\n".join(buf).strip()
            name, buf = m.group(2).strip().lower(), []
        else:
            buf.append(line)
    out[name] = "\n".join(buf).strip()
    return out


def items(block):
    out = []
    for line in block.splitlines():
        m = ITEM.match(line)
        if not m:
            continue
        rest = m.group("rest").strip()
        value, _, detail = rest.partition(" — ")
        out.append({"label": (m.group("label") or "").strip(), "value": value.strip(), "detail": detail.strip()})
    return out


def lookup(entries, *keys):
    for e in entries:
        if any(e["label"].lower().startswith(k) for k in keys):
            return e["value"]
    return None


def first_aed(s):
    m = AED.search(s or "")
    return float(m.group(1).replace(",", "")) if m else None


def reward_rules(entries):
    rules, min_spend, cap = [], None, None
    for e in entries:
        text = f"{e['value']} {e['detail']}".lower()
        pct = PCT.match(e["label"])
        if pct:
            rules.append({"rate_pct": float(pct.group("pct")), "applies_to": e["value"].removeprefix("on ").strip(), "detail": e["detail"]})
        elif e["label"].upper().startswith("AED") and "minimum spend" in text:
            min_spend = first_aed(e["label"])
        elif e["label"].upper().startswith("AED") and "cap" in text:
            cap = first_aed(e["label"])
    return rules, min_spend, cap


def reward_type(rewards_text, name):
    t = f"{name} {rewards_text}".lower()
    if "cashback" in t or "cash back" in t or re.search(r"\*\*\d+(\.\d+)?%\*\*", rewards_text):
        return "cashback"
    if "mile" in t or "skywards" in t or "etihad guest" in t:
        return "miles"
    if "point" in t or "reward" in t:
        return "points"
    return "other"


def parse(slug, text):
    title = re.search(r"^#\s+(.+)$", text, re.M)
    name = title.group(1).strip() if title else slug
    sec = sections(text)
    get = lambda key: next((v for k, v in sec.items() if k.startswith(key)), "")
    intro = [l for l in get("intro").splitlines() if l.strip() and not l.startswith("Source:")]
    highlights, fees, elig = items(get("key highlights")), items(get("fees")), items(get("eligibility"))
    rewards = items(get("rewards"))
    rules, min_spend, cap = reward_rules(rewards)
    faq = re.findall(r"^###\s+(.+?)\n+(.*?)(?=^###|\Z)", get("frequently"), re.M | re.S)
    salary = lookup(highlights + elig, "minimum salary", "minimum income", "salary")
    return {
        "slug": slug,
        "name": name,
        "source": f"https://kredit.ae/credit-cards/{slug}/details",
        "summary": " ".join(intro),
        "reward_type": reward_type(get("rewards"), name),
        "min_salary_aed": first_aed(salary),
        "joining_fee": lookup(highlights + fees, "joining fee"),
        "annual_fee": lookup(highlights + fees, "annual fee"),
        "cashback_rules": rules,
        "min_monthly_spend_aed": min_spend,
        "monthly_cap_aed": cap,
        "rewards": rewards,
        "welcome_offer": items(get("welcome offer")),
        "benefits": items(get("benefits")),
        "fees": fees,
        "eligibility": elig,
        "documents": items(get("documents")),
        "faq": [{"q": q.strip(), "a": a.strip()} for q, a in faq],
        "status": "unverified",
    }


def main():
    cards = [parse(p.stem, p.read_text(encoding="utf-8")) for p in sorted(RAW.glob("*.md"))]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(cards, indent=1, ensure_ascii=False), encoding="utf-8")
    by_type = {}
    for c in cards:
        by_type[c["reward_type"]] = by_type.get(c["reward_type"], 0) + 1
    print(f"{len(cards)} cards -> {OUT}: {by_type}")


if __name__ == "__main__":
    main()
