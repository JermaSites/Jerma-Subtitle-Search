import io
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from PIL import Image
from urllib3 import Retry
from requests.adapters import HTTPAdapter

from jerma_subtitles.srt import SUBTITLE_SUFFIX, parse_subtitle_filename
from jerma_subtitles.videos_json import load_videos

# highest quality first, not every video has the larger ones
SIZES = ('maxresdefault', 'sddefault', 'hqdefault', 'mqdefault')
# characters that have a meaning in URLs, replaced like '/' is in subtitle filenames
REPLACEMENTS = str.maketrans({'?': '？', '#': '＃', '%': '％'})

session = requests.Session()
session.mount(
    'https://', HTTPAdapter(max_retries=Retry(3, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504)))
)


def download(video_id: str, size: str) -> bytes | None:
    response = session.get(f'https://i.ytimg.com/vi/{video_id}/{size}.jpg', timeout=30)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.content


def save_thumbnail(video_id: str, path: Path, quality: int) -> str | None:
    for size in SIZES:
        data = download(video_id, size)
        if data:
            temp_path = Path(f'{path}.part')
            with Image.open(io.BytesIO(data)) as image:
                image.convert('RGB').save(temp_path, 'AVIF', quality=quality, speed=4, max_threads=1)
            temp_path.replace(path)
            return size
    return None


def get_thumbnails(videos_json: Path, subtitles_dir: Path, output_dir: Path, quality: int, workers: int) -> bool:
    video_ids = [video['id'] for video in load_videos(videos_json)]

    names = {}
    for path in subtitles_dir.iterdir():
        if parsed := parse_subtitle_filename(path.name):
            names[parsed[1]] = path.name.removesuffix(SUBTITLE_SUFFIX).translate(REPLACEMENTS) + '.avif'

    output_dir.mkdir(parents=True, exist_ok=True)
    existing = {path.name[-17:-6]: path.name for path in output_dir.glob('*].avif')}

    missing = []
    failed = []
    for video_id in video_ids:
        if video_id not in names:
            failed.append(f'{video_id}: no subtitle file')
        elif video_id not in existing:
            missing.append(video_id)
        elif existing[video_id] != names[video_id]:
            (output_dir / existing[video_id]).rename(output_dir / names[video_id])
            print(f'Renamed {existing[video_id]} to {names[video_id]}')

    print(f'{len(missing)} of {len(video_ids)} thumbnails to download')

    with ThreadPoolExecutor(workers) as pool:
        futures = {
            pool.submit(save_thumbnail, video_id, output_dir / names[video_id], quality): video_id
            for video_id in missing
        }
        for done, future in enumerate(as_completed(futures), 1):
            video_id = futures[future]
            try:
                size = future.result()
                print(f'[{done}/{len(missing)}] {names[video_id]} ({size or "not available"})', flush=True)
            except Exception as error:
                failed.append(f'{video_id}: {error}')

    if failed:
        print(f'\n{len(failed)} failed:', *failed, sep='\n', file=sys.stderr)
    return not failed
