import subprocess
from pathlib import Path

OVERLAP = 10.0


def get_duration(path: Path) -> float:
    command = ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]
    return float(subprocess.run(command, capture_output=True, check=True, text=True).stdout)


def chunk_ranges(duration: float, chunk_length: float) -> list[tuple[float, float]]:
    ranges = []
    start = 0.0
    while True:
        if duration - start <= chunk_length + OVERLAP:
            return [*ranges, (start, duration - start)]
        ranges.append((start, chunk_length))
        start += chunk_length - OVERLAP


def extract_chunk(path: Path, start: float, length: float) -> bytes:
    command = ['ffmpeg', '-v', 'error', '-ss', str(start), '-t', str(length), '-i', path]
    command += ['-vn', '-ac', '1', '-ar', '16000', '-c:a', 'libopus', '-b:a', '32k', '-f', 'ogg', 'pipe:1']
    return subprocess.run(command, capture_output=True, check=True).stdout
