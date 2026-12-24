# Boot bleed frames

The blood that runs down the terminal when RadSim starts. Rendered in
[Baku](https://github.com/anomalyco/baku) (Blender Cycles) with the shape,
material and lights of the "RadSim rewritten in Blood" video, at twice its speed.
`blood/app/bleed.blood` plays the frames from `blood/assets/bleed/`.

```sh
W=$(mktemp -d); mkdir $W/field $W/raw
node field.mjs $W/field            # blood shape per frame; optional second argument: seed
echo "0 72 1" > $W/range.txt       # first, last, step
echo $W/raw > $W/out.txt
ba --session bleed script render.js --root $W --timeout_ms 3000000
node pack.mjs $W/raw ../../blood/assets/bleed
ba --session bleed session.shutdown
```

About 12 s a frame on an 8-thread laptop CPU. The screen is fully covered at
frame 43, where the player swaps in the banner; if the timing in `field.mjs`
changes, update `BLEED_COVER_FRAME`.

`sound.mjs` synthesises the matching sound (no samples):

```sh
node sound.mjs $W/bleed.wav
ffmpeg -y -i $W/bleed.wav -c:a libvorbis -q:a 5 ../../blood/assets/bleed/bleed.ogg
```
