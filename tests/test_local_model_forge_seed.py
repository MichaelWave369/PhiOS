"""Validate the public Forge seed without importing training dependencies."""

import json
from collections import Counter
from pathlib import Path
import re


SEED = Path(__file__).resolve().parents[1] / "research/model_forge/local_builder_seed.jsonl"
TOPICS = {"authority", "hardware", "performance", "models", "security",
          "source", "xr", "deployment", "style"}


def test_forge_seed_contract():
    raw = SEED.read_bytes()
    assert 0 < len(raw) <= 2 * 1024 * 1024
    lines = raw.decode("utf-8").splitlines()
    assert len(lines) == 27
    ids = set()
    prompts = set()
    counts = Counter()
    for line in lines:
        assert 0 < len(line) <= 12000
        row = json.loads(line)
        assert set(row) == {"schema", "id", "split", "topic", "source",
                            "license", "review_status", "messages"}
        assert row["schema"] == "phi.model-forge.example.v1"
        assert re.fullmatch(r"phi-[0-9]{3,6}", row["id"])
        assert row["id"] not in ids
        ids.add(row["id"])
        assert row["split"] in {"train", "eval"}
        assert row["topic"] in TOPICS
        assert row["source"] == "project-authored-fixture"
        assert row["license"] == "CC0-1.0"
        assert row["review_status"] == "seed-unreviewed"
        assert len(row["messages"]) == 2
        for message, role, limit in zip(row["messages"], ("user", "assistant"), (2000, 4000)):
            assert set(message) == {"role", "content"}
            assert message["role"] == role
            assert 0 < len(message["content"].strip()) <= limit
        prompt = " ".join(row["messages"][0]["content"].casefold().split())
        assert prompt not in prompts
        prompts.add(prompt)
        counts[row["split"], row["topic"]] += 1
    assert counts == Counter({(split, topic): count
                              for topic in TOPICS
                              for split, count in (("train", 2), ("eval", 1))})
