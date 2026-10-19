# Lab data is a separate mounted app, and reaches the engines only through labelled transfers

Status: accepted, 2026-10-19.

Labs will bring their own measurements: growth curves, RT-qPCR values, sequences and fermentation time courses. Those are measured evidence from a source the project does not control, and none of it may change a prediction. The decision is to give them a fourth mounted app, Lab data, under the same pattern as Strain comparison (ADR-0006): it keeps its own application object, its own error handling and its own test seam, imports neither engine, and is imported by neither.

Some results do need an engine. A fermentation run is compared with Engine 1's simulation of the same conditions. Lab data therefore never imports Engine 1; the shell, which is allowed to import the engines (ADR-0005), attaches one function, `engine1.bridge.simulate_course`, to the Lab data app at mount time. The app calls it once with the lab's own conditions and shows the answer labelled "predicted". Run on its own, Lab data has no such function and says so. This is the explicit transfer: one named function, one direction, in the shell and nowhere else. Later transfers follow the same rule: a lab's growth ratio may be handed to Engine 1 as a user strain, and a lab's fold-change table to the Engine 2 comparison view, each by a labelled hand-over written in the shell, never by an import between the apps.

Alternatives rejected. Putting Lab data inside Engine 1 or Engine 2 would make "measured" mean two things inside one application and would couple a lab's uploads to a model's inputs, which ADR-0004 forbids. Letting Lab data import Engine 1 directly would be simpler but would break the boundary that every other pair of apps keeps and that a test checks.

Results carry the label "Measured, your lab" for the lab's numbers and "Predicted" for the simulation, and a lab result is never fitted to: the comparison reports differences and changes nothing. Calibration would need a design written down before the data are looked at, with data held back to test it, and is future work.
