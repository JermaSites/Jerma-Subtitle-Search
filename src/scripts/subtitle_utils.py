"""Shared helpers for subtitle filenames and reading/writing .srt files."""

import os
import re
from dataclasses import dataclass

SUBTITLE_SUFFIX = '.en.srt'
BIG_SOLIDUS = '⧸'  # stands in for '/', which can't appear in filenames

_filename_pattern = re.compile(r'^(?P<title>.*) \[(?P<id>[^\[\]]+)\]\.en\.srt$')
_timing_pattern = re.compile(r'^\s*(\d+):(\d{1,2}):(\d{1,2})[,.](\d{1,3})\s*-->\s*(\d+):(\d{1,2}):(\d{1,2})[,.](\d{1,3})')
_title_trim_pattern = re.compile(r'Jerma985\s*Full\s*Stream:\s*|Jerma\s*Streams?\s*-\s*|Jerma985\s*\|\s*|\s*[([]?reuploade?d?[)]]?', re.IGNORECASE)


@dataclass
class Cue:
	start: float
	end: float
	text: str
	line: int = 0  # 1-based line number of the cue's first text line in the file it was read from


def clean_title(title: str) -> str:
	"""Strips channel prefixes and reupload markers from a YouTube video title."""
	return _title_trim_pattern.sub('', title).strip()


def subtitle_filename(title: str, video_id: str) -> str:
	"""Builds the subtitle filename for a video. '/' is replaced with BIG SOLIDUS (U+29F8)."""
	return f'{title.replace("/", BIG_SOLIDUS)} [{video_id}]{SUBTITLE_SUFFIX}'


def parse_subtitle_filename(filename: str) -> tuple[str, str] | None:
	"""Returns (title, video_id) for a subtitle filename, or None if it doesn't follow the naming scheme."""
	match = _filename_pattern.match(os.path.basename(filename))
	if not match:
		return None
	return match.group('title').replace(BIG_SOLIDUS, '/'), match.group('id')


def format_timestamp(seconds: float) -> str:
	milliseconds = max(0, round(seconds * 1000))
	hours, milliseconds = divmod(milliseconds, 3_600_000)
	minutes, milliseconds = divmod(milliseconds, 60_000)
	seconds, milliseconds = divmod(milliseconds, 1000)
	return f'{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}'


def _to_seconds(hours: str, minutes: str, seconds: str, fraction: str) -> float:
	return int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(fraction.ljust(3, '0')) / 1000


def parse_srt(content: str) -> list[Cue]:
	"""Parses .srt content. Tolerates missing cue numbers, '.' as millisecond separator and stray blank lines."""
	cues: list[Cue] = []
	lines = content.replace('\r\n', '\n').replace('\r', '\n').lstrip('﻿').split('\n')
	i = 0
	while i < len(lines):
		match = _timing_pattern.match(lines[i])
		if not match:
			i += 1
			continue
		start = _to_seconds(*match.groups()[0:4])
		end = _to_seconds(*match.groups()[4:8])
		i += 1
		text_start_line = i + 1
		text_lines = []
		while i < len(lines) and lines[i].strip():
			# a cue number directly followed by a timing line means the previous cue had no blank separator
			if i + 1 < len(lines) and lines[i].strip().isdigit() and _timing_pattern.match(lines[i + 1]):
				break
			text_lines.append(lines[i].strip())
			i += 1
		cues.append(Cue(start, end, '\n'.join(text_lines), text_start_line))
	return cues


def read_srt(path: str) -> list[Cue]:
	with open(path, 'r', encoding='utf-8') as f:
		return parse_srt(f.read())


def serialize_srt(cues: list[Cue]) -> str:
	blocks = []
	for index, cue in enumerate(cues, 1):
		blocks.append(f'{index}\n{format_timestamp(cue.start)} --> {format_timestamp(cue.end)}\n{cue.text}\n')
	return '\n'.join(blocks)


def write_srt(path: str, cues: list[Cue]):
	"""Writes cues to path atomically (via a temporary file), so interrupted runs never leave partial files."""
	temp_path = f'{path}.part'
	with open(temp_path, 'w', encoding='utf-8', newline='\n') as f:
		f.write(serialize_srt(cues))
	os.replace(temp_path, path)
