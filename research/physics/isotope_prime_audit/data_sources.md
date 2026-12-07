# Evaluated data

`data.csv` contains one row per discovered atomic ground state in NUBASE2020. Run `python data.py --cache /tmp/ame2020-cache` from this directory to download both original files and rebuild the CSV. A changed input digest raises an error before parsing. The CSV is included for offline replay and its SHA-256 is checked by the data tests.

| Source and publication | Official table | SHA-256 |
|---|---|---|
| F. G. Kondev et al., [The NUBASE2020 evaluation of nuclear physics properties](https://doi.org/10.1088/1674-1137/abddae), Chinese Physics C 45, 030001 (2021) | [NUBASE2020](https://www-nds.iaea.org/amdc/ame2020/nubase_4.mas20.txt) | `1585a5eea86c5e17e90307c7e6e786d060049c4039e392a261ff6db977df9859` |
| W. J. Huang et al., [AME2020 I](https://doi.org/10.1088/1674-1137/abddb0) and M. Wang et al., [AME2020 II](https://doi.org/10.1088/1674-1137/abddaf), Chinese Physics C 45, 030002–3 (2021) | [AME2020 unrounded mass table](https://www-nds.iaea.org/amdc/ame2020/mass_1.mas20.txt) | `e8599c6d7f724fac91934e59f1b9de8fb8f63e820f4b39456b790665ed2a3307` |

Of 5,843 NUBASE entries, 2,285 are excited/isomeric entries, one is the free neutron, and 218 ground states lack a discovery year. All remaining 3,339 nuclides join by (Z,A) to one of 3,558 AME entries. 790 joined rows lack a non-extrapolated binding energy per nucleon. Blank fields encode an endpoint outside the specified contract.

| Endpoint | Inclusion rule | Eligible with binding energy |
|---|---|---:|
| Observational stability | 1 for the evaluation's literal `stbl`, including quoted lower limits. 0 for a supported finite lifetime, an upper limit or an observed decay branch. Lower limits alone and inferred lifetimes alone give a blank. | 2,538 (253 stable) |
| Dominant decay family | For radioactive rows, a unique primary family has an evaluated, unqualified central branch percentage strictly above 50. Alpha, beta minus, beta plus/electron capture, double beta, spontaneous fission and direct nucleon emission form six classes. | 2,070 |
| Log half-life | Central positive numerical half-life in seconds, transformed with log10. Numerical standard uncertainties are accepted. Censored limits, approximate and systematics-only lifetimes are excluded. NUBASE uses a tropical year of 31,556,926 seconds. | 2,266 |

Decay mode uses the evaluated central percentage even when its reported uncertainty spans 50%. The parser skips abundance, daughter feeding and overlapping delayed-emission subbranches when choosing the primary family. Limits, approximate values and unquantified observed branches can leave the mode unresolved even when decay itself is established. On `stbl` rows the mode and lifetime are blank. Raw uncertainty and branch information remain available in the hash-pinned inputs. Counts reflect a common evaluation vintage and the selection favors better characterized nuclides.

Derived UTF-8 CSV SHA-256 with LF line endings: `702669d8766247c5dd20a31aa8c1874f1aba64c31cef1b61b19d38ed6bc697f4`.
