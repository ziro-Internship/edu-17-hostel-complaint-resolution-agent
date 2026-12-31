from pathlib import Path

HANDBOOK_PATH = Path(__file__).resolve().parents[1] / "data" / "hostel_handbook.md"


def _load_sections(path: Path = HANDBOOK_PATH) -> list[dict]:
    """Split a markdown document into titled sections for retrieval."""
    if not path.exists():
        return []

    sections: list[dict] = []
    current_title = "General"
    current_lines: list[str] = []

    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            if current_lines:
                sections.append(
                    {"title": current_title, "content": "\n".join(current_lines).strip()}
                )
            current_title = line[3:].strip()
            current_lines = []
        elif not line.startswith("# "):
            if line.strip():
                current_lines.append(line.strip())

    if current_lines:
        sections.append(
            {"title": current_title, "content": "\n".join(current_lines).strip()}
        )

    return sections


def search_hostel_policy(query: str, top_k: int = 2) -> list[dict]:
    """Return the top matching handbook sections using keyword overlap."""
    query_terms = {
        word.lower().strip(".,!?()[]{}")
        for word in query.split()
        if len(word) > 2
    }
    if not query_terms:
        return []

    scored: list[tuple[int, dict]] = []
    for section in _load_sections():
        text = f"{section['title']} {section['content']}".lower()
        score = sum(1 for term in query_terms if term in text)
        if score > 0:
            scored.append((score, section))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [section for _, section in scored[:top_k]]