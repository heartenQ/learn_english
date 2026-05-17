"""Build CET4 + CET6 + POSTGRAD word bank from mahavivo/english-wordlists.

Sources:
  - CET4:     CET4_edited.txt (~4600 words with definitions)
  - CET6:     CET6_edited.txt (words NOT in CET4, ~1150 words)
  - POSTGRAD: TOEFL_abridged.txt (words NOT in CET4/CET6, ~1200 words)
  - Fallback: GRE_abridged.txt for additional POSTGRAD words

Output: data/words.json
"""

import re
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


def parse_cet_format(text: str) -> list[dict]:
    """Parse mahavivo CET4/CET6 format.

    Format: word [phonetic] pos. definition
    """
    words = []
    pattern = re.compile(
        r'^(\S+)\s+'
        r'(?:\[([^\]]+)\]\s+)?'
        r'([a-z]+(?:\.[a-z]+)?)\.?\s*'
        r'(.+)$'
    )

    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("大学") or line.startswith("(共") or re.match(r'^[A-Z]$', line):
            continue

        m = pattern.match(line)
        if not m:
            continue

        word_str = m.group(1).strip().rstrip(".,;:!?")
        phonetic = m.group(2) or ""
        pos = m.group(3).strip().rstrip(".")
        definition = m.group(4).strip()

        if not re.search(r'[a-zA-Z]', word_str):
            continue

        words.append({
            "word": word_str.lower(),
            "phonetic": phonetic,
            "pos": pos,
            "definition": definition,
        })
    return words


def parse_toefl_format(text: str) -> list[dict]:
    """Parse tab-separated TOEFL format.

    Format: word\t[phonetic]\tpos. definition
    """
    words = []
    # Split by tabs: word \t [phonetic] \t pos. definition
    pattern = re.compile(
        r'^(\S+)\s+'
        r'\[([^\]]+)\]\s+'
        r'(\S+)\.?\s+(.+)$'
    )

    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue

        # Try tab-separated first
        parts = line.split('\t')
        if len(parts) >= 3:
            word_str = parts[0].strip().rstrip(".,;:!?")
            phonetic_raw = parts[1].strip().strip('[]')
            rest = parts[2].strip()
            # Split pos from definition
            pos_match = re.match(r'^(\S+)\.?\s+(.+)$', rest)
            if pos_match:
                pos = pos_match.group(1).rstrip(".")
                definition = pos_match.group(2).strip()
            else:
                pos = ""
                definition = rest
        else:
            # Try space format
            m = pattern.match(line)
            if not m:
                continue
            word_str = m.group(1).strip().rstrip(".,;:!?")
            phonetic_raw = m.group(2)
            pos = m.group(3).strip().rstrip(".")
            definition = m.group(4).strip()

        if not re.search(r'[a-zA-Z]', word_str):
            continue

        words.append({
            "word": word_str.lower(),
            "phonetic": phonetic_raw,
            "pos": pos,
            "definition": definition,
        })
    return words


def main():
    # --- Parse CET4 ---
    print("Parsing CET4 ...")
    cet4_text = Path(DATA_DIR / "CET4_edited.txt").read_text(encoding="utf-8")
    cet4_words = parse_cet_format(cet4_text)
    print(f"  {len(cet4_words)} words")

    # --- Parse CET6 ---
    print("Parsing CET6 ...")
    cet6_text = Path(DATA_DIR / "CET6_edited.txt").read_text(encoding="utf-8")
    cet6_raw = parse_cet_format(cet6_text)
    cet4set = {w["word"] for w in cet4_words}
    cet6_words = [w for w in cet6_raw if w["word"] not in cet4set]
    print(f"  {len(cet6_words)} unique (not in CET4)")

    # --- Parse TOEFL for POSTGRAD ---
    print("Parsing TOEFL for POSTGRAD ...")
    toefl_path = DATA_DIR / "TOEFL_abridged.txt"
    cet6set = {w["word"] for w in cet6_words}
    if toefl_path.exists():
        toefl_text = toefl_path.read_text(encoding="utf-8")
        toefl_raw = parse_toefl_format(toefl_text)
        known = cet4set | cet6set
        toefl_words = [w for w in toefl_raw if w["word"] not in known]
        print(f"  {len(toefl_words)} unique (not in CET4/CET6)")
    else:
        toefl_words = []

    # --- Fallback: GRE for remaining POSTGRAD ---
    gre_path = DATA_DIR / "GRE_abridged.txt"
    if gre_path.exists() and len(toefl_words) < 800:
        print("Parsing GRE for additional POSTGRAD ...")
        gre_text = gre_path.read_text(encoding="utf-8")
        gre_raw = parse_toefl_format(gre_text)
        known = cet4set | cet6set | {w["word"] for w in toefl_words}
        gre_words = [w for w in gre_raw if w["word"] not in known]
        print(f"  {len(gre_words)} unique GRE words")
        # Take enough to reach ~1500 POSTGRAD words total
        needed = max(0, 1500 - len(toefl_words))
        toefl_words.extend(gre_words[:needed])

    # --- Assign levels ---
    for w in cet4_words:
        w["level"] = "CET4"
    for w in cet6_words:
        w["level"] = "CET6"
    for w in toefl_words:
        w["level"] = "POSTGRAD"

    # --- Combine and deduplicate ---
    all_words = cet4_words + cet6_words + toefl_words
    seen = set()
    result = []
    for w in all_words:
        if w["word"] not in seen:
            seen.add(w["word"])
            w.setdefault("example", "")
            result.append(w)

    print(f"\nFinal word bank: {len(result)} words")
    for level in ("CET4", "CET6", "POSTGRAD"):
        count = sum(1 for w in result if w["level"] == level)
        print(f"  {level}: {count}")

    out_path = DATA_DIR / "words.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\nWritten to {out_path}")


if __name__ == "__main__":
    main()
