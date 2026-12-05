#!/usr/bin/env bash
# Downloads the public raw data used in this study into code/data/raw/ (~300 MB).
# GSTI database (Lamour et al., 2026, ESSD) pinned to the commit used in the paper, plus three EcoSIS packages.
set -euo pipefail
cd "$(dirname "$0")/.."
RAW=data/raw; mkdir -p "$RAW/gsti_database" "$RAW/ecosis"

GSTI_COMMIT=83a7921f5a7934799eafd341c5b4906dccce8aa5
tmp=$(mktemp -d)
git clone --quiet https://github.com/plantphys/gsti.git "$tmp/gsti"
git -C "$tmp/gsti" checkout --quiet "$GSTI_COMMIT"
for f in Database_p1.csv Database_p2.csv Database_p3.csv Readme.md; do
  src=$(find "$tmp/gsti" -name "$f" -path "*Database*" | head -1)
  [ -z "$src" ] && src=$(find "$tmp/gsti" -name "$f" | head -1)
  cp "$src" "$RAW/gsti_database/$f"
done
git -C "$tmp/gsti" log -1 --format='%H %cd' > "$RAW/gsti_database/COMMIT.txt"
rm -rf "$tmp"

E=https://data.ecosis.org/dataset
get() { mkdir -p "$RAW/ecosis/$1"; curl -fsSL --retry 4 -o "$RAW/ecosis/$1/$(basename "$2")" "$E/$2"; }
P=fresh-leaf-spectra-to-estimate-lma-over-neon-domains-in-eastern-united-states; D=5617da17-c925-49fb-b395-45a51291bd2d
get $P $D/resource/c2068da4-5205-40ba-b8bf-0fce22bc81b1/download/neon2017_asd_spectra.csv
get $P $D/resource/69f7fbf7-fd8b-424e-b9d3-3c4e65c3ea28/download/neon2017_asd_metadata.csv
get $P $D/resource/cb26ab89-2e15-4e9d-8b9b-ef64f40b8f20/download/neon2017_asd_lma.csv
get $P $D/resource/e3a90e25-4601-4673-86c9-c615756f9cd1/download/neon2017_psr_spectra.csv
get $P $D/resource/ca57edb7-1531-47fd-924c-dba3bfea8b6b/download/neon2017_psr_metadata.csv
get $P $D/resource/2d3925ce-58ff-4cb9-943a-9a7ca3f93fe1/download/neon2017_psr_lma.csv
P=leaf-spectra--structural-and-biochemical-leaf-traits-of-eight-crop-species; D=25770ad9-d47c-428b-bf99-d1543a4b0ec9
get $P $D/resource/8d4fa096-d8cd-4ba2-91b4-fe18c6877794/download/bnl_2015glasshouse_svc_averaged_interpolated_spectra.csv
get $P $D/resource/5e684dcf-7c75-4b0f-8ecf-498140228828/download/bnl_2015glasshouse_leaf_traits.csv
get $P $D/resource/127d5175-42e7-45d7-ac19-ff02d96b512c/download/bnl_2015glasshouse_metadata.csv
get $P $D/resource/0691d5fd-40d9-4c69-91a0-c3b8a51bc3ec/download/bnl_2015glasshouse_data_description.xlsx
P=2018-talladega-national-forest--leaf-level-reflectance-spectra-and-foliar-traits; D=2408f75d-18a7-4915-8494-69afe50e0611
get $P $D/resource/bb0d7efd-c65b-44e0-a014-839a9ddd9a35/download/tall_2018_ecosis_spectra.csv
get $P $D/resource/fa32ae90-5a33-452e-b8e0-3d78296f299d/download/tall_2018_ecosis_spectra_metadata_v2.csv
get $P $D/resource/99a9574c-1d5c-4875-bc5a-e78ef2c313ca/download/tall_2018_metadata.txt
echo "Raw data ready in $RAW"
