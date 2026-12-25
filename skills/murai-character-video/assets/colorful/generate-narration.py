"""Generate mono PCM WAV narration with the local VOICEVOX engine."""
import argparse
import io
import json
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VOICE = '玄野武宏'
STYLE = 'ノーマル'
CREDIT = f'VOICEVOX:{VOICE}'
HTTP = urllib.request.OpenerDirector()
HTTP.add_handler(urllib.request.HTTPHandler())
HTTP.add_handler(urllib.request.HTTPDefaultErrorHandler())
HTTP.add_handler(urllib.request.HTTPErrorProcessor())


def request(port, path, params=None, body=None, method='GET'):
    query = '?' + urllib.parse.urlencode(params) if params else ''
    payload = None if body is None else json.dumps(body, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(
        f'http://127.0.0.1:{port}/{path}{query}', data=payload, method=method,
        headers={'Content-Type': 'application/json'} if payload is not None else {},
    )
    with HTTP.open(req, timeout=120) as response:
        return response.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--script', type=Path, default=ROOT / 'script.json')
    parser.add_argument('--port', type=int, default=50021)
    parser.add_argument('--speed', type=float, default=1.05)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535 or not 0.5 <= args.speed <= 2:
        parser.error('Use a local port from 1 to 65535 and a speed from 0.5 to 2.')

    clips = {}
    scenes = json.loads(args.script.read_text(encoding='utf-8-sig'))
    seen = set()
    for scene in scenes:
        scene_id = scene['id']
        if not re.fullmatch(r'[A-Za-z0-9_-]+', scene_id) or scene_id in seen:
            parser.error('Scene IDs must be safe and unique.')
        seen.add(scene_id)
        for index, line in enumerate(scene['lines']):
            name = f'{scene_id}-{index}.wav'
            value = line.get('speak') or line['text']
            if not isinstance(value, str) or not value.strip():
                parser.error(f'Empty narration in {name}')
            clips[name] = value.strip()
    if not clips:
        parser.error('The script has no narration.')

    try:
        speakers = json.loads(request(args.port, 'speakers'))
    except urllib.error.URLError:
        parser.exit(1, 'Cannot connect to the local VOICEVOX engine. Start the official VOICEVOX app or engine, then retry.\n')
    matches = [
        style['id'] for speaker in speakers if speaker['name'] == VOICE
        for style in speaker['styles'] if style['name'] == STYLE
    ]
    if len(matches) != 1:
        parser.exit(1, 'The local engine does not provide 玄野武宏 (ノーマル). Check the installed VOICEVOX voice.\n')
    speaker = matches[0]

    output = ROOT / 'public' / 'narration'
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='voicevox-', dir=output) as temp:
        staged = Path(temp)
        timings = {}
        for name, value in clips.items():
            try:
                query = json.loads(request(args.port, 'audio_query', {'speaker': speaker, 'text': value}, method='POST'))
                timings[name] = query
                query.update(speedScale=args.speed, outputSamplingRate=24000, outputStereo=False)
                data = request(args.port, 'synthesis', {'speaker': speaker}, query, method='POST')
                with wave.open(io.BytesIO(data), 'rb') as wav:
                    if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, 24000) or wav.getnframes() == 0:
                        raise ValueError('Expected non-empty 24 kHz mono PCM WAV')
            except (urllib.error.URLError, ValueError, wave.Error, EOFError) as exc:
                parser.exit(1, f'VOICEVOX synthesis failed for {name}: {exc}\n')
            (staged / name).write_bytes(data)
        (staged / 'queries.json').write_text(json.dumps(timings,ensure_ascii=False),encoding='utf8')
        metadata = dict(voice=VOICE, style=STYLE, styleId=speaker, speakingRate=args.speed,
                        synthesis='VOICEVOX', credit=CREDIT, clipsGenerated=len(clips))
        (staged / 'voice-settings.json').write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        for name in [*clips, 'voice-settings.json','queries.json']:
            (staged / name).replace(output / name)
    print(f'{CREDIT} ({STYLE}): {len(clips)} WAV clips')


if __name__ == '__main__':
    main()
