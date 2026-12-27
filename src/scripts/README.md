# Scripts

`jerma_subtitles` is the Python package that gets subtitles for videos. The TypeScript files next to it are used by the site and the search server: `sync-d1.ts` fills the search database, `vite-*.ts` are Vite plugins.

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run commands from this directory with `uv run subtitles <command>`. uv installs everything else by itself. Add `--help` to a command to see all of its options.

[FFmpeg](https://ffmpeg.org) is only needed when audio gets downloaded, and [Deno](https://deno.com), [Bun](https://bun.sh) or [Node.js](https://nodejs.org) for downloading from YouTube.

## Commands

### fetch

Gets subtitles for videos that aren't in [downloaded.txt](data/downloaded.txt) yet, fixes common mistakes and updates `videos.json`.

```bash
uv run subtitles fetch --dry-run              # only show what's new and what it would cost
uv run subtitles fetch                        # default playlists
uv run subtitles fetch --limit 3              # only the first 3 new videos
uv run subtitles fetch <url>                  # specific videos, playlists or channels
```

The [Get subtitles workflow](/.github/workflows/get-subtitles.yml) runs this on GitHub's own runners.

#### Hosted models (default)

Needs `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` (with the _Workers AI Read_ permission) in the environment.

| `--model`                | Price per hour | With key terms | Notes                                                                 |
| ------------------------ | -------------- | -------------- | --------------------------------------------------------------------- |
| `scribe-v3` (default)    | $0.20          | $0.25          | Gets videos from YouTube by itself, so downloading is only a fallback |
| `universal-3.5-pro`      | $0.21          | $0.26          |                                                                       |
| `whisper-large-v3-turbo` | $0.03          |                | The first ~3.5 hours per day are free. Least accurate                 |

The first two need prepaid [AI Gateway credits](https://developers.cloudflare.com/ai-gateway/features/unified-billing/#load-credits). Key terms ([keyterms.txt](data/keyterms.txt) and the video's title) help the model recognize names, `--no-keyterms` turns them off.

Scribe's YouTube downloads fail randomly, so they're retried a few times. If that doesn't help, the audio is downloaded and sent in parts. YouTube often blocks downloads from servers (_Sign in to confirm you're not a bot_), then `--cookies` can help. This can get the account flagged, so use a throwaway one.

#### WhisperX

Transcribes on this machine, which needs a decent NVIDIA GPU (or a lot of patience with `--device cpu --compute-type int8`):

```bash
uv run --extra local subtitles fetch --transcriber whisperx
```

The installed PyTorch doesn't support GPUs older than the RTX 20 series. For those, run `uv sync --extra local` and `uv pip install torch==2.8.0 torchaudio==2.8.0 torchvision==0.23.0 --torch-backend cu126` first, and use `uv run --no-sync`.

### refine

Applies the [replacement lists](data/replacements) to subtitles that aren't in [refined_subtitles.txt](data/refined_subtitles.txt) yet. `fetch` already does this, so it's only useful after adding subtitles by hand.

### update-videos

Adds videos that have subtitles but aren't in `videos.json` yet, also for subtitles that were added by hand.

### detect-hallucinations

Finds lines that Whisper probably made up, and opens them in VSCode together with the video at that moment. Plays local audio instead if it was downloaded with `fetch --force-download --keep-audio`.

### thumbnails

Downloads the best available thumbnail for every video that doesn't have one, and converts it to AVIF.

## Development

```bash
uv run ruff check --fix
uv run ruff format
uv run pytest
```

- `jerma_subtitles/cli.py`: commands, their options and the default playlists
- `jerma_subtitles/fetch.py`: what happens to a new video, step by step
- `jerma_subtitles/transcribers/`: hosted models (`cloudflare.py`), WhisperX, and splitting transcriptions into subtitles (`cues.py`)
- `data/`: replacement lists, key terms and logs of processed videos
