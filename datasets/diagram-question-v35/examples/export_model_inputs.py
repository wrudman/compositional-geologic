"""Write image paths and participant-facing prompts as JSON Lines on stdout."""
import argparse
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--limit', type=int)
args = parser.parse_args()
if args.limit is not None and args.limit < 0:
    parser.error('--limit must be nonnegative')
for item in json.loads((root / 'dataset.json').read_text())['items'][:args.limit]:
    question = item['display_question'] or item['question']
    fmt = item.get('answer_format')
    prompt = question + ('\n' + fmt if fmt else '')
    image = item['diagram_path']
    if not (root / image).is_file():
        raise FileNotFoundError(image)
    print(json.dumps(dict(item_id=item['item_id'], prompt=prompt, image_path=image), ensure_ascii=False))
