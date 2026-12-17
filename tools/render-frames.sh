#!/bin/sh
# Render the rotating-view frames inside one kicad-cli environment.
# Usage: render-frames.sh DIR STEP SIZE ZOOM   (DIR/board.kicad_pcb in, DIR/frameNNN.png out)
# RENDER_JOBS sets the number of parallel renders (default: the number of CPUs).
set -e
export dir="$1" step="${2:?step}" size="${3:?size}" zoom="${4:?zoom}"
export cli="${KICAD_CLI:-kicad-cli}"
# shellcheck disable=SC2016  # expanded by the inner shell
frame='
  set -e
  i=$(($1 / step))
  [ $((i % 10)) -ne 0 ] || echo "render: frame $i"
  # kicad-cli locks the project file next to the board, and a file in the temporary directory
  board="$dir/board$i"
  mkdir "$board.tmp"
  cp "$dir/board.kicad_pcb" "$board.kicad_pcb"
  TMPDIR="$board.tmp" $cli pcb render --width "$size" --height "$size" --zoom "$zoom" --background transparent \
    --rotate "0,-$1,45" -o "$dir/$(printf "frame%03d" "$i").png" "$board.kicad_pcb" >/dev/null
  rm -rf "$board".*
'
# The first frame runs alone, because it creates the KiCad settings in a new container
sh -c "$frame" sh 0
seq "$step" "$step" 359 | xargs -P "${RENDER_JOBS:-$(getconf _NPROCESSORS_ONLN)}" -n 1 sh -c "$frame" sh
