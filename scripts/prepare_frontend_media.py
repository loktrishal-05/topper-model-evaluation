"""Convert supplied TOPPER assets without modifying sources; validate each result."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ICONS = {
    'logo': 'Topper Data Alignment Logo', 'logo-mark': 'Connected Data Panels Icon',
    'projects': 'Stacked Isometric Sample Trays', 'overview': 'Ascending Teal Bar Chart Icon',
    'experiments': 'Minimal Mint Chemistry Flask Icon', 'datasets': 'Layered Data Specimen Panels',
    'models': 'Isometric Mint Cube Icon', 'artifacts': 'Isometric Specimen Storage Box',
    'review': 'Magnifying Glass Inspecting Sample Slides', 'reports': 'Minimal Teal Document Icon',
    'activity': 'Minimalist Teal Clock Icon', 'operations': 'Minimalist Teal Gear Icon',
    'compare': 'Symmetrical Teal Comparison Panels',
    'settings': 'Flat Sliders Settings Icon',
}

def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout

def probe(path):
    return json.loads(run('ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--downloads', type=Path, default=Path.home() / 'Downloads')
    args = parser.parse_args()
    media, brand = ROOT / 'public/media', ROOT / 'public/brand'
    media.mkdir(parents=True, exist_ok=True)
    brand.mkdir(parents=True, exist_ok=True)
    story = 'gemini_generated_video_51ca75ce.mp4'
    auth = 'WhatsApp Video 2026-10-13 at 8.03.36 PM.mp4'
    extra = 'gemini_generated_video_1372a1f4.mp4'
    clips = [('landing-1', story, 0, False), ('landing-2', story, 10, False),
             ('landing-3', story, 23, True), ('signin-1', auth, 0, True),
             ('signin-2', extra, 10, True), ('signup-1', auth, 2, True),
             ('signup-2', 'gemini_generated_video_d525cce1.mp4', 30, True)]
    manifest = {'clips': [], 'icons': [], 'excluded': {
        'original dark clips': 'Light-theme mismatch', '6_54PM clip': 'Faces visible',
        'AI Analytics Icon Grid.png': 'Dark composite sheet, individual supplied icons used',
        'Flat Sliders Settings Icon.png': 'Original checkerboard replaced by a cleaned transparent settings icon',
        'WhatsApp Video 2026-10-13 at 8.09.05 PM.mp4': 'Duplicate laboratory footage',
        'gemini_generated_video_3a2d8ab0.mp4 and b2daa294.mp4': 'Earlier cumulative versions of final 51ca75ce story',
    }}
    for name, filename, start, loop in clips:
        source = args.downloads / filename
        assert source.is_file(), f'Missing source: {source}'
        crop = 'crop=iw*0.88:ih*0.88:0:0,scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1,fps=24'
        # shortcut: 360p auth sources are soft, replace with native 1080p footage for large-screen polish.
        # Crop the generator corner mark; never upscale and imply new native detail.
        if loop:
            graph = f'[0:v]{crop},trim=duration=4,setpts=PTS-STARTPTS,split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1:a=0[v]'
        else:
            graph = f'[0:v]{crop},trim=duration=8,setpts=PTS-STARTPTS[v]'
        for extension, encoder in [('mp4', ['-c:v', 'libx264', '-crf', '23', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart']),
                                   ('webm', ['-c:v', 'libvpx-vp9', '-crf', '34', '-b:v', '0', '-deadline', 'realtime', '-cpu-used', '6'])]:
            output = media / f'{name}.{extension}'
            run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(start), '-i', str(source),
                '-filter_complex', graph, '-map', '[v]', '-an', *encoder, str(output))
            result = probe(output)
            assert not any(stream['codec_type'] == 'audio' for stream in result['streams'])
            assert abs(float(result['format']['duration']) - 8) < 0.1
        run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(media / f'{name}.mp4'),
            '-frames:v', '1', '-q:v', '2', str(media / f'{name}.jpg'))
        info = probe(media / f'{name}.mp4')
        manifest['clips'].append({'name': name, 'source': filename, 'start': start, 'loop': loop,
                                  'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                                  'width': info['streams'][0]['width'], 'height': info['streams'][0]['height'],
                                  'duration': info['format']['duration'], 'bytes': (media / f'{name}.mp4').stat().st_size})
        print(f'{name}: validated MP4, WebM and poster', flush=True)
    for name, filename in ICONS.items():
        cleaned = ROOT / 'assets/brand-sources' / f'{name}.png'
        source = cleaned if cleaned.is_file() else args.downloads / f'{filename}.png'
        assert source.is_file(), f'Missing source: {source}'
        width = 800 if name == 'logo' else 256
        run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(source),
            '-vf', f'scale={width}:-1', '-c:v', 'libwebp', '-quality', '90', str(brand / f'{name}.webp'))
        manifest['icons'].append({'name': name, 'source': source.name, 'bytes': (brand / f'{name}.webp').stat().st_size})
    assert len(manifest['clips']) == 7 and len(manifest['icons']) == 14
    (ROOT / 'docs/frontend-media-manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')

if __name__ == '__main__':
    main()
