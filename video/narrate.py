"""Synthesise the voice-over for the demo video with Kokoro (open-weights neural TTS, runs offline on CPU).

    pip install kokoro-onnx soundfile
    # model files: https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0
    python video/narrate.py --model kokoro-v1.0.onnx --voices voices-v1.0.bin [--voice af_heart --speed 1.08]

Writes video/audio/<id>.wav and video/audio/durations.json, which video/make_video.js uses to time
each segment to its narration.
"""
import argparse
import json
from pathlib import Path

import soundfile as sf
from kokoro_onnx import Kokoro

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--voices", required=True)
    ap.add_argument("--voice", default="af_heart")
    ap.add_argument("--speed", type=float, default=1.08)
    args = ap.parse_args()
    k = Kokoro(args.model, args.voices)
    out = HERE / "audio"
    out.mkdir(exist_ok=True)
    durations = {}
    for seg in json.loads((HERE / "narration.json").read_text()):
        samples, sr = k.create(seg["speech"], voice=args.voice, speed=args.speed, lang="en-us")
        sf.write(out / f"{seg['id']}.wav", samples, sr)
        durations[seg["id"]] = round(len(samples) / sr, 3)
        print(f"{seg['id']}: {durations[seg['id']]:.1f}s")
    (out / "durations.json").write_text(json.dumps(durations, indent=1))
    print(f"total speech {sum(durations.values()):.1f}s")


if __name__ == "__main__":
    main()
