import os
import re
import sys
import json
import shutil
import argparse
from datetime import datetime
from argparse import ArgumentDefaultsHelpFormatter
from dateutil.parser import parse as parse_date, ParserError

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from subtitle_utils import clean_title, parse_subtitle_filename

def write_json(subs_path: str, output_path: str):
	"""Adds an entry to videos.json for every subtitle file that doesn't have one yet, using the video's <id>.info.json from yt-dlp."""
	date_pattern = re.compile(r'str?eamed\/recorded on (.*?)\)|Streamed (.*?)$')
	seperator_pattern = re.compile(r'[- _]+')
	stream_title_pattern = re.compile(r'stream was "(.*?)"')
	year_estimate_pattern = re.compile(r'\d{4}(?:[\s-]+\d{4})?')
	thumbnail_sqp_pattern = re.compile(r'\?sqp=.*')

	processed_dir = os.path.join(subs_path, 'processed')
	os.makedirs(processed_dir, exist_ok=True)
	os.makedirs(os.path.dirname(output_path), exist_ok=True)

	entries = []
	if os.path.exists(output_path):
		with open(output_path, 'r', encoding='utf-8') as f:
			entries = json.load(f)

	known_ids = {entry['id'] for entry in entries}

	for filename in sorted(os.listdir(subs_path)):
		parsed_filename = parse_subtitle_filename(filename)
		if not parsed_filename:
			continue

		video_id = parsed_filename[1]
		if video_id in known_ids:
			continue

		info_filename = f'{video_id}.info.json'
		info_path = os.path.join(subs_path, info_filename)

		if not os.path.exists(info_path):
			print(f'No info file for {filename}.')
			continue

		try:
			with open(info_path, 'r', encoding='utf-8') as f:
				data = json.load(f)

			title_match = stream_title_pattern.search(data['description'])
			stream_title = title_match.group(1) if title_match else None
			if stream_title == '???':
				stream_title = None

			date_match = date_pattern.search(data['description'])
			stream_date = None
			if date_match:
				stream_date = date_match.group(1) or date_match.group(2)

			if stream_date:
				try:
					stream_date = stream_date.replace('Novmeber', 'November')
					stream_date = parse_date(stream_date, yearfirst=False, dayfirst=False, fuzzy=True).strftime('%Y-%m-%d')
				except ParserError:
					stream_date = None

			if not stream_date:
				year_match = year_estimate_pattern.search(data['description'])
				if year_match:
					stream_date = seperator_pattern.sub('-', year_match.group(0))

			if stream_date and (int(stream_date[0:4]) < 2010 or int(stream_date[0:4]) > datetime.now().year):
				stream_date = None

			entries.append({
				'id': data['id'],
				'title': clean_title(data['title']),
				'duration': data['duration_string'],
				'thumbnail': thumbnail_sqp_pattern.sub('', data['thumbnail']),
				'upload_date': parse_date(data['upload_date'], yearfirst=True).strftime('%Y-%m-%d'),
				'stream_title': stream_title,
				'stream_date': stream_date
			})
			known_ids.add(video_id)
		except KeyError as e:
			print(f'{info_filename} is missing key {e}.')

		shutil.move(info_path, os.path.join(processed_dir, info_filename))

	entries.sort(key=lambda entry: (entry['upload_date'], entry['title']))

	with open(output_path, 'w', encoding='utf-8', newline='\n') as f:
		json.dump(entries, f, indent='\t', ensure_ascii=False)
		f.write('\n')

if __name__ == '__main__':
	parser = argparse.ArgumentParser(formatter_class=ArgumentDefaultsHelpFormatter, description='Adds info about new videos to videos.json.')
	parser.add_argument('--json-path', type=str, default='../../assets/videos.json', help='Path to videos.json.')
	parser.add_argument('--subs-path', type=str, default='../../assets/subtitles', help='Path to subtitle files.')
	args = parser.parse_args()

	print('\nUpdating videos.json...')
	write_json(args.subs_path, args.json_path)
