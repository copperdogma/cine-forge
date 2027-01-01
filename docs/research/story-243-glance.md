# Story 243 · Rehearsing the elevator comparison

2027-01-01 · Offline visual controls for the approved comparison design

The existing Mariner elevator **previs** shows Rose turning her face and gaze toward Mariner. Inspect the opening 0.25–0.75 seconds at normal speed and by frame. The source is the project's `artifacts/ai_previz_video_media/scene_004/v1/ai_previz.mp4` under `the-mariner-64`, SHA-256 `13da98be8f4ea9ea5b39bdfdb46c14a5d7b974a899b3dee71a59a80962ca7e42`. This exercise uses a visible head turn as a proxy for the glance. The exact onset and emotional meaning require director judgment. The source has no recorded approval for that gesture.

## Observations

Frame numbers are zero-based at 24 fps. Rose faces partly down and away at frame 4. By frame 14 (0.583 s) her face has turned distinctly toward screen right. Frame 26 (1.083 s) shows the two facing one another. I inspected consecutive frames 0–19 around the turn and compared all four versions at frames 4, 14, 26 and 73. The local contact sheet `output/story243-evidence/controls/check.png` shows those columns and the following rows in order.

| Row | Intended change | What to check | Other changes |
| --- | --- | --- | --- |
| Original | Baseline | Watch Rose on the left. | Existing previs contains text and a skull over the opening doors. |
| Preserved | 1.25× tighter two-shot | Her face turns at the same moment and stays visible. | Framing crops some surroundings. Re-encoding changes pixels. This would fail a lock requiring the exact original footage. |
| Shifted | Same tighter framing | At frame 14 Rose is still looking down. Frame 26 shows the source frame 14 pose. | Cloning the opening frame delays both performers by 12 frames. A jump at 3 s catches up. The original audio is consequently out of sync during the delay. |
| Missing | Close on Mariner for 3 s | Rose is outside the frame through her turn. | A hard cut rejoins the tighter two-shot at 3 s. The underlying performance may exist offscreen, but the director cannot see it. |

All outputs have 192 frames, 1280 × 720 resolution and eight seconds of video and audio. The copied AAC payload has SHA-256 `117e0ea5b5a93451f09c4a869051f7c4cca1cfd7f78e4859e41f99f630e01754` in all four cases. Provider cost was $0. No model was called or scored. These deterministic edits illustrate what the reviewer needs to detect. They supply no evidence of a video model's ability to preserve an expression. Keep these files outside project tracks.

## Reproduction

Set `f` to the source above and `d` to an isolated output directory. Run with Bash and FFmpeg (tested with 9.1). The script overwrites only the named control files in that directory.

```bash
mkdir -p "$d"
render() {
  ffmpeg -loglevel error -y -i "$f" -filter_complex "$2[out]" -map '[out]' -map 0:a:0 \
    -c:a copy -c:v libx264 -crf 15 -preset veryfast -pix_fmt yuv420p -movflags +faststart "$d/$1.mp4"
}
pair='crop=1024:576:32:14,scale=1280:720,setsar=1'
render preserved "[0:v]$pair"
render shifted "[0:v]split[head][tail];[head]trim=end_frame=60,tpad=start=12:start_mode=clone[a];[tail]trim=start_frame=72,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0,$pair"
render missing "[0:v]split[head][tail];[head]trim=end_frame=72,crop=640:360:608:0,scale=1280:720,setsar=1[a];[tail]trim=start_frame=72,setpts=PTS-STARTPTS,$pair[b];[a][b]concat=n=2:v=1:a=0"
for clip in "$f" "$d"/{preserved,shifted,missing}.mp4; do
  ffprobe -v error -show_entries stream=duration,r_frame_rate,nb_frames -of csv "$clip"
  ffmpeg -loglevel error -i "$clip" -map 0:a:0 -c copy -f hash -
done
ffmpeg -loglevel error -y -i "$f" -i "$d/preserved.mp4" -i "$d/shifted.mp4" -i "$d/missing.mp4" \
  -filter_complex "[0:v][1:v][2:v][3:v]vstack=4,select='eq(n,4)+eq(n,14)+eq(n,26)+eq(n,73)',scale=270:-2,tile=4x1" \
  -frames:v 1 "$d/check.png"
```

## Delivery and verification

The current CineForge transport in `ai/video.py` and `ai/video_pricing.py` qualifies prompt-only video. The Mariner rehearsal used local reframing. A reference-conditioned generation comparison could not run through this transport. On the real Story 194 cut the reference plan refused an unsupported locked opening frame. The separate text path also refuses to drop required media. Offline transport tests captured the outbound text, simulated job and cost receipts, and checked that generated sound was replaced with the original soundtrack. No paid generation or model-quality score was inferred.

The [FFmpeg concat demuxer](https://ffmpeg.org/ffmpeg-formats.html#concat) depends on compatible streams and durations. Probe both, normalize incompatible layouts and refuse mismatched coverage. Same-format tests checked adjacent frames. Different formats may require re-encoding even unchanged shots. Restore reuses the prior media file.

The original cut supplies playback time. [Media time](https://developer.mozilla.org/en-US/docs/Web/API/HTMLMediaElement/currentTime) is subject to seeking and timer precision. [Video frame callbacks](https://developer.mozilla.org/en-US/docs/Web/API/HTMLVideoElement/requestVideoFrameCallback) can arrive late. The player corrects drift over 45 ms during playback and aligns positions when paused. Chromium showed identical paused timestamps on both layouts. This does not establish frame lock across devices or codecs.
