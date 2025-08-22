from env import *
from nli_nat import *
from nli_list import *
from primout import *
from formatting import *
from trace_printing import *
from semantics import (
    reduce_nli_sync as semantics_opp,
    reduce_cbv_weak_sync as semantics_seq,
)
import random
import time





# This file provides a demonstration of how to write and run Opal programs.





# In order to do much with Opal, external calls must be provided. Simple, synchronous
# ones can be defined as follows, with the @wrap_foreign() decorator. Keep in mind
# that these can contain arbitrary Python code, which will execute verbatim. This one
# simply wraps `print`, but it will execute as soon as the arguments are all values---
# the call won't necessarily be sequenced with respect to other print calls. See the
# paper for a more detailed discussion of external call sequencing.
@wrap_foreign()
def print_asap(*args):
    print("FROM OPAL:", *args)

# Crucially, some external calls may be long running. These can be defined as Python
# "async" coroutines (with the `async` keyword), so as not to block the interpreter.
# They can be wrapped with the `@wrap_foreign_async()` decorator. This one simulates
# an LLM: it sleeps (is slow) and produces a nondeterministic output (a coin flip).
@wrap_foreign_async()
async def slow_coin_flip():
    await asyncio.sleep(1)
    if random.randint(0, 1):
        return "heads"
    else:
        return "tails"

# We want to be able to concatenate native Python strings, so similarly to how we
# did for `print`, we wrap concatenation for use by Opal.
@wrap_foreign()
def str_cat(*args):
    for arg in args:
        assert isinstance(arg, str)
    
    return "".join(args)

# Finally, Opal functions can be defined with the @prog decorator. The code in such
# functions will be converted to terms in Opal. (Under the hood, this uses symbolic
# execution.) In this demo example, we will construct a list ["A", "B", "C"], and
# then we will fold over it, performing a "slow coin flip" for each element of the
# list and building up a string containing both the list element and the coin flip
# result.
@prog
def demo_multi_coin_flip():
    # To define (nested) functions, we have to use the `@func` decorator. (This is
    # required to make symbolic execution work properly.) This function is called
    # `abc_builder` and takes arguments `self` and `append`.
    @func
    def abc_builder(self, append):
        # Function calls are straightforward. In order to take an external, primitive
        # Python value and include it in Opal, we have to use the `prim` construct.
        # This function calls `append` three times, with arguments "A", "B", and "C".
        # On each call, the old `self` is shadowed by the new one. The last one is
        # returned from the function.
        self = append(self, prim("A"))
        self = append(self, prim("B"))
        self = append(self, prim("C"))
        return self
    
    # Here, we call a library function `list_build` (from "nli_list.py") on the
    # list builder to get the list ["A", "B", "C"], bound to `abc`. (Because we're
    # using Church encodings, this is actually a no-op, but it aids readability.)
    abc = list_build(abc_builder)

    # Next, we're going to fold over the list `abc`. Because Python has limited
    # support for anonymous functions, here we define the function to fold with
    # and name it `each`. It takes two arguments: the previous accumulator state,
    # `prev`, and the current list value, `value`.
    @func
    def each(prev, value):
        # We call our external `print_asap` function with the constant string
        # "looping over" and the current list value `value`. Note that, since
        # this statement has no data-dependency on `prev` this will execute
        # for each list value soon as it is known, even if `each` has not finished
        # executing for previous values of the list.
        print_asap(
            prim("looping over"),
            value,
        )

        # Here we call our external `slow_coin_flip`, concatenate it with several
        # other strings, and return that as the next accumulator state. The coin
        # flip will take 1 second to execute.
        return str_cat(
            prev,
            value,
            prim(": "),
            slow_coin_flip(),
            prim("; "),
        )

    # Here is where we actually fold over the list `abc`, with initial accumulator
    # state being the primitive empty string.
    result = list_fold(abc, prim(""), each)

    # As soon as the fold is complete, we'll print its result.
    print_asap(result)

    # We'll also print the constant string "foobar". Remember that, since this has
    # no data-dependencies, it will happen immediately, despite occuring almost
    # at the end of the program.
    print_asap(prim("foobar"))

    # Finally, we'll return the string "hello world!".
    return_value = prim("hello world!")
    return return_value


# To see the advantage of opportunistic evaluation, you can switch to the sequential
# semantics and compare the running time: it should go from 1 second (3 parallel
# 1-second coin flips) to 3 seconds (3 sequential 1-second coin flips).

semant = semantics_opp       # Opportunistic semantics
# semant = semantics_seq     # Traditional, sequential semantics

# To aid in debugging, we can optionally print the execution trace. This will show
# each step of reduction, with the before and after steps side-by-side. It is
# illustrative, but quite verbose.

show_trace = False
# show_trace = True

# The remaining code does not need to be modified. It performs symbolic execution
# to build the term `expr` (`isolate_prog`) and then executes and prints it.
expr = isolate_prog(demo_multi_coin_flip)

t_start = time.perf_counter()
if not show_trace:
    execution_trace = tuple(semant(expr))
    print()
    print("FINAL TERM:")
    print_func(execution_trace[-1] if execution_trace else expr)
else:
    print_twocolumn_trace(expr, semant)
t_end = time.perf_counter()

print(f"\nTime taken: {(t_end - t_start):.1f} s")