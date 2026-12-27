from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = SCRIPTS_DIR.parent / 'assets'
DATA_DIR = SCRIPTS_DIR / 'data'

SUBTITLES_DIR = ASSETS_DIR / 'subtitles'
THUMBNAILS_DIR = ASSETS_DIR / 'images' / 'thumbnails'
VIDEOS_JSON = ASSETS_DIR / 'videos.json'

REPLACEMENTS_DIR = DATA_DIR / 'replacements'
DOWNLOADED_LOG = DATA_DIR / 'downloaded.txt'
UNAVAILABLE_LOG = DATA_DIR / 'unavailable_videos.txt'
REFINED_LOG = DATA_DIR / 'refined_subtitles.txt'
IGNORED_HALLUCINATIONS_LOG = DATA_DIR / 'ignored_hallucinations.txt'
KEYTERMS_FILE = DATA_DIR / 'keyterms.txt'

AUDIO_DIR = SCRIPTS_DIR / 'audio'


def read_lines(path: Path) -> list[str]:
    if not path.exists():
        return []
    return [line for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def append_line(path: Path, line: str):
    content = path.read_text(encoding='utf-8') if path.exists() else ''
    separator = '\n' if content and not content.endswith('\n') else ''
    with path.open('a', encoding='utf-8', newline='\n') as f:
        f.write(f'{separator}{line}\n')
