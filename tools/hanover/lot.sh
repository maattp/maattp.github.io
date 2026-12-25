# every vehicle, day then night: bash lot.sh outdir   (sheets <name>.jpg, <name>-n.jpg)
cd "$(dirname "$0")"; o=${1:-shots-cars/lot}; mkdir -p $o; for g in "f150 ram model3 civic tucson q7 bronco suburban compass" "passat camaro corvette cruze mustang sprinter cascadia dump crownvic" "explorer tractor viper suvgen pickup90 cessna piper harley schoolbus" "firetruck ambulance garbage towtruck postvan service minivan hatch compact"; do
VIEWS=${VIEWS:-f,r,s,l,k,R} node park.mjs $o $g </dev/null; [ -n "$NIGHT" ] && VIEWS=${NV:-f,r} LIT=15 TOD=22.3 COLS=2 TAG=-n node park.mjs $o $g </dev/null; done
