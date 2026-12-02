# AI-ML-HoneyVig Desktop Studio V1

A Windows desktop application for browsing posts from **https://ai-ml-honeyvig.blogspot.com/**, loading a single Blogger article by URL, speaking or saving narration audio, generating randomized tutorial-card videos with or without a selected PNG/JPG, and drafting comments based on the selected post.

## Main features

### 1. Posts & Article
- Fetches Blogger posts from the public Blogger JSON/Atom feed.
- Paginates through the feed (up to 5,000 posts per refresh) rather than assuming only the latest page.
- Displays post title and publication date.
- Load the selected post into an editable article/narration text area.
- Load a specific Blogspot article URL directly.
- Paste or type your own script when you do not want to use a blog post.
- Save edited article text as TXT.

### 2. Speak & Create Video
- Uses installed Windows voices through `pyttsx3`.
- Choose a detected voice and speaking rate.
- Speak the current article/script.
- Save narration as WAV.
- Optionally use an audio file already on the computer.
- Generate a randomized 16:9 or 9:16 tutorial video.
- Use a selected PNG/JPG/WEBP image, or uncheck the image option to create the video without an image.
- Randomizes the visual color theme and card appearance while keeping selected article excerpts in their original reading order.
- Produces MP4 with H.264 video, optional AAC narration, and a soft subtitle track.
- Saves a separate SRT file and the scene PNGs used in the video.

### 3. Comment Studio
- Uses the selected post title and article content as context.
- Add your own notes or text to incorporate in the comment.
- Generate a local draft in Random, Thoughtful, Question, Appreciative, Practical or Technical style.
- Optional Ollama integration (`http://localhost:11434`) for a locally generated comment.
- Edit, copy or save the result.
- **The application does not post comments to Blogger.** You review and post manually.

### 4. Settings & Activity
- Choose a local output folder.
- View task messages in the activity log.

## Windows installation

1. Extract this ZIP to a writable folder, for example:
   `C:\AI_ML_HoneyVig_Desktop_Studio_V1`
2. Install Python 3.10 or newer. Python with Tcl/Tk support is required for the desktop interface.
3. Double-click `INSTALL.bat` once.
4. Double-click `run.bat` to start the app.

You can also double-click `INSTALL_AND_RUN.bat` to install missing packages and start the app.

The video renderer uses `imageio-ffmpeg`, which supplies an FFmpeg executable. A separate FFmpeg installation is normally not required.

## Optional Ollama comments

Install Ollama, start its local service, and pull a model, for example:

```bat
ollama pull llama3.2
```

In Comment Studio, select **Use local Ollama AI** and enter the exact model name installed on your computer. If Ollama is unavailable, turn this option off to use the built-in local comment templates.

## Usage

1. Open the app and click **Fetch all posts**.
2. Select a post in the left-hand list, then click **Load selected post**.
3. Or paste a specific article URL into **Load a specific article** and click **Load URL**.
4. Edit the article text if needed.
5. Open **Speak & Create Video** to speak the text or save narration as WAV.
6. To create a video, choose whether to use a PNG/JPG image, choose landscape or vertical format, decide whether to include narration, and click **Generate random video MP4**.
7. Open **Comment Studio** to add supplied context and generate an editable comment draft.

## Output

By default, generated files are saved under the project's `output` folder. You can choose a different location in Settings & Activity. A video job creates:

- `.mp4` — rendered video
- `.srt` — subtitle file / subtitle track source
- `<video>_assets/scene_*.png` — individual video cards used for the render
- `_narration.wav` — generated narration when TTS is used for the video

## Notes and limitations

- Blog retrieval requires internet access and the Blogger public feed to be enabled. Private/restricted blogs cannot be fetched without additional authentication (not included).
- A feed refresh fetches up to 5,000 entries in pages. This practical cap can be raised in `blog_reader.py` (`max_posts`) if required.
- A specific URL loader currently supports public Blogger/Blogspot pages only.
- TTS quality and available voices depend on Windows speech voices installed on the PC. If no voice is available, install a Windows speech voice in Settings > Time & language > Speech, or choose/import an audio recording.
- For long articles, the video uses up to 12 excerpt cards. It does not claim to display every word of a very long article; the narration can still read the complete text.
- Randomization changes theme and layout styling, not the factual content. Extracts remain in the original article order.
- Imported MP3/M4A audio duration is estimated from the text length; for best subtitle timing, use the WAV narration created by the app.
- Generated comments are drafts. Always review them for accuracy and tone before posting. No automatic commenting, voting, or blog interaction is performed.
- No Blogger, Google, YouTube or external AI account credentials are required for the core application.

## Project files

- `app.py` — Tkinter desktop interface
- `blog_reader.py` — Blogger feed and article extraction
- `speech.py` — Windows text-to-speech
- `media.py` — scene card, subtitles and FFmpeg rendering
- `comments.py` — local comment templates and optional Ollama connection
- `requirements.txt` — Python dependencies
- `INSTALL.bat`, `run.bat`, `INSTALL_AND_RUN.bat` — Windows launchers

## Test suite

Run:

```bat
python -m unittest discover -s tests -v
```

This tests text splitting, comment generation, feed URL normalization, SRT generation and scene-card creation. It does not make a live blog request or test Windows voice output on a non-Windows machine.
