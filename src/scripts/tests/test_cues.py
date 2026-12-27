from jerma_subtitles.transcribers.cues import MAX_CHARACTERS, Word, merge_chunks, words_to_cues


def words(text: str, start: float = 0) -> list[Word]:
    return [Word(word, start + i, start + i + 0.5) for i, word in enumerate(text.split())]


def texts(cues) -> list[str]:
    return [cue.text for cue in cues]


def test_splits_into_sentences():
    cues = words_to_cues(words('Hello there. How are you? Good!'))
    assert texts(cues) == ['Hello there.', 'How are you?', 'Good!']
    assert (cues[1].start, cues[1].end) == (2, 4.5)


def test_does_not_split_inside_sentences():
    assert texts(words_to_cues(words('Mr. Green and B. F. Bugleberry... are here.'))) == [
        'Mr. Green and B. F. Bugleberry... are here.'
    ]


def test_splits_at_long_pauses():
    assert texts(words_to_cues([*words('wait what'), *words('oh no', 10)])) == ['wait what', 'oh no']


def test_splits_long_sentences():
    sentence = 'so go pop some popcorn and go get yourself really comfortable, ' * 5
    cues = words_to_cues(words(sentence))
    assert ' '.join(texts(cues)) == sentence.strip()
    assert all(len(cue.text) <= MAX_CHARACTERS for cue in cues)
    assert cues[0].text.endswith(',')


def test_no_words():
    assert words_to_cues([]) == []


def test_merge_chunks():
    everything = words(' '.join(str(i) for i in range(20)))
    first = [word for word in everything if word.end <= 15]
    second = [Word(word.text, word.start - 10 + 0.04, word.end - 10 + 0.04) for word in everything if word.start >= 10]
    merged = merge_chunks([(0, first), (10, second)], overlap=5)
    assert [word.text for word in merged] == [str(i) for i in range(20)]


def test_merge_chunks_with_silence():
    merged = merge_chunks([(0, []), (10, words('hello')), (20, [])], overlap=5)
    assert merged == [Word('hello', 10, 10.5)]
