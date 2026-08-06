#!/bin/bash
# Audio mix: conditioned VO + ducked bed + SFX bus -> mastered track.
#
#   bash tools/mix.sh [bed.wav] [out.wav]
#
# Ordering rules that are NOT optional:
#
#  * Condition the VO BEFORE anything else. Measure it first — a1's was 25dB
#    under target, and a flat gain to reach -14 both clipped and lifted the room
#    tone into audible hiss. Denoise has to precede the gain.
#  * Sum with amerge+pan, never amix (amix averages, ~-6dB, on this machine).
#  * The VO feeds TWO consumers (sidechain key + merge) so it must be asplit
#    explicitly — auto fan-out desyncs the branches and the graph ends early,
#    silently truncating the end of the CTA (traps.md #11).
#  * loudnorm LAST, output forced to 48kHz. loudnorm emits 96k and resampling
#    after a combine drifts audio behind picture.
#  * Pin the length in its OWN pass afterwards. Chaining apad onto the loudnorm
#    chain does not work — loudnorm's trim happens downstream of the pad, so the
#    padding is applied then cut off again (traps.md #13).
set -e
cd "$(dirname "$0")/.."

DUR=$(python3 -c "import json;print(json.load(open('ad.json'))['duration'])")
NAME=$(python3 -c "import json;print(json.load(open('ad.json'))['name'])")
BED_SRC="${1:-$(python3 -c "import json;print(json.load(open('ad.json'))['audio']['bed']['file'])")}"
OUT="${2:-audio/${NAME}_master.wav}"
eval "$(python3 - <<'PY'
import json
a=json.load(open('ad.json'))['audio']
v,b=a['vo'],a['bed']['duck']
print(f"HP={v['highpass']}; NR={v['denoise_nr']}; NF={v['denoise_nf']}")
print(f"CT={v['comp_threshold']}; CR={v['comp_ratio']}; GAIN={v['gain_db']}; LIM={v['limit']}")
print(f"BEDDB={json.load(open('ad.json'))['audio']['bed']['db']}")
print(f"DT={b['threshold']}; DR={b['ratio']}; DA={b['attack']}; DRel={b['release']}")
t=json.load(open('ad.json'))['audio']['target']
print(f"I={t['lufs']}; TP={t['tp']}; LRA={t['lra']}")
PY
)"

VO=audio/vo_clean.wav
ffmpeg -y -v warning -i "${NAME}_assembly.mov" -vn -c:a pcm_s24le -ar 48000 audio/vo_raw.wav
ffmpeg -y -v warning -i audio/vo_raw.wav \
  -af "highpass=f=${HP},afftdn=nr=${NR}:nf=${NF}:tn=1,acompressor=threshold=${CT}:ratio=${CR}:attack=6:release=140:makeup=1,volume=${GAIN}dB,alimiter=limit=${LIM}:level=disabled" \
  -c:a pcm_s24le -ar 48000 "$VO"

ffmpeg -y -v warning -i "$BED_SRC" -t "$DUR" \
  -af "afade=in:st=0:d=0.8,afade=out:st=$(python3 -c "print($DUR-1.5)"):d=1.5" \
  -ac 2 -ar 48000 -c:a pcm_s24le /tmp/bed_prepped.wav

ffmpeg -y -v warning -i "$VO" -i /tmp/bed_prepped.wav -i audio/sfx_bus.wav \
  -filter_complex "\
[0:a]apad=whole_dur=${DUR},atrim=0:${DUR},asetpts=N/SR/TB,asplit=2[vo1][vokey];\
[1:a]apad=whole_dur=${DUR},atrim=0:${DUR},asetpts=N/SR/TB,volume=${BEDDB}dB[bedlvl];\
[2:a]apad=whole_dur=${DUR},atrim=0:${DUR},asetpts=N/SR/TB[sfxpad];\
[bedlvl][vokey]sidechaincompress=threshold=${DT}:ratio=${DR}:attack=${DA}:release=${DRel}:makeup=1[bedduck];\
[vo1][bedduck][sfxpad]amerge=inputs=3,pan=stereo|c0=c0+c2+c4|c1=c1+c3+c5[sum]" \
  -map "[sum]" -c:a pcm_s24le -ar 48000 /tmp/presum.wav

MEAS=$(ffmpeg -hide_banner -i /tmp/presum.wav -af loudnorm=I=$I:TP=$TP:LRA=$LRA:print_format=json -f null - 2>&1 \
  | python3 -c "import sys,json,re;t=sys.stdin.read();m=re.search(r'\{[^{}]*input_i.*?\}',t,re.S);print(json.dumps(json.loads(m.group(0))))")
LN=$(python3 -c "
import json,sys
d=json.loads('''$MEAS''')
print('loudnorm=I=$I:TP=$TP:LRA=$LRA:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true'
      % (d['input_i'],d['input_tp'],d['input_lra'],d['input_thresh'],d['target_offset']))")

ffmpeg -y -v warning -i /tmp/presum.wav -af "$LN" -c:a pcm_s24le -ar 48000 /tmp/ln_out.wav
ffmpeg -y -v warning -i /tmp/ln_out.wav -af "apad=whole_dur=${DUR},atrim=0:${DUR}" \
  -c:a pcm_s24le -ar 48000 "$OUT"

echo "=== $OUT ==="
ffmpeg -hide_banner -i "$OUT" -af loudnorm=print_format=summary -f null - 2>&1 \
  | grep -E "Input (Integrated|True Peak|LRA)"
ffprobe -v error -show_entries stream=sample_rate,duration -of default=noprint_wrappers=1 "$OUT"
