# Arkotery Sans

A variable and static sans-serif family derived from Wanted Sans Variable, distributed under the SIL Open Font License 1.1. The family spans weights 100–900 and adds Cyrillic, Vietnamese and currency coverage.

## Use

The ready-to-use release is in [dist](dist/README.md). It includes variable TTF and WOFF2 fonts, nine static weights, CSS and an interactive specimen. Open `dist/specimen.html` in a browser to preview the family.

## Build

Use Python 3.12 and install the dependencies in a virtual environment.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python tools/build.py
python tools/package.py
python tools/check.py
```

The build generates reference masters and intermediate fonts in `build/`. Packaging writes the release to `dist/`. Validation writes proof images and a report to `checks/`. See [tools/README.md](tools/README.md) for iteration options.

## License

Font files are distributed under the [SIL Open Font License 1.1](dist/OFL.txt). The original Wanted Sans source and its license are in `base/`. See [the font log](dist/FONTLOG.txt) for attribution and changes.
