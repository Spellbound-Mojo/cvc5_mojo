"""The solver polls the terminator on the thread executing the query."""

struct Terminator:
    def terminate(mut self) raises -> Bool:
        ...
