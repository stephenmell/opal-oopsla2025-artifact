FROM debian:10
# SHELL ["/bin/bash", "-c"]
## Necessary to avoid interactive responses in installations
ENV DEBIAN_FRONTEND=noninteractive
RUN sed -i s/deb.debian.org/archive.debian.org/g /etc/apt/sources.list
RUN apt-get update -y && apt-get install -y git sudo

## Install pyenv to install python3.8
RUN apt install -y make build-essential libssl-dev zlib1g-dev libbz2-dev libreadline-dev libsqlite3-dev wget curl llvm libncurses5-dev libncursesw5-dev xz-utils tk-dev libffi-dev liblzma-dev python-openssl
RUN curl https://pyenv.run | bash

## Add the necessary pyenv post-installation commands in .bashrc
RUN echo 'export PATH="$HOME/.pyenv/bin:$PATH"' >> /root/.bashrc
RUN echo 'eval "$(pyenv init -)"' >> /root/.bashrc
RUN echo 'eval "$(pyenv virtualenv-init -)"' >> /root/.bashrc

## Note that after this point we need to source /root/.bashrc before executing something with python3.8 in the Dockerfile

## Install and set python 3.8.13 as the global python version

# ENV LANG en_US.UTF-8
# ENV LANGUAGE en_US.UTF-8
# ENV LC_COLLATE C
# ENV LC_ALL en_US.UTF-8

ENV PASH_TOP=/opt/pash

RUN bash -c "source /root/.bashrc && pyenv install -v 3.10.18 && pyenv global 3.10.18"

# download PaSh
RUN git clone https://github.com/binpash/pash.git /opt/pash
RUN cd /opt/pash && git checkout 91ea5f71c0c93e1ba8697b0d847dd95125b567d7
# RUN cd /opt/pash && git checkout city-llm-annotations
RUN bash -c "cd /opt/pash && source /root/.bashrc && bash /opt/pash/scripts/distro-deps.sh -o"
RUN bash -c "cd /opt/pash && source /root/.bashrc && yes | bash /opt/pash/scripts/setup-pash.sh -o"

# RUN bash -c "source /root/.bashrc && pip install torch --index-url https://download.pytorch.org/whl/cpu"
RUN bash -c 'source /root/.bashrc && pip install "async_lru == 2.0.5" "openai == 1.92.2" "aiohttp == 3.12.13" "torch == 2.7.1" "transformers == 4.53.0" "json_stream == 2.3.3" "termcolor == 2.4.0" "flask == 3.1.1" "jsonstream == 0.0.1"'
# COPY . /root/opal
# RUN bash -c "source /root/.bashrc && pip install /root/opal/"

RUN curl https://sh.rustup.rs -sSf | sh -s -- -y
ENV PATH="/root/.cargo/bin:${PATH}"

# FROM debian:bookworm
# 
# # Install base utilities
# RUN apt-get update && apt-get install -y sudo git
# 
# RUN git clone https://github.com/binpash/pash /root/pash
# # RUN cd /root/pash && sudo ./scripts/distro-deps.sh
# # RUN cd /root/pash && ./scripts/setup-pash.sh
# COPY . /root/opal
# RUN wget https://repo.anaconda.com/miniconda/Miniconda3-py311_23.5.2-0-Linux-x86_64.sh -O /tmp/miniconda.sh
# RUN /bin/bash /tmp/miniconda.sh -b -p /opt/conda
# 
# RUN /opt/conda/bin/pip3 install torch==2.1.0+cpu --index-url https://download.pytorch.org/whl/cpu
# 
# ADD monoprune /root/project/monoprune
# 
# RUN /opt/conda/bin/pip3 install -e /root/project/monoprune
# 
# ENV PATH="$PATH:/opt/conda/bin"