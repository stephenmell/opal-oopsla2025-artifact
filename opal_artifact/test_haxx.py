from env import *
from syntax_builder_haxx import *


if False:
    @prog
    def two(f : Wrapper, x2 : Wrapper, y2 : Wrapper) -> WrappersOrWrapper:
        x3 = f(x2)
        y3 = f(y2)
        return x3, y3

if False:
    @prog
    def foobar(f : Wrapper, x : Wrapper, y : Wrapper) -> WrappersOrWrapper:
        @func
        def two(x2 : Wrapper, y2 : Wrapper) -> WrappersOrWrapper:
            x3 = f(x2)
            y3 = f(y2)
            return x3, y3
        a, b = two(x, y)
        return two
    
if True:
    from trace_printing import *

    @prog
    def foobar(f : W, x : W, y : W) -> Ws:
        @func
        def two(x2 : W, y2 : W) -> Ws:
            x3 = f(x2)
            y3 = f(y2)
            return x3, y3, f(f(x3))
        a, b, c, d = two(x, y)
        return a

    print_func(isolate_prog(foobar))

if False:
    def foob(f) -> Tuple[str, ...]:
        caller = inspect.getframeinfo(inspect.stack()[1][0])
        eq_parts : List[str] = caller.code_context[0].strip().split("=")
        func_name = eq_parts[1].split("(")[0].strip()
        rets = tuple(a.strip() for a in eq_parts[0].split(","))

        assert f == func_name

        return rets
    a, c = foob("foob")
    print(a,c)