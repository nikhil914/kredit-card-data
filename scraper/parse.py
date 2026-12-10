"""Parse raw/<slug>.md card pages into data/cards.json."""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
OUT = ROOT / "data" / "cards.json"

AED = re.compile(r"AED\s*([\d,]+(?:\.\d+)?)", re.I)


def sections(text):
    out, name, buf = {}, "_intro", []
    for line in text.splitlines():
        m = re.match(r"^(#{1,3})\s+(.*)", line)
        if m and len(m.group(1)) <= 2:
            out[name] = "\n".join(buf).strip()
            name, buf = m.group(2).strip(), []
        else:
            buf.append(line)
    out[name] = "\n".join(buf).strip()
    return out


def bullets(block):
    return [re.sub(r"^\s*[-*]\s+", "", l).strip() for l in block.splitlines() if re.match(r"^\s*[-*]\s+", l)]


def key_values(block):
    kv = {}
    for b in bullets(block):
        m = re.match(r"\**([^:*]+?)\**\s*:\s*(.+)", b)
        if m:
            kv[m.group(1).strip()] = m.group(2).strip()
    return kv


def first_aed(s):
    m = AED.search(s or "")
    return float(m.group(1).replace(",", "")) if m else None


def parse(slug, text):
    title = re.search(r"^#\s+(.+)$", text, re.M)
    sec = sections(text)
    get = lambda *names: next((sec[k] for k in sec for n in names if k.lower().startswith(n)), "")
    fees = key_values(get("fees"))
    elig = key_values(get("eligibility"))
    salary = next((v for k, v in elig.items() if "salary" in k.lower() or "income" in k.lower()), None)
    annual = next((v for k, v in fees.items() if k.lower().startswith("annual fee")), None)
    faq = re.findall(r"^###\s+(.+?)\n+(.*?)(?=^###|\Z)", get("frequently"), re.M | re.S)
    return {
        "slug": slug,
        "name": title.group(1).strip() if title else slug,
        "source": f"https://kredit.ae/credit-cards/{slug}/details",
        "min_salary_aed": first_aed(salary),
        "annual_fee": annual,
        "highlights": bullets(get("key highlights", "highlights")),
        "benefits": bullets(get("benefits")),
        "rewards": get("rewards"),
        "fees": fees,
        "eligibility": elig,
        "faq": [{"q": q.strip(), "a": a.strip()} for q, a in faq],
        "status": "unverified",
    }


def main():
    cards = [parse(p.stem, p.read_text(encoding="utf-8")) for p in sorted(RAW.glob("*.md"))]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(cards, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(cards)} cards -> {OUT}")


if __name__ == "__main__":
    main()
