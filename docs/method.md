# Modified nodal analysis

Each resistor of resistance R contributes vvᵀ/R to the conductance block, where v is the signed terminal incidence vector with the ground entry omitted. An independent current source I contributes -Iv to the right-hand side. An independent voltage source introduces an unknown branch current and a voltage constraint vᵀx = V, giving a symmetric block system before scaling.

The solver equilibrates rows and columns before using a dense linear solve. The reported condition number is that of the equilibrated system, not a physical accuracy guarantee. Unconstrained, singular and excessively ill-conditioned systems are rejected. Current, voltage and absorbed power are reconstructed independently from the solution. The report includes node current residuals and signed power balance. Relative checks use a small absolute denominator floor to handle near-zero currents and powers.

Limits: 128 non-ground nodes, 512 components, 256 unknowns, 101 sweep cases. Inputs are finite SI quantities within documented code bounds. The method assumes ideal independent sources and linear resistors. Floating-point conditioning, topology, idealization and input quality limit the interpretation of results. No measurements, real device characterization or independent certification are claimed.
