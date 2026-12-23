# ChronicleX setup

The reusable production modules are checked into `chroniclex/`; they no longer need to
be extracted from `chroniclex_system.zip`. That ZIP, the original
`.github/workflows/blender.yml`, and the existing preview workflow are preserved.

## Full animated videos

Use `.github/workflows/chroniclex-final.yml` to produce a complete video. Upload a
narration file to the repository, then use **Actions → ChronicleX complete animated
video → Run workflow** and enter its repository-relative path. Optional UTF-8 narration
script and JSON scene-manifest files can be supplied the same way. Workflow outputs,
captions, frame-batch recovery, and iPhone steps are documented in
[`docs/CHRONICLEX.md`](docs/CHRONICLEX.md).

## Animation benchmark

Use `.github/workflows/chroniclex-benchmark.yml` to render the short two-character
animation benchmark. It uploads a preview MP4, 1080 x 1920 final MP4, captions, contact
sheet, metadata, frames, and the inspectable Blender project.

## Existing still-preview workflow

`.github/workflows/chroniclex-render.yml` remains available for the original
`antikythera_01` still render. It unpacks the preserved archive when run. The separate
`.github/workflows/blender.yml` and original Blender test scripts are not replaced.
