"""Generate frame-accurate narration timing and two-line Japanese captions.

Input script.json: [{id, title, kicker, kind, lines: [{text, speak?}]}].
Unknown scene/line keys are retained so the video can carry pose and diagram data.
"""
import argparse
import copy
import json
import math
import re
import unicodedata
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def checked_text(text, label):
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f'{label}: text is empty or is not a string')
    if any(marker in text for marker in ('\\n', '¥n', '￥n')):
        raise ValueError(f'{label}: literal newline escape found in displayed text')
    return text.strip()


def visual_width(text):
    return sum(1 if unicodedata.east_asian_width(c) in 'WFA' else 0.6 for c in text)


def caption_lines(text, label, max_width=34):
    """Prefer clause endings; preserve all original characters except explicit LF."""
    if '\n' in text:
        lines = text.splitlines()
        if len(lines) > 2 or any(visual_width(line) > max_width for line in lines):
            raise ValueError(f'{label}: explicit subtitle break exceeds two lines / {max_width} characters')
        return '\n'.join(lines)
    if visual_width(text) <= max_width:
        return text
    candidates = []
    total = visual_width(text)
    for cut in range(1, len(text)):
        left, right = text[:cut], text[cut:]
        if max(visual_width(left), visual_width(right)) > max_width:
            continue
        # Do not begin a line with Japanese punctuation or split a Latin word.
        if right[0] in '、。，．）」』】？！ーっゃゅょぁぃぅぇぉ':
            continue
        if left[-1].isascii() and left[-1].isalnum() and right[0].isascii() and right[0].isalnum():
            continue
        balance = abs(visual_width(left) - total / 2)
        boundary = 0 if left[-1] in '、。！？' else 5 if left[-1] in 'はがをにでとへもや' else 10
        candidates.append((boundary + balance / 3, cut))
    if not candidates:
        raise ValueError(f'{label}: caption is too long for two lines; split the narration into shorter clips')
    cut = min(candidates)[1]
    return text[:cut] + '\n' + text[cut:]


def stamp(ms):
    return f'{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--script', type=Path, default=ROOT / 'script.json')
    parser.add_argument('--episode', default='video')
    parser.add_argument('--fps', type=int, default=30)
    parser.add_argument('--lead-frames', type=int, default=20)
    parser.add_argument('--gap-frames', type=int, default=12)
    parser.add_argument('--tail-frames', type=int, default=24)
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]+', args.episode):
        raise ValueError('Unsafe episode id')
    if args.fps <= 0 or min(args.lead_frames, args.gap_frames, args.tail_frames) < 0:
        raise ValueError('Invalid frame settings')
    scenes = copy.deepcopy(json.loads(args.script.read_text(encoding='utf-8-sig')))
    if not scenes:
        raise ValueError('No scenes in script')
    config = json.loads((ROOT / 'config.json').read_text(encoding='utf-8-sig'))
    intro = round(args.fps * float(config.get('introSeconds', 0.2)))
    if intro < 0: parser.error('introSeconds must be nonnegative')
    if intro and not (ROOT / 'public' / config['thumbnail']).is_file():
        parser.error('Create the current episode thumbnail in public/ before building the timeline.')
    fps, cursor, captions, seen = args.fps, intro, [], set()
    for scene in scenes:
        sid = scene['id']
        if not re.fullmatch(r'[A-Za-z0-9_-]+', sid) or sid in seen:
            raise ValueError(f'Unsafe or duplicated scene id: {sid}')
        seen.add(sid)
        if not scene['lines']:
            raise ValueError(f'{sid}: no narration lines')
        scene['from'] = cursor
        local = args.lead_frames
        for i, line in enumerate(scene['lines']):
            label = f'{sid}-{i}'
            text = checked_text(line['text'], label)
            display = caption_lines(text, label)
            audio = f'narration/{label}.wav'
            with wave.open(str(ROOT / 'public' / audio), 'rb') as wav:
                audio_seconds = wav.getnframes() / wav.getframerate()
                if wav.getnchannels() < 1 or audio_seconds <= 0:
                    raise ValueError(f'{label}: invalid audio stream')
            frames = math.ceil(audio_seconds * fps)
            start_ms = round((cursor + local) * 1000 / fps)
            end_ms = round((cursor + local + frames) * 1000 / fps)
            line.update(text=text, displayText=display, audio=audio, start=local,
                        frames=frames, audioSeconds=round(audio_seconds, 6),
                        startMs=round(local * 1000 / fps),
                        endMs=round((local + frames) * 1000 / fps),
                        timestampMs=None, confidence=None)
            captions.append(dict(text=display, startMs=start_ms, endMs=end_ms,
                                 timestampMs=None, confidence=None))
            local += frames + args.gap_frames
        scene['duration'] = local - args.gap_frames + args.tail_frames
        cursor += scene['duration']
    out = ROOT / 'out'
    out.mkdir(exist_ok=True)
    (ROOT / 'src').mkdir(exist_ok=True)
    timeline = dict(fps=fps, durationInFrames=cursor, scenes=scenes)
    (ROOT / 'src/timeline.json').write_text(json.dumps(timeline, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (out / 'captions.json').write_text(json.dumps(captions, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (out / f'{args.episode}.srt').write_text('\n\n'.join(
        f"{i+1}\n{stamp(c['startMs'])} --> {stamp(c['endMs'])}\n{c['text']}"
        for i, c in enumerate(captions)) + '\n', encoding='utf-8-sig')
    (out / 'narration-script.txt').write_text('\n\n'.join(
        scene.get('title', scene['id']).replace('\n', '') + '\n' + '\n'.join(
            line['text'] for line in scene['lines']) for scene in scenes) + '\n', encoding='utf-8-sig')
    chapters = []
    for scene in scenes:
        second = 0 if not chapters else scene['from'] // fps
        chapters.append(f"{second // 60:02}:{second % 60:02} {scene.get('title', scene['id']).replace(chr(10), '')}")
    (out / 'chapters.txt').write_text('\n'.join(chapters) + '\n', encoding='utf-8')
    summary = dict(episode=args.episode, fps=fps, frames=cursor,
                   seconds=round(cursor / fps, 3), scenes=len(scenes), voiceClips=len(captions))
    (out / 'timeline-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
