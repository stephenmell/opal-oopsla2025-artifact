from env import *
from nli_nat import *
from nli_list import *
from primout import *
from formatting import *
from trace_printing import *
import semantics
import random
import time






@wrap_foreign_async()
async def slow_coin_flip():
    await asyncio.sleep(1)
    if random.randint(0, 1):
        return "heads"
    else:
        return "tails"

@wrap_foreign_async()
async def str_cat(*args : Object) -> str:
    for arg in args:
        assert isinstance(arg, str)
    
    return "".join(args) # type: ignore

@wrap_foreign()
def f_print(*args : Object):
    print(*args)

@prog
def demo_multi_coin_flip() -> Ws:
    three = nli_nat_lit(3)

    @func
    def each(prev : W) -> Ws:
        return str_cat(prev, slow_coin_flip(), prim(", "))

    f_print(three(prim(""), each))

    return ()