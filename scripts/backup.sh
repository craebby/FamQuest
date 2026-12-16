#!/usr/bin/env bash
# Sichert Datenbank und Bilder von FamQuest.
#   scripts/backup.sh [ZIELORDNER] [TAGE]
# Mit mehreren Familien (MULTI_FAMILY) zusätzlich die zentrale Familienliste und jede weitere
# Familie als eigene Datei: famquest-central-…dump, famquest-f2-…dump usw. Die Bilder aller
# Familien stecken in uploads-…tar.gz (weitere Familien im Unterordner f<Nummer>).
# ZIELORDNER: Standard ./backup; TAGE: ältere Backups löschen (Standard 30, 0 = nie).
# Aufruf im Projektordner oder von überall (das Skript wechselt selbst dorthin).
set -euo pipefail

cd "$(dirname "$0")/.."
TARGET="${1:-backup}"
KEEP_DAYS="${2:-30}"
STAMP="$(date +%F-%H%M)"
mkdir -p "$TARGET"

docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom' \
  > "$TARGET/famquest-$STAMP.dump"
# Weitere Datenbanken: <POSTGRES_DB>_central und <POSTGRES_DB>_f<Nummer>, falls vorhanden.
EXTRA="$(docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d postgres -At -c \
  "SELECT substr(datname, length('"'"'$POSTGRES_DB'"'"') + 2) FROM pg_database
   WHERE datname = '"'"'${POSTGRES_DB}_central'"'"' OR datname ~ '"'"'^${POSTGRES_DB}_f[0-9]+$'"'"'
   ORDER BY datname"')"
for suffix in $EXTRA; do
  case "$suffix" in central|f[0-9]*) ;; *) echo "Unerwarteter Name: $suffix" >&2; exit 1 ;; esac
  docker compose exec -T db sh -c \
    "pg_dump -U \"\$POSTGRES_USER\" -d \"\${POSTGRES_DB}_$suffix\" --format=custom" \
    > "$TARGET/famquest-$suffix-$STAMP.dump"
done
docker compose exec -T app tar czf - -C /data uploads > "$TARGET/uploads-$STAMP.tar.gz"

if [ "$KEEP_DAYS" -gt 0 ]; then
  find "$TARGET" -maxdepth 1 -type f \( -name 'famquest-*.dump' -o -name 'uploads-*.tar.gz' \) \
    -mtime +"$KEEP_DAYS" -delete
fi
echo "Backup gespeichert: $TARGET/famquest-$STAMP.dump, $TARGET/uploads-$STAMP.tar.gz"
for suffix in $EXTRA; do echo "  dazu: $TARGET/famquest-$suffix-$STAMP.dump"; done
