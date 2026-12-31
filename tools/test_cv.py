"""Exercise the character-variant changes on the upstream font."""
from pathlib import Path

from fontTools.ttLib import TTFont
from arko.cv import apply_cv_changes

ROOT = Path(__file__).resolve().parents[1]


def main():
    with TTFont(ROOT / "base" / "WantedSansVariable.ttf") as font:
        result = apply_cv_changes(font)
        assert result["a_pairs"] and result["f_pairs"]
        tags = {record.FeatureTag for record in font["GSUB"].table.FeatureList.FeatureRecord}
        assert "cv23" in tags
    print("Character variant checks passed.")


if __name__ == "__main__":
    main()
