#!/usr/bin/env bash
# Fetch the ENDF/B-VIII.0 sub-libraries the T1.1/T1.3 code reads, verify SHA-256, unpack to $T11_ENDF_DIR/x.
#   T11_ENDF_DIR=logs/T1.1/dl bash tools/fetch_endf.sh   # decay, nfy and neutrons (tests/test_T1_3.py reads all three; 327 MB)
# Pinned to the files used on 2026-11-02 (logs/T1.1/searches.md). An existing zip with the right hash is not re-downloaded.
set -euo pipefail
D="${T11_ENDF_DIR:?set T11_ENDF_DIR}"
BASE=https://www.nndc.bnl.gov/endf-b8.0/zips
declare -A SHA=(
  [ENDF-B-VIII.0_decay.zip]=9087395f6d74fe35b47bb4c8b37ef53b44e67569196c933f835a53cdf8d03d5e
  [ENDF-B-VIII.0_nfy.zip]=92c5371fdb21eecf4989f48828671b904186abc6386b3d7510c8fcee2ee5ffcf
  [ENDF-B-VIII.0_neutrons.zip]=a1cced11710eb36690c5ad7b64d414465c5849f5428904049c864e9beca28894
)
FILES=(ENDF-B-VIII.0_decay.zip ENDF-B-VIII.0_nfy.zip ENDF-B-VIII.0_neutrons.zip)
mkdir -p "$D/x"
for f in "${FILES[@]}"; do
  if [ ! -f "$D/$f" ] || [ "$(sha256sum "$D/$f" | cut -d' ' -f1)" != "${SHA[$f]}" ]; then
    curl -fsSL --retry 3 -o "$D/$f" "$BASE/$f"
  fi
  got=$(sha256sum "$D/$f" | cut -d' ' -f1)
  [ "$got" = "${SHA[$f]}" ] || { echo "SHA-256 mismatch for $f: $got" >&2; exit 1; }
  echo "ok $f $got"
  python -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$D/$f" "$D/x"
done
