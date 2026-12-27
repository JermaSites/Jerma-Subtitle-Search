import sys
import argparse
from pathlib import Path

from jerma_subtitles import paths
from jerma_subtitles.transcribers import FatalTranscriptionError

DEFAULT_URLS = [
    'https://youtube.com/playlist?list=PLLZVyAYonIO5Wlrf5-i8iXKmWYl6h0yx9',  # More Jerma content, by me (create an issue if you'd like me to add videos)
]
# other sources that have been used:
# https://youtube.com/channel/UCK3kaNXbB57CLcyhtccV_yw                       Jerma985 channel
# https://www.youtube.com/channel/UC2oWuUSd3t3t5O3Vxp4lgAA                   Jerma Stream Archive channel
# https://youtube.com/playlist?list=PLd4kmFVnghOiWHL8EStIzMXwySWm-7K1f       Jerma Streams in Chronological Order
# https://youtube.com/playlist?list=PLiwPsPm4ewgv5dPbkSRBzjJ4SjAOXXxZH       Jerma animations by Corax
# https://youtube.com/playlist?list=PL9wV0Fmo7N_g5X64TzZUY-eQyoZ4xvAf2       JermAnimated playlist on 2ndJerma
# https://youtube.com/playlist?list=PL9haG0G7kUOiKVQ-Iw7LO7fgQUG3xx2L9       Jerma Deleted Videos / Lost Content
# https://youtube.com/playlist?list=PL_ahY5c4jVEAkFbpd6GniDf8g9pKRYHt-       Borderlands 2 Let's Play w/ Drak
# https://youtube.com/playlist?list=PLLZVyAYonIO5rXV9M7VseHyHbt8E1QkH0       Jerma + Boo
# https://youtube.com/playlist?list=PLLZVyAYonIO6NTJYz4-tIqxmhNZts1KjB       Jerma + Etalyx
# https://youtube.com/playlist?list=PLLZVyAYonIO4lVtFykS1Ap5HcpRWKhI65       Jerma + MLC_St3alth
# https://youtube.com/playlist?list=PLLZVyAYonIO7sNe6fKVMFFEglSyO8wolg       Jerma + Orb
# https://youtube.com/playlist?list=PLLZVyAYonIO6lUcFTWyo6jfcNNvgtM3SZ       Jerma + Shibby
# https://youtube.com/playlist?list=PLLZVyAYonIO6m_Ht96IY82D1E_kPCkvRd       MethodGaming
# https://youtube.com/playlist?list=PLLZVyAYonIO5_xU_blDvwsH4b42EVheOr       Twitter posts
# https://youtube.com/playlist?list=PLLZVyAYonIO48AQs35PshGt3AdwCXGjYg       Tip of the Hats
# https://archive.org/download/jerma-streams-public-domain-movie-night/PUBLIC%20DOMAIN%20MOVIE%20NIGHT%20PART%201.mp4


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError('must be at least 1')
    return number


class HelpFormatter(argparse.ArgumentDefaultsHelpFormatter):
    def _get_help_string(self, action: argparse.Action) -> str | None:
        return action.help if action.default in (None, False) else super()._get_help_string(action)


def fetch(args: argparse.Namespace) -> bool:
    from jerma_subtitles.fetch import Fetcher, fetch_all, print_plan, select_new
    from jerma_subtitles.youtube import list_videos, add_missing_durations
    from jerma_subtitles.replacements import refine_pending
    from jerma_subtitles.transcribers import cloudflare

    videos = select_new(list_videos(args.urls or DEFAULT_URLS, args.cookies), args.limit)
    videos = add_missing_durations(videos, DEFAULT_URLS, args.cookies)

    if args.dry_run:
        price = 0.0
        if args.transcriber == 'cloudflare':
            model = cloudflare.MODELS[args.model or cloudflare.DEFAULT_MODEL]
            price = model.price_per_minute + model.keyterms_price_per_minute * args.keyterms
        print_plan(videos, price)
        return True

    transcriber = None
    if args.prefer_existing and not args.generate_missing:
        pass
    elif videos and args.transcriber == 'cloudflare':
        transcriber = cloudflare.CloudflareTranscriber(args.model or cloudflare.DEFAULT_MODEL, args.keyterms)
    elif videos:
        from jerma_subtitles.transcribers.whisperx import WhisperXTranscriber

        transcriber = WhisperXTranscriber(args.model or 'large-v3', args.device, args.compute_type, args.batch_size)

    print_plan(videos, transcriber.price_per_minute if transcriber else 0)
    fetcher = Fetcher(
        transcriber,
        args.subtitles_dir,
        args.videos_json,
        args.audio_dir,
        cookies=args.cookies,
        prefer_existing=args.prefer_existing,
        keep_audio=args.keep_audio,
        force_download=args.force_download,
    )
    succeeded = fetch_all(fetcher, videos)
    refine_pending(args.subtitles_dir)
    return succeeded


def refine(args: argparse.Namespace) -> bool:
    from jerma_subtitles.replacements import refine_pending

    refine_pending(args.subtitles_dir)
    return True


def update_videos(args: argparse.Namespace) -> bool:
    from jerma_subtitles.youtube import get_info, list_videos
    from jerma_subtitles.videos_json import add_entry, build_entry, missing_ids

    succeeded = True
    for video_id in missing_ids(args.videos_json, args.subtitles_dir):
        try:
            [video] = list_videos([f'https://www.youtube.com/watch?v={video_id}'], args.cookies)
            add_entry(args.videos_json, build_entry(get_info(video, args.cookies)))
            print(f'Added {video_id}')
        except Exception as e:
            succeeded = False
            print(f'{video_id}: {e}', file=sys.stderr)
    return succeeded


def detect_hallucinations(args: argparse.Namespace) -> bool:
    from jerma_subtitles.hallucinations import review_hallucinations

    review_hallucinations(args.subtitles_dir, args.videos_json, args.ignored_log, args.audio_dir, args.media_player)
    return True


def thumbnails(args: argparse.Namespace) -> bool:
    from jerma_subtitles.thumbnails import get_thumbnails

    return get_thumbnails(args.videos_json, args.subtitles_dir, args.output_dir, args.quality, args.workers)


def build_parser() -> argparse.ArgumentParser:
    from jerma_subtitles.transcribers.cloudflare import MODELS, DEFAULT_MODEL

    parser = argparse.ArgumentParser(prog='subtitles', description='Subtitle pipeline for Jerma Subtitle Search.')
    commands = parser.add_subparsers(title='commands', required=True, metavar='<command>')

    def add_command(name: str, function, description: str, *shared: argparse.ArgumentParser) -> argparse.ArgumentParser:
        command = commands.add_parser(
            name, help=description, description=description, parents=shared, formatter_class=HelpFormatter
        )
        command.set_defaults(function=function)
        return command

    subtitles = argparse.ArgumentParser(add_help=False)
    subtitles.add_argument('--subtitles-dir', type=Path, default=paths.SUBTITLES_DIR, help='directory with .srt files')
    videos = argparse.ArgumentParser(add_help=False)
    videos.add_argument('--videos-json', type=Path, default=paths.VIDEOS_JSON, help='path to videos.json')
    cookies = argparse.ArgumentParser(add_help=False)
    cookies.add_argument(
        '--cookies',
        type=Path,
        help='Netscape formatted cookie file, can be obtained with: yt-dlp --cookies-from-browser firefox --cookies cookies.txt',
    )
    audio = argparse.ArgumentParser(add_help=False)
    audio.add_argument('--audio-dir', type=Path, default=paths.AUDIO_DIR, help='directory for downloaded audio')

    command = add_command('fetch', fetch, 'Get subtitles for new videos.', subtitles, videos, cookies, audio)
    command.add_argument(
        'urls',
        nargs='*',
        metavar='url',
        help='videos, playlists or channels (default: the playlists in cli.py)',
    )
    command.add_argument(
        '--dry-run', action='store_true', help='only show which videos are new and what they would cost'
    )
    command.add_argument('--limit', type=positive_int, help='maximum number of new videos to process')
    command.add_argument(
        '--transcriber',
        choices=('cloudflare', 'whisperx'),
        default='cloudflare',
        help='use a hosted model or WhisperX on this machine',
    )
    command.add_argument(
        '--model',
        help=f'Cloudflare: {", ".join(MODELS)}. WhisperX: any Whisper model. (default: {DEFAULT_MODEL} / large-v3)',
    )
    command.add_argument(
        '--keyterms',
        action=argparse.BooleanOptionalAction,
        default=True,
        help='help hosted models recognize the names in data/keyterms.txt, costs extra',
    )
    command.add_argument(
        '--force-download', action='store_true', help='download audio even if the model can get it from YouTube itself'
    )
    command.add_argument(
        '--keep-audio', action='store_true', help='keep downloaded audio, detect-hallucinations can play it'
    )
    command.add_argument(
        '--prefer-existing', action='store_true', help="use YouTube's captions instead of transcribing"
    )
    command.add_argument(
        '--generate-missing',
        action=argparse.BooleanOptionalAction,
        default=True,
        help='with --prefer-existing: transcribe videos without captions',
    )
    whisperx = command.add_argument_group('WhisperX options')
    whisperx.add_argument('--device', choices=('cuda', 'cpu'), default='cuda', help='run on the GPU or CPU')
    whisperx.add_argument(
        '--compute-type', choices=('float16', 'float32', 'int8'), default='float16', help='use int8 on the CPU'
    )
    whisperx.add_argument('--batch-size', type=int, default=8, help='lower this if you run out of VRAM')

    add_command('refine', refine, "Apply the replacements to subtitles that haven't been refined yet.", subtitles)
    add_command(
        'update-videos',
        update_videos,
        "Add subtitles that aren't in videos.json yet to it.",
        subtitles,
        videos,
        cookies,
    )

    command = add_command(
        'detect-hallucinations',
        detect_hallucinations,
        'Find likely Whisper hallucinations and open them in VSCode.',
        subtitles,
        videos,
        audio,
    )
    command.add_argument(
        '--ignored-log',
        type=Path,
        default=paths.IGNORED_HALLUCINATIONS_LOG,
        help='file to log ignored hallucinations in',
    )
    command.add_argument(
        '--media-player', default='vlc', help='media player executable, needs to support file:/// URLs and --start-time'
    )

    command = add_command('thumbnails', thumbnails, 'Download missing thumbnails as AVIF.', subtitles, videos)
    command.add_argument(
        '--output-dir', type=Path, default=paths.THUMBNAILS_DIR, help='directory to save thumbnails to'
    )
    command.add_argument('--quality', type=int, default=60, help='AVIF quality (0-100)')
    command.add_argument('--workers', type=int, default=6, help='number of simultaneous downloads')
    return parser


def main():
    args = build_parser().parse_args()
    try:
        succeeded = args.function(args)
    except FatalTranscriptionError as e:
        sys.exit(f'Error: {e}')
    if not succeeded:
        sys.exit(1)
