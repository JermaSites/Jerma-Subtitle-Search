import os
import logging
import warnings
from pathlib import Path

from jerma_subtitles.srt import Cue
from jerma_subtitles.transcribers import TranscriptionError, FatalTranscriptionError

MAX_TRIES = 3


class WhisperXTranscriber:
    accepts_youtube_urls = False
    price_per_minute = 0.0

    def __init__(
        self, model: str = 'large-v3', device: str = 'cuda', compute_type: str = 'float16', batch_size: int = 8
    ):
        os.environ.setdefault('TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD', 'true')  # pyannote's checkpoints need this
        warnings.simplefilter('ignore')
        logging.getLogger('speechbrain.utils.quirks').setLevel(logging.WARNING)
        logging.getLogger('pytorch_lightning.utilities.migration.utils').setLevel(logging.WARNING)
        try:
            import whisperx
        except ImportError as e:
            raise FatalTranscriptionError(f'{e}. Run with: uv run --extra local subtitles ...') from e

        self.whisperx = whisperx
        self.device = device
        self.batch_size = batch_size
        self.model = whisperx.load_model(model, device=device, compute_type=compute_type, language='en')
        self.align_model, self.align_metadata = whisperx.load_align_model(language_code='en', device=device)

    def transcribe_url(self, url: str, duration: float, keyterms: list[str]) -> list[Cue]:
        raise NotImplementedError

    def transcribe_file(self, path: Path, keyterms: list[str]) -> list[Cue]:
        audio = self.whisperx.load_audio(str(path))
        segments = self._transcribe(audio)
        aligned = self.whisperx.align(
            segments, self.align_model, self.align_metadata, audio, self.device, return_char_alignments=False
        )
        return [Cue(segment['start'], segment['end'], segment['text'].strip()) for segment in aligned['segments']]

    def _transcribe(self, audio) -> list[dict]:
        batch_size = self.batch_size
        failures = 0
        while True:
            try:
                result = self.model.transcribe(audio, batch_size=batch_size, chunk_size=10, print_progress=True)
                return result['segments']
            except Exception as e:
                print(f'{type(e).__name__}: {e}')
                if 'out of memory' in str(e) and batch_size > 1:
                    batch_size -= 1
                    print(f'Lowering batch size to {batch_size}')
                    continue
                failures += 1
                if failures == MAX_TRIES:
                    raise TranscriptionError(f'WhisperX failed {MAX_TRIES} times') from e
                print('Retrying...')
