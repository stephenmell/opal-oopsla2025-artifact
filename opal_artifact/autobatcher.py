import concurrent.futures
from env import *
from threading import Thread, RLock, Condition
from asyncio import Future, AbstractEventLoop
import concurrent
import asyncio
import time

@dataclass(frozen = True)
class DynamicWith:
    mgr : typing.ContextManager[Object]
    
    def __del__(self):
        print("del")
        self.mgr.__exit__(None, None, None)

T = TypeVar("T")
def dynamic_with(mgr : typing.ContextManager[T]) -> Tuple[DynamicWith, T]:
    return DynamicWith(mgr), mgr.__enter__()

I = TypeVar("I")
O = TypeVar("O")
@dataclass
class AutobatcherInstance(Generic[I, O]):
    handler: Callable[[Tuple[I, ...]], Tuple[O, ...]]
    thread : Thread
    lock : RLock
    condition : Condition
    pending : List[Tuple[I, Optional[AbstractEventLoop], Continuation[O]]]
    is_started : bool
    is_done : bool

    def __init__(self, handler: Callable[[Tuple[I, ...]], Tuple[O, ...]]):
        self.handler = handler
        self.thread = Thread(target=self._handle_forever, daemon=True)
        self.lock = RLock()
        self.condition = Condition(self.lock)
        self.pending = []
        self.is_started = False
        self.is_done = False
        self.wait_time = 0.001
    
    def start(self):
        with self.lock:
            assert not self.is_started
            self.is_started = True
            self.thread.start()
        return self

    def stop(self):
        with self.lock:
            assert self.is_started and not self.is_done
            self.is_done = True
            self.condition.notify()

    async def do(self, input: I) -> O:
        loop = asyncio.get_event_loop()
        future: Future[O] = loop.create_future()

        def callback(output: O):
            future.set_result(output)

        with self.lock:
            assert not self.is_done
            self.pending.append((input, loop, callback))
            self.condition.notify()
            # print(global_clock(), ">>", input)
        ret = await future
        # print(global_clock(), "<<", input)
        return ret
    
    def do_thread(self, input: I) -> O:
        loop = None
        future: concurrent.futures.Future[O] = concurrent.futures.Future()

        def callback(output: O):
            future.set_result(output)

        with self.lock:
            assert not self.is_done
            self.pending.append((input, loop, callback))
            self.condition.notify()
            # print(global_clock(), ">>", input)
        ret = future.result()
        # print(global_clock(), "<<", input)
        return ret

    def _handle_forever(self):
        while True:
            with self.lock:
                if len(self.pending) == 0 and not self.is_done:
                    self.condition.wait()
            
            if self.wait_time is not None:
                time.sleep(self.wait_time)

            with self.lock:
                terminate_now = self.is_done
                tasks = self.pending
                self.pending = []

            if len(tasks) > 0:
                # print(global_clock(), "|>")

                t_a = time.perf_counter()
                outputs = self.handler(tuple(i for i, _l, _c in tasks))

                t_b = time.perf_counter()
                # print(global_clock(), "|<")
                for (_input, loop, callback), output in zip(tasks, outputs):
                    if loop is None:
                        callback(output)
                    else:
                        loop.call_soon_threadsafe(callback, output)
                t_c = time.perf_counter()
                print(f"<< {t_b - t_a:.4f} {t_c - t_b:.4f} {len(outputs)}")

            if terminate_now:
                break

@dataclass
class Autobatcher(Generic[I, O]):
    handler: Callable[[Tuple[I, ...]], Tuple[O, ...]]
    current_instance : Optional[AutobatcherInstance[I, O]] = None
    
    def __enter__(self) -> Callable[[I], Coroutine[Object, Object, O]]:
        assert self.current_instance is None
        self.current_instance = AutobatcherInstance(self.handler)
        self.current_instance.start()
        return self.current_instance.do

    def __exit__(self, _exc_type : typing.Any, _exc_value : typing.Any, _exc_tb : typing.Any):
        assert self.current_instance is not None
        self.current_instance.stop()
        self.current_instance = None


@dataclass
class AutobatcherThreaded(Generic[I, O]):
    handler: Callable[[Tuple[I, ...]], Tuple[O, ...]]
    current_instance : Optional[AutobatcherInstance[I, O]] = None
    
    def __enter__(self) -> Callable[[I], O]:
        assert self.current_instance is None
        self.current_instance = AutobatcherInstance(self.handler)
        self.current_instance.start()
        return self.current_instance.do_thread

    def __exit__(self, _exc_type : typing.Any, _exc_value : typing.Any, _exc_tb : typing.Any):
        assert self.current_instance is not None
        self.current_instance.stop()
        self.current_instance = None

async def test():
    # asyncio.get_event_loop().set_task_factory(asyncio.eager_task_factory)
    handler_counter = 0
    def handler(x : Tuple[int, ...]) -> Tuple[Tuple[int, int], ...]:
        nonlocal handler_counter
        ret = tuple((handler_counter, s) for s in x)
        # print(ret)
        print(handler_counter, len(ret))
        handler_counter += 1
        return ret
    _dw, llm = dynamic_with(Autobatcher(handler))
    # with Autobatcher(handler) as llm:
    tasks : List[Awaitable[Tuple[int, int]]] = []
    await asyncio.sleep(0.1)
    for i in range(10):
        for j in range(20000):
            tasks.append(asyncio.create_task(llm(i*10000 + j)))
            await asyncio.sleep(0)
        # time.sleep(1)
        await asyncio.sleep(0.1)
    
    await asyncio.gather(*tasks)
        
if __name__ == "__main__":
    asyncio.run(test())