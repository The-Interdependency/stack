# Nuclear states at fixed particle inventory

**Question.** Can the current EPAC relation distinguish ground-state technetium-99 from its six-hour isomer with half-lives hidden? Stack owns this experiment. EPAC owns its implementation and UCNS owns its geometry.

**EPAC result.** Technetium has element address 191. The published element constructor has a bounded element domain. The source-level proton–neutron rule creates one directed relation per proton–neutron pair. Extending this formula to the same 43 protons and 56 neutrons gives 2,408 identical edges for both states. The source's nuclear spin symmetry witness tests for 0+ on its own named ground-state fixtures. Both technetium spins fall outside that predicate. The typed join can distinguish supplied seating changes, but the constructor takes those choices as inputs. The missing operation is selection of a nuclear configuration and its coupling. [EPAC nuclear graph](https://github.com/The-Interdependency/epac/blob/39a1014394e9e1c413d66abebdc785011f5e7f18/epac_periodic.py#L146-L180) · [spin predicate](https://github.com/The-Interdependency/epac/blob/39a1014394e9e1c413d66abebdc785011f5e7f18/subatomic/nuclear_harmonic_candidates.py#L374-L381) · [typed join](https://github.com/The-Interdependency/epac/blob/39a1014394e9e1c413d66abebdc785011f5e7f18/epac_join_term.py#L856-L866)

## What distinguishes the technetium levels

| Energy, keV | Total spin and parity | Proton configuration band assigned in the evaluation | Approximate half-life, used only for interpretation |
|---:|---|---|---:|
| 0 | 9/2+ | 5/2[422] | 211,100 years |
| 140.5110 | 7/2+ | 5/2[422] | 0.19 ns |
| 142.6836 | 1/2− | 1/2[301] | 6 h |

The experimental band analysis assigns the positive-parity family to a g9/2-like proton configuration and the negative-parity family to a p1/2-like proton configuration coupled to the rest of the nucleus. These are nuclear model assignments. Within a band, total spin still distinguishes levels. [Li et al., Physical Review C 91, 054314](https://doi.org/10.1103/PhysRevC.91.054314) · [ENSDF adopted levels, pp. 1–2, 6 and 23](https://www.nndc.bnl.gov/ensnds/99/Tc/adopted.pdf)

The 142.6836-keV level usually goes through the 140.5110-keV level. Given the adopted spins and parities, the minimum electromagnetic multipoles for this cascade are E3 then M1. The observed second step has mixed M1 and E2 character. For the weak direct transition to ground the minimum is M4, as observed. Flipping the isomer parity changes the first-step and direct minima to M3 and E4. The low-energy E3 step proceeds chiefly by transferring energy to an atomic electron (internal conversion). Transition rates also depend on energy, matrix elements and conversion. The evaluator uses transition information in assigning the intermediate spin, so this is a retrospective compatibility check.

## What can be derived before reading spin or lifetime

A simplified spherical model takes an inert positive-parity core of 38 protons and paired neutrons with zero angular momentum. Five remaining protons occupy the p1/2 and g9/2 orbitals. These are model assumptions. Enumeration of all antisymmetric magnetic-substate occupations gives 792 basis states. Within the single occupancy p1/2² g9/2³, coupling already admits both 7/2+ and 9/2+. The p1/2¹ g9/2⁴ occupancy admits 1/2− among thirteen possible total spins. Enumeration derives possible spins and parities. Energies, mixtures and ordering require dynamics. This construction and the deformed-band assignments are distinct descriptions.

## Independent check across nuclei

In NUBASE2020, pair each discovered ground state with each discovered first or second isomer having an unambiguous ordering flag. Count, half-life and mode play no role in selecting the quantum-number assignments. Among 1,600 inventoried pairs, particle composition separates zero. Among the 854 pairs with unqualified spin and parity on both records, spin alone separates 842, parity alone 561, and the pair of labels 849. All 181 pairs with directly measured spin markers on both records separate. Five pairs with definite assignments have 0+ in both states, including germanium-72, whose ground state is observationally stable and whose 691.43-keV level has a 444.2-ns half-life. The count measures distinctions in assigned labels. It does not measure out-of-sample predictive accuracy. [Source table and field definitions](https://www-nds.iaea.org/amdc/ame2020/nubase_4.mas20.txt) · [NUBASE2020 paper](https://doi.org/10.1088/1674-1137/abddae)

## Replay

From this directory, with Python 3.10 or later:

```sh
python -m unittest discover -v
python valence.py
curl -fsSLo /tmp/nubase_4.mas20.txt https://www-nds.iaea.org/amdc/ame2020/nubase_4.mas20.txt
python state_pairs.py /tmp/nubase_4.mas20.txt > /tmp/nuclear-state-pairs.json
diff -u state_pairs.json /tmp/nuclear-state-pairs.json
```

The analysis verifies the full NUBASE source SHA-256 before parsing. Tests include a half-life/branch masking witness, exact magnetic basis dimensions and deliberately incorrect parity. To reproduce the native EPAC probe, use full ordinary clones of [EPAC](https://github.com/The-Interdependency/epac) and [UCNS](https://github.com/The-Interdependency/ucns) containing the exact commits in the probe. Run on Python 3.12 or later:

```sh
python -I epac_probe.py /path/to/epac /path/to/ucns > /tmp/epac-state-probe.json
diff -u epac_probe.json /tmp/epac-state-probe.json
```

The probe uses supplied technetium records outside the public atomic-record domain, calls the native lower-level relation constructor, and changes the neutron count as a positive control. It also tests upstream typed seating, its count projection, and the domain of the spin predicate.

The source identities under review were Stack b0ebde32030a12b35853f209fa53013cd541590d, skill-lib a981848cd9545511ec91afe26d14a222341e62cd and EPAC 39a1014394e9e1c413d66abebdc785011f5e7f18.

**hmmm** Deriving which allowed coupling is lowest, which is metastable, and which transitions dominate would require an independently specified interaction and transition operators. The level labels, decay data and exact published band assignments remain evaluation targets for such a test.
