# A lab's growth ratio is handed to Engine 1 and to Strain comparison by labelled links, and never enters a ranking

Status: accepted, 2026-10-20.

Lab data (ADR-0011) computes a growth ratio from a lab's own plate by the Trivellin et al. method (ADR-0010). Two places may show it. Engine 1 can simulate a batch of the lab's strain, and Strain comparison can show the lab's row. Both follow ADR-0011's rule: no app imports another; Lab data writes a link whose address carries only the numbers shown on its page, and the receiving page reads them from the address and labels them.

Engine 1 accepts the ratio only when the lab says its reference strain, the one grown beside its strain, is CEN.PK113-7D, the strain the model's parameters are for. Otherwise the ratio would be applied to a different baseline, so Lab data offers no link and says why and what to change. The simulation uses the lab wells as the replicate set and the reference wells as the reference spread, exactly as a Trivellin strain's replicates are used, keeps the tag "From your data" inside a result labelled predicted, and shows the no-growth count as k of n.

Strain comparison shows the lab's measurement in its own panel after the ranked table, labelled "Measured, your lab". The row is excluded from the average rank and from the robustness number: nothing in the comparison reads it, and a test shows the ranked-table section of the page is byte-identical with and without it, for one phenotype and two conditions. When the lab's protocol differs from Trivellin et al.'s in any recorded field (medium, plate format, temperature, instrument, signal type, blank correction) the panel says "Different protocol, not directly comparable". A ratio between two strains grown together under one protocol is internally consistent even then, so it is still shown, but the lab's raw growth rates are never placed beside the table's.

With a blank supplied, µmax is computed both without and with the blank subtracted, both labelled; the value without subtraction, which is how Trivellin et al. computed theirs, is the one that goes beside their table.

Alternatives rejected. Adding the lab row to the ranking would change the published ranking by a measurement made under another protocol. Letting Engine 1 take any reference strain would hide a mismatch between the baseline of the ratio and the baseline of the model. Storing the lab's numbers on the server would make a lab's upload outlive its session; the address carries them instead, and the page that receives them is a view and not a record.
