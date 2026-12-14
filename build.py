"""Build an offline file (default) or a GitHub Pages site (--web)."""
import argparse
import base64
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--web', action='store_true', help='Write docs/index.html with separate assets.')
args = parser.parse_args()
IMAGE = HERE / 'assets/anatomy.png'
output = HERE / 'docs' if args.web else HERE
output.mkdir(exist_ok=True)

def image_url(source, relative_path):
    if not args.web:
        return 'data:image/png;base64,' + base64.b64encode(source.read_bytes()).decode()
    preferred = output / Path(relative_path).with_suffix('.webp')
    if preferred.is_file() and preferred.stat().st_mtime >= source.stat().st_mtime:
        return preferred.relative_to(output).as_posix()
    destination = output / relative_path
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    return relative_path

data = json.loads((HERE / 'health-data.json').read_text())
symptoms = json.loads((HERE / 'symptoms-data.json').read_text())
data['sources'].update(symptoms['sources'])
html = (HERE / 'atlas.template.html').read_text()
assert len({o['id'] for o in data['organs']}) == len(data['organs'])
for organ in data['organs']:
    assert all(key in organ for key in ('id', 'name', 'role', 'system', 'conditions', 'habits', 'foods', 'note', 'urgent', 'soon', 'refs', 'rects', 'point'))
    assert organ['refs'] and all(ref in data['sources'] for ref in organ['refs'])
    assert bool(organ['rects']) == bool(organ['point'])
    for x, y, width, height in organ['rects']:
        assert 0 <= x < x + width <= 1024
        assert 0 <= y < y + height <= 1536
item_ids = {item['id'] for item in symptoms['items']}
assert len(item_ids) == len(symptoms['items'])
for sheet_id, sheet in symptoms['sheets'].items():
    image_path = HERE / sheet['path']
    assert image_path.is_file(), str(image_path)
    sheet['url'] = image_url(image_path, sheet['path'])
for item in symptoms['items']:
    sheet = symptoms['sheets'][item['sheet']]
    assert 0 <= item['cell'] < sheet['columns'] * sheet['rows']
    assert all(ref in data['sources'] for ref in item['refs'])
for organ in data['organs']:
    mappings = symptoms['conditionImages'][organ['id']]
    assert len(mappings) == len(organ['conditions'])
    assert all(item_id in item_ids for group in mappings for item_id in group)
html = html.replace('__IMAGE_DATA__', image_url(IMAGE, 'assets/anatomy.png'))
html = html.replace('__FOOTER_MODE__', '图片按需加载 · 手机与电脑均可浏览' if args.web else '离线可交互 · 查看来源需联网')
html = html.replace('__HEALTH_DATA__', json.dumps(data, ensure_ascii=False).replace('</', '<\\/'))
html = html.replace('__SYMPTOM_DATA__', json.dumps(symptoms, ensure_ascii=False).replace('</', '<\\/'))
assert '__IMAGE_DATA__' not in html and '__HEALTH_DATA__' not in html and '__SYMPTOM_DATA__' not in html
(output / 'index.html').write_text(html)
if args.web:
    (output / '.nojekyll').touch()
print(f'Built {output.name}/index.html: {len(html.encode()):,} bytes; {len(data["organs"])} organs; {len(symptoms["items"])} illustrations; {len(data["sources"])} sources')
