from env import *
import socket
import os
import subprocess
import time
from env_openai import *
import aiohttp

RUN_SCRIPT_PATH = os.path.join(os.path.dirname(__file__), "../openai_determinizer/run.sh")


def get_free_port():
    sock = socket.socket()
    sock.bind(('', 0))
    ret = sock.getsockname()[1]
    sock.close()
    return ret

class RecordReplayServer:
    _port : Optional[int] = None
    _proc : Optional[subprocess.Popen] = None

    def start_replay(self, recording_path : str):
        return self._start("REPLAY", recording_path)
    
    def _start(self, mode : Union[Literal["RECORD"], Literal["REPLAY"]], recording_path : str):
        assert self._port is None
        self._port = get_free_port()
        self._proc = subprocess.Popen([RUN_SCRIPT_PATH, mode, recording_path, str(self._port)])
        self._wait_for_start()
        print("REPLAY SERVER INITIALIZED")
    
    def get_openai_base(self):
        return f"http://localhost:{self._port}/v1"

    def get_openai_sync(self):
        return OpenAI(api_key = "dummy", base_url = self.get_openai_base())
    
    def get_openai_async(self):
        return AsyncOpenAI(api_key = "dummy", base_url = self.get_openai_base())

    def get_wikipedia_base(self):
        return f"http://localhost:{self._port}"

    def _wait_for_start(self):
        async def do():
            async with aiohttp.ClientSession() as session:
                async with session.get(f"http://localhost:{self._port}/WAIT_FOR_START") as resp:
                    await resp.text()

        # need to wait for it to initialize
        while True:
            time.sleep(1)
            try:
                asyncio.run(do())
                break
            except aiohttp.ClientConnectorError:
                print(".")
                continue

    def stop(self):
        assert self._proc is not None
        self._proc.kill()
        print("REPLAY SERVER STOPPED")

if __name__ == "__main__":
    srv = RecordReplayServer()
    print(srv.start_replay("/home/sm1/projects/oopsla2024/openai_determinizer/recordings/stot-0.json"))
    import time
    time.sleep(10)
    srv.stop()
    print("done")