# usage: many.sh router in.txt outprefix seconds "LS LP tag" ...
R=$1; I=$2; O=$3; S=$4; shift 4
for a in "$@"; do set -- $a; ./$R $I $O$3.out $S 0 $1 $2 > $O$3.log 2>&1 & done; wait
for f in $O?.log; do echo "$(basename $f .log) $(tail -1 $f | cut -c10-190)"; done
