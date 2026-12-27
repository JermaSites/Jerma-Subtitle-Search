from jerma_subtitles.srt import (
    Cue,
    parse_srt,
    clean_title,
    serialize_srt,
    format_timestamp,
    subtitle_filename,
    parse_subtitle_filename,
)


def test_round_trip():
    cues = [Cue(0, 1.5, 'Hello.'), Cue(3661.007, 3662, 'Two\nlines')]
    parsed = parse_srt(serialize_srt(cues))
    assert [(cue.start, cue.end, cue.text) for cue in parsed] == [(cue.start, cue.end, cue.text) for cue in cues]


def test_parse_is_lenient():
    content = '\ufeff1\r\n00:00:01.500 --> 00:00:02,000\r\nNo blank line after this\r\n2\r\n00:00:03,000 --> 00:00:04,000\r\n5\r\n'
    assert [(cue.start, cue.text) for cue in parse_srt(content)] == [(1.5, 'No blank line after this'), (3, '5')]


def test_format_timestamp():
    assert format_timestamp(36000.9996) == '10:00:01,000'


def test_filenames():
    filename = subtitle_filename('Jerma w/ Ster [Part 2]', '-2TKhGM8194')
    assert filename == 'Jerma w⧸ Ster [Part 2] [-2TKhGM8194].en.srt'
    assert parse_subtitle_filename(filename) == ('Jerma w/ Ster [Part 2]', '-2TKhGM8194')
    assert parse_subtitle_filename('-2TKhGM8194.en.srt') is None


def test_clean_title():
    assert clean_title('Jerma Streams - Bonehold (Reupload)') == 'Bonehold'


def test_keeps_cues_without_duration():
    cues = [Cue(2, 2, 'Second'), Cue(1, 1, 'First')]
    assert parse_srt(serialize_srt(cues)) == cues
