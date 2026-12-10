#!/bin/sh
# Retencja wydan (decyzja wlasciciela 2026-12-10: zostaje tylko 5 ostatnich wydan, lacznie z najnowszym).
# Uzycie: tools/prune_releases.sh OWNER/REPO KEEP [WYJATEK_TAG ...]   (DRY=1 = tylko wypisz, nic nie usuwaj)
# Usuwa wydanie ORAZ jego tag. Zabezpieczenia: wydania robocze (draft) pomijane, wyjatki (np. installer-latest) nie licza sie do limitu i nigdy nie sa usuwane,
# przy KEEP < 1 albo braku wydan nic nie robi, a brak uprawnien konczy sie komunikatem (wywolujacy ma '|| true'). Wymaga `gh` z GH_TOKEN (Contents: write).
set -eu
REPO=${1:?OWNER/REPO}; KEEP=${2:?KEEP}; shift 2
[ "$KEEP" -ge 1 ] || { echo "KEEP musi byc >= 1"; exit 1; }
EXC=" $* "
ALL=$(gh api "repos/$REPO/releases?per_page=100" --paginate --jq '.[] | select(.draft | not) | "\(.created_at) \(.id) \(.tag_name)"' | sort -r)
N=0
echo "$ALL" | while read -r _ ID TAG; do
  [ -n "${TAG:-}" ] || continue
  case "$EXC" in *" $TAG "*) continue;; esac
  N=$((N + 1))
  if [ "$N" -le "$KEEP" ]; then echo "zostaje: $TAG"; continue; fi
  if [ "${DRY:-0}" = 1 ]; then echo "USUNELOBY: $REPO $TAG (release $ID + tag)"; continue; fi
  echo "usuwam: $REPO $TAG"
  gh api -X DELETE "repos/$REPO/releases/$ID" >/dev/null
  gh api -X DELETE "repos/$REPO/git/refs/tags/$TAG" >/dev/null 2>&1 || true
done
