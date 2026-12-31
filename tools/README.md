# Arkotery Sans build tools

Python 3.12, dependencies: fonttools, brotli, uharfbuzz, numpy, pillow, skia-pathops.
Install the dependencies from the root `requirements.txt` in a Python 3.12 virtual environment.

- `build.py` builds the working variable font `build/ArkoterySans-VF.ttf`.
- `package.py` finalizes `dist/` including the variable font and nine static instances
  (TTF + WOFF2) in `dist/static/`. `--skip-statics` skips static generation during iteration.
- `check.py` validates the variable and static fonts and writes proof renders to `checks/`.
