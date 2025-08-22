### Instructions

Make sure the correct PaSh branch is installed:

```sh
git clone git@github.com:binpash/pash.git
cd pash
git checkout city-llm-annotations
sudo pash/scripts/distro-deps.sh
./pash/scripts/setup-pash.sh
```

Set up your CHAT_GPT key in the `GPT_KEY` variable

```sh
export GPT_KEY=...
```

Run experiments:

```sh
./run.sh
```
