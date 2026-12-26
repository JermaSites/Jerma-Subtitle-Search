import os
import re
import json
import argparse
import subprocess
import webbrowser
from pathlib import Path
from argparse import ArgumentDefaultsHelpFormatter
from subtitle_utils import parse_subtitle_filename, read_srt

class Hallucination:
	def __init__(self, second: float, filename: str, line_number: int, url: str, reason: str):
		self.second = second
		self.filename = filename
		self.line_number = line_number
		self.url = url
		self.reason = reason

	def __str__(self):
		return f'{self.reason}: {self.filename} at second {self.second}'

def parse_duration(duration_str: str) -> int:
	"""Parse a duration string from 'HH:MM:SS', 'MM:SS', or 'SS' formats into total seconds."""
	parts = duration_str.split(':')
	parts = [int(part) for part in parts]

	if len(parts) == 3:
		hours, minutes, seconds = parts
	elif len(parts) == 2:
		hours = 0
		minutes, seconds = parts
	elif len(parts) == 1:
		hours, minutes, seconds = 0, 0, parts[0]
	else:
		return 0

	return hours * 3600 + minutes * 60 + seconds

def detect_hallucinations(directory: str, json_path: str, ignored_log: str):
	hallucinations = []
	max_line_length = 500
	line_repeat_threshold = 10 # lowering this exponentially increases the number of detections
	ignored_hallucinations = set()
	long_repetition_pattern = re.compile(r'(.)\1{14,}')

	if os.path.exists(ignored_log):
		with open(ignored_log, 'r', encoding='utf-8') as log_file:
			ignored_hallucinations = set(log_file.read().splitlines())

	with open(json_path, 'r', encoding='utf-8') as f:
		video_info = {entry['id']: entry for entry in json.load(f)}

	def add(hallucination: Hallucination):
		if str(hallucination) not in ignored_hallucinations:
			hallucinations.append(hallucination)

	for filename in sorted(os.listdir(directory)):
		parsed_filename = parse_subtitle_filename(filename)
		if not parsed_filename:
			continue

		stored_info = video_info.get(parsed_filename[1])
		if stored_info:
			video_seconds = parse_duration(stored_info['duration'])
			video_url = f'https://youtube.com/watch?v={stored_info["id"]}'
		else:
			video_seconds = 0
			video_url = 'N/A'
			print(f'Info not found for: {filename}')

		repeat_count = 1
		previous_text = None

		for cue in read_srt(os.path.join(directory, filename)):
			second = cue.start
			current_text = cue.text

			if current_text == previous_text:
				repeat_count += 1
			else:
				repeat_count = 1

			if repeat_count == line_repeat_threshold:
				# cues take at least 4 lines in an .srt, so point at the first repeated cue's text
				add(Hallucination(second, filename, cue.line - (line_repeat_threshold - 1) * 4, video_url, 'Line repeated'))
			previous_text = current_text

			if len(current_text) > max_line_length:
				add(Hallucination(second, filename, cue.line, video_url, 'Line exceeds max char count'))

			if long_repetition_pattern.search(current_text):
				add(Hallucination(second, filename, cue.line, video_url, 'Long repetition of the same character'))

			if re.search(r'[^\x00-\x7F]', current_text):
				add(Hallucination(second, filename, cue.line, video_url, 'Non-ASCII character'))

			if second > video_seconds:
				add(Hallucination(second, filename, cue.line, video_url, 'Timestamp longer than video duration'))

			if any(phrase in current_text.lower() for phrase in ['italics']):
				add(Hallucination(second, filename, cue.line, video_url, 'Phrase prone to hallucinations'))

			# probably only worth implementing after all other detections are resolved
			# if a set amount of lines appear within a set amount of seconds:
			#     add(Hallucination(second, filename, cue.line, video_url, 'Rapid lines'))

	return hallucinations

def find_corresponding_audio_file(subtitle_filename: str, path: str):
	if not os.path.exists(path):
		print(f'Processed directory does not exist: {path}')
		return None

	parsed_filename = parse_subtitle_filename(subtitle_filename)
	if not parsed_filename:
		return None

	audio_extensions = ['.mp3', '.mp4', '.m4a', '.mkv', '.opus', '.webm']

	files_in_dir = os.listdir(path)

	for ext in audio_extensions:
		audio_file = parsed_filename[1] + ext
		if audio_file in files_in_dir:
			return os.path.join(path, audio_file)
	return None

if __name__ == '__main__':
	parser = argparse.ArgumentParser(formatter_class=ArgumentDefaultsHelpFormatter, description='Detects Whisper hallucinations in a directory of .srt files.')
	parser.add_argument('--directory', type=str, default='../assets/subtitles', help='Directory containing .srt files.')
	parser.add_argument('--json-path', type=str, default='../assets/videos.json', help='Path to videos.json.')
	parser.add_argument('--ignored-log', type=str, default='ignored_hallucinations.txt', help='File to log ignored hallucinations in.')
	parser.add_argument('--media-player-path', type=str, default='vlc', help='Path to media player executable. Needs to support passing file:/// URLs and --start-time argument.')
	args = parser.parse_args()

	print('Processing files...')
	hallucinations = detect_hallucinations(args.directory, args.json_path, args.ignored_log)
	print(f'Detected {len(hallucinations)} hallucinations')

	for hallucination in hallucinations:
		print(
			f'\n{"="*40}\n'
			f'Reason      : {hallucination.reason}\n'
			f'File        : {hallucination.filename}\n'
			f'Line Number : {hallucination.line_number}\n'
			f'Timestamp   : {hallucination.second} seconds\n'
			f'{"="*40}\n'
		)

		subprocess.run(['code', '-g', f'{os.path.join(args.directory, hallucination.filename)}:{hallucination.line_number}'])

		open_second = max(0, hallucination.second - 10)
		audio_file = find_corresponding_audio_file(hallucination.filename, os.path.join(args.directory, 'processed'))
		if audio_file:
			print(f'Opening audio file: {audio_file}')
			media_player = subprocess.Popen([args.media_player_path, Path(audio_file).resolve().as_uri(), f'--start-time={open_second}'])
		else:
			webbrowser.open(f'{hallucination.url}&t={int(open_second)}s')

		decision = input('Ignore this hallucination? (y/n) ').strip().lower()
		if decision == 'y':
			with open(args.ignored_log, 'a', encoding='utf-8') as log_file:
				log_file.write(str(hallucination) + '\n')

		if audio_file:
			media_player.kill()
