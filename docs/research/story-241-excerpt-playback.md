# Replaying a director’s selected interval

A one-second selection in the Story 194 assembled MP4 ran from 1.25 to 2.25 seconds. Relying on a media fragment with an end time left Chrome paused at 2.504 seconds. That can expose the next reaction.

[MDN on timeupdate](https://developer.mozilla.org/en-US/docs/Web/API/HTMLMediaElement/timeupdate_event) describes load-dependent event frequency. [MDN on video frame callbacks](https://developer.mozilla.org/en-US/docs/Web/API/HTMLVideoElement/requestVideoFrameCallback) explains how to observe individual presented frames. A saved range here uses the media clock, including audio and held frames. Use the fragment for the initial seek and check the media clock each animation frame while playing. Pause and seek to the stored end. Cancel callbacks on pause and stop when detached.

On the existing driver-produced Story 194 v3 cut, Playwright Chromium reported paused at 2.25 seconds on desktop and 5.75 seconds for a different mobile selection. These checks establish the observed stop positions. They do not guarantee frame-accurate audio trimming, background tab behavior or other browser engines. For frame adjudication, measure presented frames separately.
