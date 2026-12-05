"""Verify evidence against the chapter PDFs: python verify.py <设计史文件夹>."""
import argparse
import json
import re
from pathlib import Path

import pypdfium2 as pdf

root = Path(__file__).resolve().parent


def read(name):
    return json.loads((root / name).read_text(encoding="utf8"))


def verify(source_dir):
    sources = {item["id"]: item for item in read("sources/registry.json")}
    cards = {item["id"]: item for item in read("units/cards.json")}
    evidence = read("evidence/ledger.json")
    relations = read("relations.json")
    by_id = {item["evidence_id"]: item for item in evidence}
    if len(by_id) != len(evidence) or len(cards) != len(relations):
        raise ValueError("卡片、关系或证据数量异常")
    for edge in relations:
        row = by_id[edge["evidence_id"]]
        card = cards[row["ku_id"]]
        if card["id"] != edge["ku_id"] or card["evidence"] != row["evidence_id"]:
            raise ValueError(card["id"])
        if any(card[key] != edge[key] for key in ("subject", "predicate", "object")):
            raise ValueError(edge["ku_id"])
        chapter = sources[row["source_id"]]
        number = int(re.fullmatch(r"章节 PDF 第(\d+)页", row["source_span"])[1])
        with pdf.PdfDocument(str(source_dir / chapter["file"])) as document:
            page = document[number - 1]
            text = page.get_textpage()
            try:
                if row["original_quote"] not in re.sub(r"\s+", "", text.get_text_bounded()):
                    raise ValueError(row["evidence_id"])
            finally:
                text.close()
                page.close()
    print(f"{len(relations)} 条关系及其引文已通过核验")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path)
    verify(parser.parse_args().source_dir)
