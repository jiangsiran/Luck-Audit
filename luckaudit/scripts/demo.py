"""Generate a complete offline report from the fictional example input."""
import argparse
import json
from pathlib import Path
import sys

from score import build_from_birth, calculate
from render import render_svg_card, render_h5_report

REPO = Path(__file__).resolve().parents[2]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input', type=Path, default=REPO / 'examples/example-input.json')
    ap.add_argument('--narrative', type=Path, default=REPO / 'examples/example-narrative.json')
    ap.add_argument('--out-dir', type=Path, default=Path('output/demo'))
    args = ap.parse_args()
    try:
        config = json.loads(args.input.read_text(encoding='utf-8-sig'))
        config.pop('_notice', None)
        _, evidence = build_from_birth(**config)
        result = calculate(evidence)
        narrative = json.loads(args.narrative.read_text(encoding='utf-8-sig'))
        # Render and validate before writing anything.
        svg = render_svg_card(result, narrative)
        html = render_h5_report(result, narrative)
        args.out_dir.mkdir(parents=True, exist_ok=True)
        (args.out_dir / 'example-score.json').write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        (args.out_dir / 'example-card.svg').write_text(svg, encoding='utf-8')
        (args.out_dir / 'example-report.html').write_text(html, encoding='utf-8')
        print('Open: ' + str((args.out_dir / 'example-report.html').resolve()))
        print('HTML/SVG: public mode. JSON: private working data; demo input is fictional.')
        print('Audit: ' + result['audit_seal']['tier'])
    except (ValueError, TypeError, OSError, KeyError) as exc:
        print('Demo failed: ' + str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
