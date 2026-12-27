import re
from dataclasses import dataclass

from jerma_subtitles.srt import Cue

MAX_CHARACTERS = 100
MAX_PAUSE = 2.0

SENTENCE_END_PATTERN = re.compile(r'[.!?…]["\'”’)\]]*$')
CLAUSE_END_PATTERN = re.compile(r'[,;:\-–—]["\'”’)\]]*$')
# "Mr." or the initials in "B.F. Bugleberry" don't end a sentence
ABBREVIATION_PATTERN = re.compile(r'^\W*(?:(?:Dr|Mr|Mrs|Ms|Mx|St|vs|[A-Z])\.|(?:[A-Za-z]\.){2,})$')


@dataclass(frozen=True)
class Word:
    text: str
    start: float
    end: float


def _length(words: list[Word]) -> int:
    return sum(len(word.text) + 1 for word in words) - 1


def _ends_sentence(word: Word, following: Word) -> bool:
    if not SENTENCE_END_PATTERN.search(word.text) or ABBREVIATION_PATTERN.match(word.text):
        return False
    return not following.text[:1].islower()


def _split_long(words: list[Word]) -> list[list[Word]]:
    if _length(words) <= MAX_CHARACTERS or len(words) < 2:
        return [words]

    total = _length(words)

    def score(index: int) -> float:
        balance = 1 - abs(_length(words[:index]) / total - 0.5) * 2
        clause_end = bool(CLAUSE_END_PATTERN.search(words[index - 1].text))
        pause = min(max(words[index].start - words[index - 1].end, 0), 1)
        return balance + clause_end * 0.5 + pause

    index = max(range(1, len(words)), key=score)
    return _split_long(words[:index]) + _split_long(words[index:])


def words_to_cues(words: list[Word]) -> list[Cue]:
    words = [word for word in words if word.text.strip()]
    sentences: list[list[Word]] = []
    for index, word in enumerate(words):
        previous = words[index - 1] if index else None
        if previous is None or word.start - previous.end > MAX_PAUSE or _ends_sentence(previous, word):
            sentences.append([])
        sentences[-1].append(word)

    cues = []
    for sentence in sentences:
        for part in _split_long(sentence):
            text = ' '.join(word.text.strip() for word in part)
            cues.append(Cue(part[0].start, max(part[-1].end, part[0].start), text))
    return cues


def merge_chunks(chunks: list[tuple[float, list[Word]]], overlap: float) -> list[Word]:
    # switches chunks in the longest pause of the overlap, so words don't get cut in half or repeated
    merged: list[Word] = []
    for offset, chunk_words in chunks:
        words = [Word(word.text, word.start + offset, word.end + offset) for word in chunk_words]
        if merged:
            edges = [offset, *(time for word in merged if word.end > offset for time in (word.start, word.end))]
            edges.append(max(offset + overlap, edges[-1]))
            pauses = zip(edges[::2], edges[1::2], strict=True)
            start, end = max(pauses, key=lambda pause: pause[1] - pause[0])
            switch = (start + end) / 2
            merged = [word for word in merged if (word.start + word.end) / 2 < switch]
            words = [word for word in words if (word.start + word.end) / 2 >= switch]
        merged += words
    return merged
