from pathlib import Path

from jinja2 import Environment


def test_templates_are_valid_jinja_syntax():
    env = Environment()
    template_dir = Path(__file__).resolve().parents[1] / "templates"

    for path in template_dir.glob("*.html"):
        env.parse(path.read_text(encoding="utf-8"))
