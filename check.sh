#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PATH="$PWD/.sandbox/venv/bin:$PATH" UV_CACHE_DIR="$PWD/.sandbox/uv"
ruff check --isolated src tests
python -m build --no-isolation
python -m twine check --strict dist/*
python - <<'PY'
import glob,zipfile,tarfile
for path in glob.glob("dist/*"):
 with (zipfile.ZipFile(path) if path.endswith('whl') else tarfile.open(path)) as z:
    wheel=hasattr(z,'namelist')
    for name in (z.namelist() if wheel else z.getnames()):
        assert not name.startswith('/') and not any(t in name for t in ('..','sandbox','STORE.md','.sh'))
        data=z.read(name) if wheel else z.extractfile(name).read()
        assert b'/Users/' not in data and b'/private/tmp/' not in data
PY
trap './sandbox.sh stop' EXIT
for phase in remove install reinstall uninstall restore; do
  case "$phase" in
    remove|uninstall) uv pip uninstall --python "$(which python)" flask-admin-plandalf; state=off;;
    *) uv pip install --python "$(which python)" --reinstall --no-deps dist/*.whl
       python tests/unit.py "$@"
       state=on
       if test "$phase" = install; then state=admin; fi;;
  esac
  ./sandbox.sh start
  python tests/dashboard.py "$state"
  ./sandbox.sh stop
  echo "$phase passed"
done
