#!/bin/sh
# Subset the page's typefaces (SIL Open Font Licence) to Arabic and Latin, as woff2.
# Usage: scripts/fonts.sh FOLDER_WITH_TTF_FILES
set -eu
U="U+0020-007E,U+00A0-00FF,U+0600-06FF,U+200C-200F,U+2010-2026,U+2212,U+FB50-FDFF,U+FE70-FEFF"
sub() { pyftsubset "$1/$2" --unicodes="$U" --layout-features='*' --flavor=woff2 --output-file="docs/fonts/$3"; }
sub "$1" "changa_Changa%5Bwght%5D.ttf" changa.woff2
sub "$1" ibmplexsansarabic_IBMPlexSansArabic-Regular.ttf plex-arabic.woff2
sub "$1" ibmplexsansarabic_IBMPlexSansArabic-SemiBold.ttf plex-arabic-semibold.woff2
