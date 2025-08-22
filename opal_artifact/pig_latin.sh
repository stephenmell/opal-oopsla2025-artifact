#!/bin/bash
# https://unix.stackexchange.com/questions/324821/how-do-you-make-a-pig-latin-translator-using-awk
# made by Ralph Ronnquist
C=bcdfghjklmnpqrstvwxyBCDFGHJKLMNPQRSTVWXY
V=aoueiAOUEI
while read -r line ; do
    echo $(echo "$line" | sed 's/\s\+/\n/g' |
        sed "s/\b\([$V]\)\(\w*\)/\1\2-yay/;tx
             s/\b\([$C]\)\(\w\+\)/\2-\1ay/;:x" )
done