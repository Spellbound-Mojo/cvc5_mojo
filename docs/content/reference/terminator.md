# Terminator

Use a `Terminator` to interrupt a running query. Implement `terminate` on
a Mojo struct and register an `ArcPointer` to it with `Solver.setTerminator`.
The solver polls the callback on its query thread, including at the start of
the query. Keep the check short and avoid calling back into the solver.

<!-- example: docs/examples/terminator.mojo -->

A return value of `True` interrupts this query. For `checkSat` the result is
`unknown` with explanation `UnknownExplanation.INTERRUPTED`. The callback
remains connected for later queries. Change its state, replace it with another
callback, or call `solver.setTerminator(None)` to disconnect it.

The solver retains the callback until replacement, disconnection, or solver
deletion. A callback that raises interrupts the query and the Mojo call raises
an error. You can use the solver again. The example changes its flag between
calls on one thread. For cancellation from a different thread, use synchronized
state and keep the solver on its original thread.

The upstream reference below also describes Python's GIL and
`KeyboardInterrupt`. Those details apply only to Python. In Mojo, signal
cancellation through the state your callback reads.

<!-- api: Terminator -->
