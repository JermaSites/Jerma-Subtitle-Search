# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow>=11.3"]
# ///
import io
import os
import sys
import json
import time
import argparse
import urllib.error
import urllib.request
from PIL import Image
from argparse import ArgumentDefaultsHelpFormatter
from concurrent.futures import ThreadPoolExecutor, as_completed
from subtitle_utils import parse_subtitle_filename

# highest quality first, not every video has the larger ones
SIZES = ('maxresdefault', 'sddefault', 'hqdefault', 'mqdefault')
SUBTITLE_SUFFIX = '.en.srt'
MAX_TRIES = 4
# characters that have a meaning in URLs, replaced like '/' is in subtitle filenames
REPLACEMENTS = str.maketrans({'?': '？', '#': '＃', '%': '％'})


def download(video_id: str, size: str) -> bytes | None:
	"""Downloads a thumbnail, returns None if the video doesn't have one in this size."""
	for attempt in range(1, MAX_TRIES + 1):
		try:
			with urllib.request.urlopen(f'https://i.ytimg.com/vi/{video_id}/{size}.jpg', timeout=30) as response:
				return response.read()
		except urllib.error.HTTPError as error:
			if error.code == 404:
				return None
			if attempt == MAX_TRIES or (error.code < 500 and error.code != 429):
				raise
		except (urllib.error.URLError, TimeoutError, ConnectionError):
			if attempt == MAX_TRIES:
				raise
		time.sleep(2 ** attempt)


def save_thumbnail(video_id: str, path: str, quality: int) -> str | None:
	"""Saves the best available thumbnail as AVIF, returns the size used or None if there isn't one."""
	for size in SIZES:
		data = download(video_id, size)
		if data:
			# written under another name first, so an interrupted run doesn't leave a broken file behind
			temp_path = f'{path}.part'
			with Image.open(io.BytesIO(data)) as image:
				image.convert('RGB').save(temp_path, 'AVIF', quality=quality, speed=4, max_threads=1)
			os.replace(temp_path, path)
			return size
	return None


def get_thumbnails(json_path: str, subs_path: str, output_path: str, quality: int, workers: int) -> bool:
	with open(json_path, 'r', encoding='utf-8') as f:
		video_ids = [video['id'] for video in json.load(f)]

	# named after the subtitle files, so both always match
	names = {}
	for filename in os.listdir(subs_path):
		if parsed := parse_subtitle_filename(filename):
			names[parsed[1]] = filename.removesuffix(SUBTITLE_SUFFIX).translate(REPLACEMENTS) + '.avif'

	os.makedirs(output_path, exist_ok=True)
	existing = {name[-17:-6]: name for name in os.listdir(output_path) if name.endswith('].avif')}

	missing = []
	failed = []
	for video_id in video_ids:
		if video_id not in names:
			failed.append(f'{video_id}: no subtitle file')
		elif video_id not in existing:
			missing.append(video_id)
		elif existing[video_id] != names[video_id]:
			os.rename(os.path.join(output_path, existing[video_id]), os.path.join(output_path, names[video_id]))
			print(f'Renamed {existing[video_id]} to {names[video_id]}')

	print(f'{len(missing)} of {len(video_ids)} thumbnails to download')

	with ThreadPoolExecutor(workers) as pool:
		futures = {
			pool.submit(save_thumbnail, video_id, os.path.join(output_path, names[video_id]), quality): video_id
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


if __name__ == '__main__':
	parser = argparse.ArgumentParser(formatter_class=ArgumentDefaultsHelpFormatter, description='Downloads the best available thumbnail for every video in videos.json and converts it to AVIF. Skips existing thumbnails.')
	parser.add_argument('--json-path', type=str, default='../assets/videos.json', help='Path to videos.json.')
	parser.add_argument('--subs-path', type=str, default='../assets/subtitles', help='Path to subtitle files.')
	parser.add_argument('--output-path', type=str, default='../assets/images/thumbnails', help='Path to save thumbnails to.')
	parser.add_argument('--quality', type=int, default=60, help='AVIF quality (0-100).')
	parser.add_argument('--workers', type=int, default=6, help='Number of simultaneous downloads.')
	args = parser.parse_args()

	if not get_thumbnails(args.json_path, args.subs_path, args.output_path, args.quality, args.workers):
		sys.exit(1)
