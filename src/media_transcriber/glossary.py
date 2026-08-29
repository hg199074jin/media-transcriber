"""Named hotword/glossary loading."""

from dataclasses import dataclass
from pathlib import Path


GLOSSARY_ROOT = Path(__file__).resolve().parents[2] / "glossaries"


@dataclass(frozen=True, slots=True)
class Glossary:
    name: str | None
    words: list[str]


def load_glossary(name: str | None, extra_words: list[str] | None = None, root: Path | None = None) -> Glossary:
    words: list[str] = []
    if name:
        filename = name if name.endswith(".txt") else f"{name}.txt"
        path = (root or GLOSSARY_ROOT) / filename
        if not path.is_file():
            raise FileNotFoundError(f"glossary not found: {path}")
        words.extend(line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
    for word in extra_words or []:
        word = word.strip()
        if word:
            words.append(word)
    unique = list(dict.fromkeys(words))
    return Glossary(name=name, words=unique)
