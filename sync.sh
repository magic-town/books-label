#!/usr/bin/env bash
# sync.sh — Boutique Zepeda
# Uso: bash sync.sh   (desde la raíz del repo, al empezar y al terminar el día)
#
# 1. Hace commit de todo lo local.
# 2. Integra origin/main. Si las dos máquinas cambiaron lo mismo (conflicto),
#    gana siempre la versión de la máquina de Sonia (SONIA_HOST), en cualquier
#    archivo, y el script sigue. La versión descartada no se pierde: queda en
#    el historial y el commit de sync lista los archivos afectados.
# 3. Push a main (reintenta si la otra máquina subió algo mientras tanto).
#
# Solo se detiene si no hay conexión con GitHub; en ese caso no se pierde
# nada: basta con volver a correrlo.

set -euo pipefail

SONIA_HOST="envy"
INTENTOS=3

cd "$(dirname "$0")"
HOST="$(hostname)"
echo "🔄 Sincronizando desde $HOST..."

# Resuelve los conflictos de un merge en curso a favor de SONIA_HOST.
resolver_conflictos() {
    local conflictos etapa f descartado
    conflictos=$(git diff --name-only --diff-filter=U)
    [[ -n "$conflictos" ]] || return 1   # el merge falló por otra causa

    if [[ "$HOST" == "$SONIA_HOST" ]]; then
        etapa=2; descartado="MERGE_HEAD"    # esta máquina es la de Sonia
    else
        etapa=3; descartado="HEAD"          # lo remoto viene de Sonia
    fi
    descartado=$(git rev-parse --short "$descartado")

    while IFS= read -r f; do
        if git cat-file -e ":$etapa:$f" 2>/dev/null; then
            git checkout -q "$( ((etapa == 2)) && echo --ours || echo --theirs )" -- "$f"
            git add -- "$f"
        else
            git rm -q -- "$f"               # Sonia lo borró: se borra
        fi
        echo "📌 Conflicto en $f → se conserva la versión de $SONIA_HOST."
    done <<< "$conflictos"

    git commit -q -m "sync: $HOST · $(date '+%Y-%m-%d %H:%M:%S') · conflictos a favor de $SONIA_HOST" \
        -m "Versión descartada en $descartado:" \
        -m "$(sed 's/^/- /' <<< "$conflictos")"
    echo "   (La otra versión quedó guardada en el commit $descartado.)"
}

# ── 0. Merge a medias de una corrida interrumpida ─────────────────────────
if [[ -f .git/MERGE_HEAD ]] && [[ -n "$(git diff --name-only --diff-filter=U)" ]]; then
    resolver_conflictos
fi

# ── 1. Commit local ───────────────────────────────────────────────────────
git add -A
if git diff --cached --quiet && [[ ! -f .git/MERGE_HEAD ]]; then
    echo "ℹ️  Sin cambios locales nuevos."
else
    git commit -q -m "sync: $HOST · $(date '+%Y-%m-%d %H:%M:%S')"
    echo "💾 Cambios locales guardados en un commit."
fi

# ── 2 y 3. Integrar remoto y subir ────────────────────────────────────────
for ((i = 1; i <= INTENTOS; i++)); do
    if ! git fetch -q origin main; then
        echo "❌ Sin conexión con GitHub. No se perdió nada: vuelve a correr bash sync.sh"
        exit 1
    fi
    if ! git merge -q --no-edit origin/main >/dev/null 2>&1; then
        if ! resolver_conflictos; then
            git merge --abort 2>/dev/null || true
            echo "❌ No se pudieron integrar los cambios de GitHub. Avísale a Gabriel."
            exit 1
        fi
    fi
    if error_push=$(git push -q origin main 2>&1); then
        echo "✅ Sync completado."
        exit 0
    fi
    # Solo se reintenta si la otra máquina se adelantó; un error de permisos no se arregla así
    if ! grep -qE 'fetch first|non-fast-forward|cannot lock ref' <<< "$error_push"; then
        echo "❌ GitHub no aceptó la subida. Tus cambios están guardados en un commit local. Avísale a Gabriel:"
        echo "$error_push"
        exit 1
    fi
    echo "↻ La otra máquina subió cambios mientras tanto; reintentando..."
done

echo "❌ No se pudo subir después de $INTENTOS intentos. Vuelve a correr bash sync.sh"
exit 1
