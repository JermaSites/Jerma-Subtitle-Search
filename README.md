### Subtitles

Subtitles are obtained using [a Python package](/src/scripts/README.md).
Videos get transcribed using [Scribe v3](https://elevenlabs.io/speech-to-text) into [SRT](https://en.wikipedia.org/wiki/SubRip) subtitles, and [yt-dlp](https://github.com/yt-dlp/yt-dlp) is used for getting info about them and downloading audio when needed.
Subtitle files are named `<video title> [<YouTube ID>].en.srt` (with `/` replaced by `⧸`), and info about each video is stored in [videos.json](/src/assets/videos.json).

New and changed subtitles get added to the search database by [another script](/src/scripts/sync-d1.ts).

The Python script also supports downloading manually added/YouTube's auto-generated subtitles, and optionally only transcribing videos which don't have subtitles available.

<details>
<summary>Read More</summary>

Initially used YouTube's auto-generated subtitles, but far too many videos either didn't have them available or had [censored](https://support.google.com/youtube/thread/70343381/new-default-setting-for-automatic-captions-uses-to-better-avoid-mistakes) swears.

Tried using [OpenAI's Whisper](https://github.com/openai/whisper) next, but after transcribing a bunch of videos with it I realized it kinda sucks in some aspects.
It hallucinated a lot, especially during sections with no speech.
Timestamps were incorrect on some transcriptions, and the first timestamp would always start at zero seconds, which was normally wrong.
It's also pretty slow, especially if you use some of the bigger models.

Switching to [WhisperX](https://github.com/m-bain/whisperX) (large-v3) _mostly_ solved the aforementioned problems.
However, it's still far from perfect and does have some [limitations](https://github.com/m-bain/whisperX/tree/49161922461871e6732fbe1aeb20fc1d4cccc9df#limitations-%EF%B8%8F).
Most of the current subtitles were made with it, and it can still be used to [transcribe locally](/src/scripts/README.md#whisperx).

New videos are transcribed with Scribe v3, which is more accurate and doesn't need a GPU, since it's hosted.

</details>

### Webpage

Uses [Vue](https://vuejs.org) with [VueUse](https://vueuse.org), [vue-virtual-scroller](https://github.com/Akryum/vue-virtual-scroller) and [lite-youtube-embed](https://github.com/paulirish/lite-youtube-embed).
Searching is done with [Cloudflare Workers](/src/server) using [D1](https://developers.cloudflare.com/d1)'s full-text search.
Vector search uses [Vectorize](https://developers.cloudflare.com/vectorize) to find the segments closest in meaning to a description.

Thanks to [@pauleks](https://github.com/pauleks) for hosting the [previous search server](https://github.com/JermaSites/Jerma-Subtitle-Search-Server)!

<p align='center'>
    <picture>
        <img src='src/assets/images/screenshot.avif' alt='screenshot of webpage search results for the query: "on GitHub"'>
    </picture>
</p>

Wildcard characters (*) can be used in searches to match zero or more of any character.

#### Running Locally

```bash
# https://viteplus.dev
git clone https://github.com/JermaSites/Jerma-Subtitle-Search.git
cd Jerma-Subtitle-Search
vp install
vp run sync:d1
vp run dev:server --local
vp dev
```

#### Contributing

If you'd like to contribute have a look at [the contributing guide](/CONTRIBUTING.md).

<p align='center'>
    <picture>
        <img src='src/assets/images/jermaHeart.avif' alt='jermaHeart Twitch Emote' width='56' height='56' />
    </picture>
</p>

<!--
notes to self:

AVIF conversion:
- ffmpeg -i "x" -map 0 -map 0 -filter:0 "format=yuv420p" -filter:1 "format=yuva444p,alphaextract" -crf 21 "x.avif"
-->
