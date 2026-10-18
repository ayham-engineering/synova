"""Engine 1: the predicted-evidence counterpart to Engine 2.

Until the batch kinetics model is ported (see docs/ENGINEERING_v2.md, cycle
22), this package serves a holding page and nothing else. It makes no
prediction. The retired Ghose-Tyagi engine lives in `legacy/engine1` and is
not imported from here, so nothing it computes can reach a visitor.
"""
