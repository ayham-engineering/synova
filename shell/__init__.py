"""The shell: the application a visitor actually meets.

It owns the landing page, the shared layout, the palette and the
self-hosted fonts, and mounts Engine 1 and Engine 2 beneath it. It
imports both engines; neither engine imports it, and neither imports the
other (ADR-0005).
"""
