"""Cancel a query, then continue using the same solver."""

from std.memory import ArcPointer
from std.testing import assert_equal, assert_true
from cvc5_mojo import Solver, TermManager, Terminator, UnknownExplanation


struct StopFlag(Terminator):
    var requested: Bool

    def __init__(out self):
        self.requested = True

    def terminate(mut self) raises -> Bool:
        return self.requested


def main() raises:
    var tm = TermManager()
    var solver = Solver(tm)
    solver.assertFormula(tm.mkTrue())
    var flag = ArcPointer(StopFlag())
    solver.setTerminator(flag)
    var first = solver.checkSat()
    assert_true(first.isUnknown())
    assert_equal(first.getUnknownExplanation(), UnknownExplanation.INTERRUPTED)
    print("interrupted")

    flag[].requested = False
    assert_true(solver.checkSat().isSat())
    solver.setTerminator(None)
    print("resumed")
