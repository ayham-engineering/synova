# One shell application mounts both engines; the engines stay separate apps

Both engines are deliberately separate FastAPI applications, and `engine1/app.py`
says why in its own docstring: a shared app object would be the first quiet step
toward the fusion ADR-0004 forbids. Giving the project a usable interface put
that separation under pressure, because a user needs one address, one visual
language and one place to learn what the tool does — not two unstyled servers on
two ports. We decided on a third application at the repo root that owns the
landing page, the shared templates, the stylesheet and the self-hosted fonts, and
mounts the two engine apps beneath it. Neither engine imports the other, neither
imports the shell, and each keeps its own exception handlers and its own test
seam.

The alternatives were worse in specific ways. Making Engine 2 the host and
mounting Engine 1 under it would make one engine structurally the parent of the
other, which is exactly the asymmetry the architecture avoids — the two engines
are peers reporting different kinds of evidence, and the module graph should say
so. Collapsing both into one application and re-registering their routers would
destroy the seam every existing test is written through, and would put Engine 1's
out-of-cited-bounds handler and Engine 2's reference-data handler in one
exception namespace where a future edit could silently apply one engine's error
policy to the other. Two wholly separate frontends sharing only a stylesheet
would keep the separation perfectly and hand the user two addresses, two
navigation models and no single place where the measured-versus-predicted
distinction is ever stated.

The distinction ADR-0004 protects is between measured and predicted evidence
being fused into one *number*. A mount fuses no number: it composes two
independently-labelled applications behind one origin. What the shell does add is
a screen where a reader could confuse the two, and that risk is answered
structurally rather than by convention — every engine result page carries a
permanent evidence label, read from Engine 1's existing `evidence_type` field
rather than hard-coded in a template, the landing page teaches the distinction
before a user reaches either engine, and no view shows both engines' results
together.

This is worth deciding explicitly because it is easy to erode by increments and
expensive to restore. Each step toward fusion is individually reasonable — a
shared helper that reads both results, a comparison page, a summary line
combining a ranking with a candidate list — and by the time one number carries
both, the separation exists only in documentation. Recording the boundary here
means the next person to reach for a shared module knows they are crossing a line
rather than tidying up.
