#!/usr/bin/env bash
# Takes the wiki's pictures of islands, people and scenes with the game itself (which lies beside this folder and is built).
set -euo pipefail
cd "$(dirname "$0")/.."
game=../IslandIHardlyKnowHer/src/Island.App/bin/Release/net10.0/Island.dll
out="$PWD/data/scenes"
data="$(mktemp -d)"
mkdir -p "$out"
take() { local name="$1"; shift; ISLAND_DATA="$data" dotnet "$game" --windowless --seed 1 --capture-raw --capture "$out/$name.png" "$@" >/dev/null 2>&1 || echo "failed: $name"; }
for i in home:0,20,78,0,-13 village:0,24,92,0,-14 town:0,30,118,0,-14 wild:0,28,118,0,-12 lighthouse:0,20,78,0,-6 resort:0,24,88,0,-14 outpost:0,22,82,0,-13 jungle:0,26,112,0,-11 fishfarm:0,18,66,0,-13 \
    airstrip:0,26,100,0,-13 goats:0,20,76,0,-13 pirates:0,15,58,0,-13 cove:-30,20,62,-26,-15 startup:0,16,64,0,-12 taxhaven:0,13,46,0,-13 club:0,22,74,0,-15 sandbar:0,11,30,0,-13; do
    take "island-${i%%:*}" --frames 30 --time 36000 --at "${i%%:*}" --camera "${i#*:}"
done
take island-reef --frames 30 --time 27000 --at reef --camera 0,16,62,0,-13
take sunset --frames 30 --time 36744 --at home --camera -20,4,70,-10,4
take night --frames 30 --time 37050 --at village --camera 20,6,44,25,-4
take storm --frames 60 --time 36000 --storm 1 --at home --camera 20,4,70,15,0
take dawn --frames 30 --time 35370 --at home --camera -60,5,40,-60,2
take street-village --frames 30 --time 36000 --at village --camera 14,6,34,20,-6
take street-town --frames 30 --time 36000 --at town --camera 26,9,40,30,-12
take town-square --frames 120 --time 36000 --start-at town:jobs
take palms --frames 30 --time 36300 --at jungle --camera 10,16,34,15,-6
take resort-pool --frames 30 --time 36000 --at resort --camera 10,11,34,10,-16
take club-pool --frames 30 --time 36000 --at club --camera 0,11,30,0,-18
take parliament --frames 30 --time 36000 --at goats --camera -22,12,30,-30,-16
take pirates-home --frames 30 --time 36000 --at pirates --camera 4,9,30,8,-10
take cove-cave --frames 120 --time 36000 --start-at cove
take wreck --frames 30 --time 36000 --start-at wild --at reef --camera 6,-1,20,20,-10
take people --frames 2 --gallery doug,shop,market,cafe,clinic --camera 0,31.05,3.0,0,-2
take islanders --frames 2 --gallery p@180@0.0.0.2.1.0.0,p@180@1.2.1.5.2.0.1,p@180@0.4.2.7.0.3.2,p@180@1.1.3.4.4.0.3,p@180@0.5.4.9.6.2.4 --camera 0,31.05,3.0,0,-2
rm -r "$data"
