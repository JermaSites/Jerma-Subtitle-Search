from collections import Counter

from jerma_subtitles.srt import Cue
from jerma_subtitles.replacements import refine_cues


def refine(text: str) -> str:
    return '|'.join(cue.text for cue in refine_cues([Cue(i, i + 1, part) for i, part in enumerate(text.split('|'))]))


def test_replacements():
    assert refine('dr. who|dr who') == 'Dr. who|Dr. who'
    assert refine('welcome to twitch tv, jerma 95') == 'welcome to twitch.tv, Jerma985'
    assert refine('I don’t like the colour grey') == "I don't like the color gray"
    assert refine('[Music] hello') == '🎶 hello'


def test_whole_words_only():
    assert refine('bobsled') == 'bobsled'


def test_drops_empty_cues_and_leading_dashes():
    assert refine('- Hello|♪♪|>> Hi') == 'Hello|Hi'
    assert refine_cues([]) == []


def test_counts():
    counts = Counter()
    refine_cues([Cue(0, 1, 'Ohio and ohio')], counts)
    assert counts == {'ohio -> Ohio': 1}
