
ten () {
    echo "0"
    echo "1"
    echo "2"
    echo "3"
    echo "4"
    echo "5"
    echo "6"
    echo "7"
    echo "8"
    echo "9"
}

D="$(dirname "$0")"
ten | xargs -L 1 "$D/cd_one.sh"