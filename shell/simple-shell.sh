#!/bin/bash

## TODO: Modify prompt to make jokes similar in size, because now they are not

gpt_jokes () {
    echo "cats"
    echo "kangaroos"
    echo "cows"
    echo "dogs"
    echo "camels"
}

pure () {
    ../opal_artifact/pig_latin.sh
}

gpt_jokes | xargs -L 1 ./joke.sh | pure
