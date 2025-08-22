#!/bin/bash

comma_sep() {
  local -n comma_sep__dest=$1; shift || return
  local IFS=,
  comma_sep__dest=$*
}

get_next_tok () {
    comma_sep args "${@}"
    # echo "get_next_tok($args)" >&2
    # curl -s http://localhost:5001/model \
    curl -s "${CDM_ENDPOINT}" \
        -H "Content-Type: application/json" \
        -d "[$args]" | jq -r '.[0]'
}

declare -A tok_mapping=(
    ["19779"]=' {"'
    ["6259"]='person'
    ["1298"]='":'
    ["366"]=' "'
    ["44484"]='Alice'
    ["1600"]='",'
    ["15252"]='object'
    ["18040"]='apple'
    ["8344"]='rec'
    ["48137"]='ipient'
    ["4871"]='class'
    ["9830"]='mate'
    ["22510"]='num'
    ["62"]='_'
    ["48205"]='objects'
    ["1160"]=' 20'
    ["11"]=','
    ["541"]='ip'
    ["2334"]='ients'
    ["642"]=' 5'
    ["92"]='}'
)

toks=(48 25 5045 1820 468 1160 22514 290 642 28999 13 1002 5045 1820 36319 262 22514 21894 1022 262 28999 11 703 867 857 1123 530 651 30 198 40386 25 19779 6259 1298 366 14967 1820 1600 366 15252 1298 366 18040 1600 366 8344 48137 1298 366 4871 9830 1600 366 22510 62 48205 1298 1160 11 366 22510 62 8344 541 2334 1298 642 92 198 198 48 25 14862 468 1315 5054 290 513 2460 13 1002 14862 36319 262 5054 21894 1022 262 2460 11 703 867 857 1123 530 651 30 198 40386 25)
str=""


while : ; do
    next_tok="$(get_next_tok "${toks[@]}")"
    next_str="${tok_mapping["$next_tok"]}"
    echo $next_str
    toks+=("$next_tok")
    str+="$next_str"

    if jq -e . >/dev/null 2>&1 <<<"$str"; then
        # echo $str
        break
    fi
done