# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check that the three copies of the assistant instructions agree."""

from pathlib import Path

ROOT = Path(__file__).parents[1]
COPIES = ("AGENTS.md", "CLAUDE.md", ".github/copilot-instructions.md")


def test_instruction_copies_are_identical():
    texts = {name: (ROOT / name).read_bytes() for name in COPIES}
    differing = [name for name in COPIES[1:] if texts[name] != texts[COPIES[0]]]
    assert not differing, (
        "These files differ from AGENTS.md: "
        + ", ".join(differing)
        + ". Copy AGENTS.md over them."
    )
