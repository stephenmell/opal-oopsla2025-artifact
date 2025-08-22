import aiohttp
from env import *
import socket
import os
import subprocess
import time
from env_openai import *
import cd_model_client

RUN_SCRIPT_PATH = os.path.join(os.path.dirname(__file__), "cd_model_server.sh")


def get_free_port():
    sock = socket.socket()
    sock.bind(('', 0))
    ret = sock.getsockname()[1]
    sock.close()
    return ret

class CDModelServer:
    _port : Optional[int] = None
    _proc : Optional[subprocess.Popen] = None
    
    def start(self):
        assert self._port is None
        self._port = get_free_port()
        self._proc = subprocess.Popen([RUN_SCRIPT_PATH, str(self._port)])
        self._wait_for_start()
        print("MODEL SERVER INITIALIZED")
    
    def get_endpoint(self):
        return f"http://localhost:{self._port}/model"

    def _wait_for_start(self):
        # need to wait for it to initialize
        while True:
            time.sleep(1)
            try:
                cd_model_client.do_sample_sync(self.get_endpoint(), tuple(range(100)))
                break
            except aiohttp.ClientConnectorError:
                print(".")
                continue

    def stop(self):
        assert self._proc is not None
        self._proc.kill()
        print("MODEL SERVER STOPPED")

if __name__ == "__main__":
    srv = CDModelServer()
    print(srv.start())
    import time
    time.sleep(10)
    srv.stop()
    print("done")