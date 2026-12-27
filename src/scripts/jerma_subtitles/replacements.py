import re
import tomllib
from pathlib import Path
from functools import lru_cache
from collections import Counter
from collections.abc import Iterable

from jerma_subtitles.srt import Cue, read_srt, write_srt, parse_subtitle_filename
from jerma_subtitles.paths import REFINED_LOG, REPLACEMENTS_DIR, read_lines

CUE_SEPARATOR = '\x1e'  # cue texts are joined with this, so each replacement only runs once per file
LEADING_JUNK_PATTERN = re.compile(r'^[\s\u200b]*(?:-\s+)?')


def load_replacements(name: str) -> dict[str, str]:
    with (REPLACEMENTS_DIR / f'{name}.toml').open('rb') as f:
        return tomllib.load(f)


@lru_cache(maxsize=1)
def _rules() -> list[tuple[re.Pattern, str, str]]:
    lists = (
        ('abbreviations', lambda text: rf'\b{re.escape(text)}(?:\.|\b)', re.NOFLAG),
        ('symbols', re.escape, re.IGNORECASE),
        ('terms', lambda text: rf'\b{re.escape(text)}\b', re.IGNORECASE),
        ('spelling', lambda text: rf'\b{re.escape(text)}\b', re.NOFLAG),
    )
    return [
        (re.compile(to_pattern(text), flags), replacement, f'{text} -> {replacement}')
        for name, to_pattern, flags in lists
        for text, replacement in load_replacements(name).items()
    ]


def refine_cues(cues: list[Cue], counts: Counter | None = None) -> list[Cue]:
    content = CUE_SEPARATOR.join(cue.text for cue in cues)

    for pattern, replacement, label in _rules():
        if counts is not None:
            changes = sum(match.group() != replacement for match in pattern.finditer(content))
            if not changes:
                continue
            counts[label] += changes
        content = pattern.sub(lambda _, replacement=replacement: replacement, content)

    texts = content.split(CUE_SEPARATOR) if cues else []
    if len(texts) != len(cues):
        raise RuntimeError('A replacement added or removed a cue separator')

    refined = []
    for cue, text in zip(cues, texts, strict=True):
        lines = [LEADING_JUNK_PATTERN.sub('', line).strip() for line in text.split('\n')]
        if text := '\n'.join(line for line in lines if line):
            refined.append(Cue(cue.start, cue.end, text))
    return refined


def write_refined_log(video_ids: Iterable[str], path: Path = REFINED_LOG):
    path.write_text(''.join(f'{video_id}\n' for video_id in sorted(video_ids)), encoding='utf-8', newline='\n')


def refine_pending(subtitles_dir: Path):
    refined_ids = set(read_lines(REFINED_LOG))
    counts = Counter()

    for path in sorted(subtitles_dir.glob('*.srt')):
        parsed_filename = parse_subtitle_filename(path.name)
        if not parsed_filename or parsed_filename[1] in refined_ids:
            continue
        print(f'Refining {path.name}')
        write_srt(path, refine_cues(read_srt(path), counts))
        refined_ids.add(parsed_filename[1])

    write_refined_log(refined_ids)
    print_counts(counts)


def print_counts(counts: Counter):
    if counts:
        print('Replacements made:', *(f'[{count}] {label}' for label, count in counts.most_common()), sep='\n')
