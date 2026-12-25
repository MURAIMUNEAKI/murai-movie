"""Build a deterministic, audio-driven 30fps mouth-openness track.

Usage: python -X utf8 tools/build-speech-envelope.py
No audio, script, scene markup or timeline is modified. Output is indexed by
the full composition frame, not by the current scene's local frame.
"""
import argparse
import array
import hashlib
import json
import math
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def percentile(values, fraction):
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lower = math.floor(position)
    upper = math.ceil(position)
    return ordered[lower] * (upper - position) + ordered[upper] * (position - lower) if lower != upper else ordered[lower]


def pcm_mono(path):
    with wave.open(str(path), 'rb') as source:
        channels = source.getnchannels()
        sample_rate = source.getframerate()
        if source.getsampwidth() != 2 or source.getcomptype() != 'NONE':
            raise ValueError(f'{path.name}: expected uncompressed 16-bit PCM WAV')
        samples = array.array('h', source.readframes(source.getnframes()))
    if sys.byteorder != 'little':
        samples.byteswap()
    if channels > 1:
        samples = [sum(samples[i:i + channels]) / channels for i in range(0, len(samples), channels)]
    if not samples:
        raise ValueError(f'{path.name}: empty PCM')
    return samples, sample_rate


def clip_envelope(path, clip_frames, fps, global_start):
    samples, sample_rate = pcm_mono(path)
    squared_prefix = [0.0]
    for sample in samples:
        squared_prefix.append(squared_prefix[-1] + (sample / 32768) ** 2)
    # 25ms analysis windows preserve syllabic changes while avoiding individual
    # pitch cycles. Sample each window at the center of its output video frame.
    half_window = round(sample_rate * 0.0125)
    rms_values = []
    for frame in range(clip_frames):
        center = round((frame + 0.5) * sample_rate / fps)
        low = max(0, min(len(samples), center - half_window))
        high = max(low, min(len(samples), center + half_window))
        rms_values.append(math.sqrt((squared_prefix[high] - squared_prefix[low]) / (high - low)) if high > low else 0.0)
    normalization = max(percentile(rms_values, 0.90), 1e-8)
    # A clip-relative floor handles speaker loudness differences. An absolute
    # -50dBFS floor ensures silence never becomes visible lip motion.
    silence_floor = max(10 ** (-50 / 20), normalization * 0.028)
    previous = 0.0
    values = []
    raw_speech_frames = 0
    for frame, rms in enumerate(rms_values):
        if rms <= silence_floor:
            # True silent frames are exactly closed, including inter-word gaps.
            previous = 0.0
            values.append(0.0)
            continue
        raw_speech_frames += 1
        target = min(1.0, max(0.0, (rms - silence_floor) / max(1e-8, normalization - silence_floor))) ** 0.68
        alpha = 0.76 if target > previous else 0.57
        previous += alpha * (target - previous)
        time = (global_start + frame) / fps
        # Light 8–11Hz articulatory variation complements (never replaces) the
        # measured RMS. It does not animate silent sections or create speech.
        phase = 2 * math.pi * (9.5 * time + 0.18 * math.sin(2 * math.pi * 0.75 * time))
        articulation = 0.77 + 0.23 * (0.5 + 0.5 * math.sin(phase))
        opened = min(1.0, max(0.0, previous * articulation))
        values.append(round(opened, 4) if opened >= 0.025 else 0.0)
    return values, dict(audio=path.name, frameCount=clip_frames,
                        rawSpeechFrames=raw_speech_frames,
                        silenceFloorDbFS=round(20 * math.log10(silence_floor), 2),
                        rms90DbFS=round(20 * math.log10(normalization), 2),
                        min=min(values), max=max(values))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timeline', type=Path, default=ROOT / 'src/timeline.json')
    parser.add_argument('--output', type=Path, default=ROOT / 'src/speech-envelope.json')
    parser.add_argument('--quality', type=Path, default=ROOT / 'out/speech-envelope-quality.json')
    args = parser.parse_args()
    original_hash = hashlib.sha256(args.timeline.read_bytes()).hexdigest()
    timeline = json.loads(args.timeline.read_text(encoding='utf-8-sig'))
    phonemes(timeline,args.timeline.resolve().parents[1])
    fps = timeline['fps']
    total_frames = timeline['durationInFrames']
    if fps != 30:
        raise ValueError('This animation track is authored for 30fps')
    frames = [0.0] * total_frames
    allowed_frames = [False] * total_frames
    reports = []
    for scene in timeline['scenes']:
        for line in scene['lines']:
            start = scene['from'] + line['start']
            count = line['frames']
            if start < 0 or start + count > total_frames:
                raise ValueError(f"{line['audio']}: audio lies outside composition")
            if any(allowed_frames[start:start + count]):
                raise ValueError('Overlapping narration clips are not supported')
            values, report = clip_envelope(ROOT / 'public' / line['audio'], count, fps, start)
            frames[start:start + count] = values
            allowed_frames[start:start + count] = [True] * count
            reports.append(report)
    deltas = [abs(b - a) for a, b in zip(frames, frames[1:])]
    active_pairs = [abs(frames[i] - frames[i - 1]) for i in range(1, len(frames))
                    if frames[i] > 0 and frames[i - 1] > 0]
    active_count = sum(v > 0 for v in frames)
    outside_nonzero = sum(value != 0 for value, allowed in zip(frames, allowed_frames) if not allowed)
    meaningful_changes = sum(delta >= 0.03 for delta in active_pairs)
    if not all(0 <= value <= 1 and math.isfinite(value) for value in frames):
        raise ValueError('Invalid mouth openness value')
    if not active_count or outside_nonzero or not meaningful_changes:
        raise ValueError('Envelope validation failed')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(fps=fps, frames=frames), separators=(',', ':')) + '\n', encoding='utf-8')
    quality = dict(fps=fps, totalFrames=total_frames, durationSeconds=round(total_frames / fps, 6),
                   min=min(frames), max=max(frames), activeFrames=active_count,
                   closedFrames=total_frames - active_count, outsideLineNonzeroFrames=outside_nonzero,
                   activeFrameRatio=round(active_count / total_frames, 6),
                   motionVariationMean=round(sum(deltas) / len(deltas), 6),
                   activeMotionVariationMean=round(sum(active_pairs) / len(active_pairs), 6),
                   meaningfulActiveChanges=meaningful_changes,
                   sourceTimelineSha256=original_hash,
                   method='25ms PCM RMS; clip p90 normalization; fast attack/release exponential smoothing; hard silence gate; light 8–11Hz articulatory variation',
                   clipReports=reports)
    args.quality.parent.mkdir(parents=True, exist_ok=True)
    args.quality.write_text(json.dumps(quality, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if hashlib.sha256(args.timeline.read_bytes()).hexdigest() != original_hash:
        raise ValueError('Timeline unexpectedly changed during envelope generation')
    print(json.dumps({key: value for key, value in quality.items() if key != 'clipReports'}, ensure_ascii=False, indent=2))


def phonemes(timeline, root):
    source = root/'public/narration/queries.json'
    queries = json.loads(source.read_text(encoding='utf8')) if source.exists() else {}
    phones = ['']*timeline['durationInFrames']
    for scene in timeline['scenes']:
        for line in scene['lines']:
            q = queries.get(Path(line['audio']).name)
            if not q: continue
            spans = [('',q['prePhonemeLength'])]
            for phrase in q['accent_phrases']:
                for m in phrase['moras'] + ([phrase['pause_mora']] if phrase['pause_mora'] else []):
                    if m['consonant']: spans.append((m['consonant'],m['consonant_length']))
                    spans.append((m['vowel'],m['vowel_length']))
            spans.append(('',q['postPhonemeLength']))
            factor = line['audioSeconds']*timeline['fps']/sum(d for _,d in spans)
            pos = scene['from'] + line['start']
            for key,d in spans:
                end = pos + d*factor
                for j in range(round(pos),min(len(phones),round(end))): phones[j]=key
                pos=end
    (root/'src/phones.json').write_text(json.dumps(phones),encoding='utf8')

if __name__ == '__main__':
    main()
