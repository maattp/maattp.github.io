# front and rear pictures of vehicles: bash lot.sh out name... (6 per picture)
cd "$(dirname "$0")"; o=$1; shift; W=${W:-1700} H=${H:-950} node park.mjs data/shots/$o "$@" </dev/null
