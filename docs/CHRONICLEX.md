# ChronicleX production system

The original `ChronicleX render (manual)` preview, `blender.yml`, archived system ZIP, and
the original Blender test scripts are preserved. The reusable `chroniclex/` modules are
also present in the checkout so new renders do not need to extract or overwrite files.

## Workflows

- **ChronicleX animation benchmark** (`.github/workflows/chroniclex-benchmark.yml`) is
  manual-only. It renders a short two-character underwater discovery animation, then
  produces a 1080 x 1920 MP4, a lower-resolution preview, captions, a contact sheet,
  metadata, and the inspectable `.blend` scene.
- **ChronicleX complete animated video** (`.github/workflows/chroniclex-final.yml`) is
  manual-only. Upload the narration file to the repository first, then provide its
  repository-relative path (for example `input/narration.wav`). A dispatch form cannot
  upload binary files. Matching script and JSON shot manifest paths are optional.

The full workflow probes the actual narration duration, runs local CPU speech recognition
when no script is supplied (and for timing when one is), aligns the script to recognized
word times, plans shots at sentence and subject transitions, creates readable SRT cues,
and renders independent 180-frame batches. Each successful batch is an artifact. If a
batch fails, use **Re-run failed jobs** so successful batches are reused; final assembly
only runs after every batch succeeds. FFmpeg muxes narration, optional music/effects and
captions, then metadata and frame checks validate the MP4 before it is uploaded.

The defaults are 1080 x 1920, 30 fps, CPU Cycles, and 16 samples. The workflow records
available CPU and memory resources and never assumes a GPU. Cycles uses
OpenImageDenoise when the Blender 5.3.1 pip-bpy build reports that it is available; if
it is absent, the logs warn that renders are not denoised. The final artifact is
retained for 14 days; batch and plan artifacts are retained for 7 days.

### Animation benchmark performance and retry behavior

The previous benchmark rendered 238 frames twice: first at 540 x 960, then again at
1080 x 1920 with 16 Cycles samples. Its first Actions attempt hit the 180-minute job
timeout; a later attempt was cancelled while the full-resolution pass was still
progressing at roughly 22.5 seconds per frame. The bottleneck was repeated CPU
path-tracing at delivery resolution, not a stuck frame.

The revised benchmark builds one 720 x 1280 source render at 12 fps and four Cycles
samples with denoising, then splits its 5-10 second timeline into independent 24-frame
jobs. FFmpeg derives both delivery sizes and interpolates to 30 fps from that one render.
Each batch has its own 30-minute timeout and artifact; a failed-job rerun restores that
batch's earlier frames and skips completed ones. The first complete revised Actions run
produced all 92 source frames and both MP4s in about 9 minutes 42 seconds, with batch
render times between 2 and 7 minutes. Its first visual inspection exposed a rig-parent
transform bug: flat character shapes lost their scale/rotation and joint strokes used
world coordinates as local coordinates. The rig now updates transforms before parenting,
keeps limb strokes in joint-local coordinates, and smoke-checks that the head is a flat,
correctly sized 2D shape. The corrected Actions run completed in 8 minutes 47 seconds:
all 92 source frames rendered across four batches, and the 230-frame 1080 x 1920, 30 fps
MP4 passed resolution, frame-rate, frame-count, audio-track, and duration checks. The
final MP4 and contact sheet were inspected; the white outlined characters are visible
inside the animated underwater wreck set, with walking, reaching, changing expressions,
fish and bubbles. The delivery resolution is upscaled from 720 x 1280 source frames.

To run it, open **Actions** → **ChronicleX animation benchmark** → **Run workflow**.
When the run succeeds, download the `chroniclex-animation-benchmark` artifact for the
preview, final MP4, contact sheet, captions, metadata, and `.blend` project.

## Start a production

1. Add narration as WAV, MP3, M4A, AAC, FLAC, or OGG in the repository. Add an optional
   UTF-8 script (`.txt`) and/or scene manifest (`.json`).
2. Open **Actions** → **ChronicleX complete animated video** → **Run workflow**.
3. Enter the narration path and any script/manifest paths; choose resolution, frame rate,
   caption mode; optionally provide music and effects paths.
4. Download the `chroniclex-final-video` artifact after assembly succeeds. It contains
   `chroniclex-final.mp4`, the plan, contact sheet, video metadata, and an SRT when
   `srt` or `both` was selected.

### Trigger it from an iPhone

1. In Safari, sign in at `github.com` and open `saul095344/blender-cloud-test.`. The
   repository is currently public; if the narration should not be public, first change
   repository visibility to **Private** in **Settings → General → Danger Zone**.
2. Open **Code → Add file → Upload files** (use Safari's **Request Desktop Website** if
   the upload control is hidden). Choose the WAV/MP3 from the iPhone Files picker, upload
   it to a path such as `input/narration.wav`, then commit the upload.
3. Open **Actions → ChronicleX complete animated video → Run workflow**. Select the
   branch containing the uploaded file and enter `input/narration.wav` in `audio_path`.
   Add `input/narration.txt` as `script_path` if available, choose the output settings,
   and tap **Run workflow**.
4. When the run succeeds, open its summary, download the `chroniclex-final-video`
   artifact, and save `chroniclex-final.mp4` to Files or Photos.

Example manifest (all shot ranges must be ordered, non-overlapping, and cover the full
narration):

```json
{
  "scenes": [
    {
      "id": "wreck-discovery",
      "title": "Divers uncover the mechanism",
      "description": "Two divers search the shipwreck and uncover an ancient bronze mechanism.",
      "start": 0.0,
      "end": 8.4,
      "setting": "underwater",
      "action": "discover",
      "emotion": "awe"
    }
  ]
}
```

Supported settings include `underwater`, `desert`, `workshop`, `battlefield`, `city`,
`temple`, and `historical_site`. Actions include `walk`, `discover`, `reach`, `inspect`,
`gesture`, and `react`. Without a manifest, lightweight text heuristics select those
visual motifs from narration; they do not call a paid generative service. A supplied
script controls the captions and scene text; word timings are matched to local
speech-recognition output.

## Antikythera and existing assets

The packaged underwater environment, shipwreck hull builder, amphorae, fish meshes,
mechanism props, materials, lighting, composition, and the existing `antikythera_01`
preview remain available. The new production scene builder reuses the mechanism,
amphora, and fish prop library and can select underwater shots from narration or a
manifest. The archived Antikythera scene module still defines only its original
shipwreck establishing shot; it does not contain completed scene definitions 2–6.
Those shots are generated from each new narration/manifest rather than invented as
fixed Antikythera events.

## Decisions and known limits

- No supplied narration WAV was present in the repository checkout. The final workflow
  therefore takes a repository-relative audio path and measures that file at runtime.
- The default renderer is CPU Eevee for throughput; a multi-minute 1080p video may still
  take substantial runner time. Matrix jobs are capped at four concurrent batches.
- Speech recognition is local `faster-whisper` CPU inference with the cached `tiny.en`
  model. It has no paid-service dependency. For non-English narration, use a matching
  Whisper model by changing `prepare_production.py`'s `--model` default.
- Automatic visual direction is deterministic and text/keyword based, not an LLM-generated
  storyboard. A supplied scene manifest is the reliable way to provide shot-specific
  composition and action cues; unsupported story details are not invented.
- The animation benchmark workflow must execute on Actions (or a Blender 5.3.1 host) to
  produce its video artifacts. The local environment only has Python 3.12, while the
  pinned Blender 5.3.1 pip-bpy workflow uses Python 3.13; no compatible local bpy
  distribution was available, so Blender rendering was not validated here.
