"""Static axiom, postulate, and theorem declarations for the semantic catalog."""

# === MODULE_BUILD ===
# id: metapat_semantic_doctrine_declarations
#   module_name: metapat.catalog_doctrine_data
#   module_kind: schema
#   summary: declares stable axiom, postulate, and theorem module identities, classes, source sections, and exact statements
#   owner: The Interdependency
#   public_surface: none
#   internal_surface: DOCTRINE_SPECS
#   auth_boundary: none
#   storage_boundary: none
#   network_boundary: none
#   user_data_boundary: exact canon statements only
#   admin_only: false
#   tests: tests.test_catalog
#   rollout: internal catalog constructor dependency
#   rollback: restore the prior canon-bound declaration set
#   requires: metapat_canon_core
#   since: 2026-07-21
#   unresolved: none
# === END MODULE_BUILD ===

DOCTRINE_SPECS = (
    ("metapat.axiom.1.thing", "thing", "axiom", "ROOT-STIPULATION", "AXIOMS.md", "1-thing", (
        "Thing is that which is.",
        "Being is the action of self-referential creation.",
        "A thing is itself the boundary separating its existence from nothing. Nothing requires no boundary of its own.",
    ), ()),
    ("metapat.axiom.2.boundary", "boundary", "axiom", "ROOT-STIPULATION", "AXIOMS.md", "2-boundary", (
        "A boundary simultaneously separates and connects its participants.",
        "A mutual boundary is the thing between things. Unity is the common boundary of its constituents. Their mutual boundaries differentiate them within that unity.",
        "Every thing is a unity of related constituents. Coexisting things share a common boundary that is itself their whole.",
        "Unity and multiplicity imply one another. Neither precedes the other in time by definition.",
    ), ()),
    ("metapat.axiom.3.state", "state", "axiom", "ROOT-STIPULATION", "AXIOMS.md", "3-state", (
        "State is the configuration of a thing’s constitutive relations.",
        "A measurement registers an aspect of that configuration. State exists independently of its measurement.",
    ), ()),
    ("metapat.axiom.4.simplex", "simplex", "axiom", "ROOT-STIPULATION", "AXIOMS.md", "4-simplex", (
        "A simplex is a thing with boundary and state.",
        "A simplex is primitive where it participates as a whole.",
    ), ()),
    ("metapat.axiom.5.tensor", "tensor", "axiom", "DEFINITION", "AXIOMS.md", "5-tensor", (
        "A tensor is a thing constituted through relations among simplexes.",
        "Those relations belong to the constitution of the whole. An arbitrary comparison alone establishes no such constitution.",
    ), ()),
    ("metapat.axiom.6.relate", "relate", "axiom", "DEFINITION", "AXIOMS.md", "6-relate", (
        "Relate is this to that.",
        "Geometry is one possible relation, not the definition of relate.",
        "Every existing relation is itself a thing.",
    ), ()),
    ("metapat.axiom.7.emerge", "emergence", "axiom", "DEFINITION", "AXIOMS.md", "7-emerge", (
        "Emergence is the constitution of unity through relational multiplicity.",
        "A whole participates in the constitution of its constituents through their shared boundary. They constitute the whole through their relations.",
    ), ()),
    ("metapat.axiom.8.vector", "vector", "axiom", "DEFINITION", "AXIOMS.md", "8-vector", (
        "A vector is an action that alters state.",
        "Scalar measurements constrain inference about vectors. Different vectors can produce the same measured change.",
    ), ()),
    ("metapat.axiom.9.scalar", "scalar", "axiom", "DEFINITION", "AXIOMS.md", "9-scalar", (
        "Scalar is a state metric.",
    ), ()),
    ("metapat.axiom.10.transformation", "transformation", "axiom", "DEFINITION", "AXIOMS.md", "10-transformation", (
        "Transformation is the resulting reconfiguration of constitutive relations.",
    ), ()),
    ("metapat.axiom.11.time", "time", "axiom", "DEFINITION", "AXIOMS.md", "11-time", (
        "Time is sequential transformation.",
        "Registration may preserve time.",
        "Registration does not produce time.",
    ), ()),
    ("metapat.axiom.12.domain_qualification", "domain-qualification", "axiom", "DEFINITION", "AXIOMS.md", "12-domain-qualification", (
        "Structural recurrence does not transfer a domain term.",
        "A domain term applies only where that domain independently licenses it.",
        "Energy is domain-qualified. METAPAT does not call every state transformation energy merely because state, vector, transformation, and time are present.",
    ), ()),
    ("metapat.postulate.1.partial_domains", "postulate", "postulate", "WORKING-POSTULATE", "POSTULATES.md", "first-postulate-partial-domains", (
        "Different domains may independently expose common structures and actions.",
        "Cross-domain comparison may recover shared structure without making domains identical.",
        "Similarity does not transfer domain-specific names, mechanisms, evidence standards, or conservation laws.",
    ), ()),
    ("metapat.postulate.2.explicationary_use", "postulate", "postulate", "WORKING-POSTULATE", "POSTULATES.md", "second-postulate-explicationary-use", (
        "A domain term may clarify the root.",
        "A domain term may not redefine the root.",
    ), ()),
    ("metapat.postulate.3.recursive_closure", "postulate", "postulate", "WORKING-POSTULATE", "POSTULATES.md", "third-postulate-recursive-closure", (
        "Treat every constituent, including each constitutive relation, as a unity in its own right.",
        "Follow the same construction at every scale. A stopping point chosen for description establishes no indivisible constituent.",
    ), ()),
    ("metapat.postulate.4.registration_plurality", "postulate", "postulate", "WORKING-POSTULATE", "POSTULATES.md", "fourth-postulate-registration-plurality", (
        "Registration preserves, expresses, or transmits transformation. An observer is a simplex performing registration.",
        "Distinction is the registration of a boundary.",
        "Observation proceeds through sequential transformative emergence. An emergent observer registers emergence through successive reconfigurations of its own relations.",
        "Consciousness is one possible mode of registration.",
    ), ()),
    ("metapat.postulate.5.observation_does_not_create_structure", "postulate", "postulate", "WORKING-POSTULATE", "POSTULATES.md", "fifth-postulate-observation-does-not-create-structure", (
        "An observer can register a structure without creating it. Registration can change the observer while the registered boundary persists.",
        "Memory is the persistence of consequences of registration. Perspective is historically constituted state.",
        "A retained consequence participates in the configuration from which the observer registers again.",
    ), ()),
    ("metapat.postulate.6.cross_domain_falsification", "postulate", "postulate", "WORKING-POSTULATE", "POSTULATES.md", "sixth-postulate-cross-domain-falsification", (
        "When different domains independently expose the same candidate structure or action, remove the domain-specific implementation and test what remains.",
        "A new domain may add, split, refine, or falsify a candidate.",
        "Completeness is never presumed.",
    ), ()),
    ("metapat.postulate.7.discovery_before_recovery", "postulate", "postulate", "WORKING-POSTULATE", "POSTULATES.md", "seventh-postulate-discovery-before-recovery", (
        "Interest may select what to explore.",
        "Discovery may precede explanation.",
        "Freeze a result before independent recovery.",
        "Independent recovery tests the result, not the legitimacy of the discovery path.",
        "A simpler recovery method does not invalidate a more complex discovery method.",
    ), ()),
    ("metapat.theorem.1.boundary_requires_multiplicity", "theorem", "theorem", "INTERNAL-DERIVATION", "THEOREMS.md", "first-theorem-boundary-requires-multiplicity", (
        "Every unity has mutually differentiated constituents by Axiom 2. Conversely, coexisting constituents share a common boundary that constitutes their unity.",
        "The same mutual boundary separates and connects its participants. Each depends on the others for its role in that relation. This is relational interdependence.",
    ), ()),
    ("metapat.theorem.2.simplex_closure", "theorem", "theorem", "INTERNAL-DERIVATION", "THEOREMS.md", "second-theorem-simplex-closure", (
        "Take any thing. It has a boundary by Axioms 1 and 2 and a configuration of constitutive relations by Axioms 2 and 3.",
        "It therefore satisfies Axiom 4. Every simplex is a thing by that same definition, so thing and simplex have the same extension.",
    ), ()),
    ("metapat.theorem.3.tensor_emergence", "theorem", "theorem", "INTERNAL-DERIVATION", "THEOREMS.md", "third-theorem-tensor-emergence", (
        "Each constituent of a unity is a thing and hence a simplex by Theorem 2. Their constitutive relations make the unity a tensor by Axiom 5.",
        "Every tensor is itself a thing. Thus thing, simplex and tensor apply to the same beings, respectively in existence, participation as a whole and internal constitution.",
        "By Axiom 7 this constitution is emergence. No delay between the constituents and their whole follows.",
    ), ()),
    ("metapat.theorem.4.recursive_closure", "theorem", "theorem", "INTERNAL-DERIVATION", "THEOREMS.md", "fourth-theorem-recursive-closure", (
        "Apply Theorems 2 and 3 to any constitutive relation, itself a thing by Axiom 6. It has state and is both simplex and tensor.",
        "The same reasoning applies to its own relations. State is recursively constituted. Primitiveness belongs to participation at a scale (Axiom 4).",
        "Recursive applicability alone specifies neither a count of distinct things nor a sequence of events.",
    ), ()),
    ("metapat.theorem.5.scalar_vector_distinct", "theorem", "theorem", "INTERNAL-DERIVATION", "THEOREMS.md", "fifth-theorem-scalar-and-vector-are-distinct", (
        "A scalar measures a configuration (Axioms 3 and 9). A vector alters it (Axiom 8). These roles differ.",
        "For a measured value of 1, adding one and doubling both yield 2. Even exact endpoints can leave the action underdetermined.",
    ), ()),
    ("metapat.theorem.6.transformation_produces_time", "theorem", "theorem", "INTERNAL-DERIVATION", "THEOREMS.md", "sixth-theorem-transformation-produces-time-by-sequence", (
        "A state alteration reconfigures constitutive relations (Axioms 3, 8 and 10). An ordered succession of these reconfigurations satisfies Axiom 11.",
        "Registration can preserve this order. The order of a description of nested wholes alone establishes no succession of transformations.",
    ), ()),
    ("metapat.theorem.7.domain_terms_do_not_transfer", "theorem", "theorem", "INTERNAL-DERIVATION", "THEOREMS.md", "seventh-theorem-domain-terms-do-not-transfer-by-structure-alone", (
        "If a structure or action can recur in domains with different native terms and mechanisms, structural recurrence alone cannot establish that one domain's term names the others.",
        "Therefore energy applies only where the applicable domain independently licenses energy; a common state-transformation pattern need not itself be energy.",
    ), ()),
    ("metapat.theorem.8.root_tool_separation", "theorem", "theorem", "INTERNAL-DERIVATION", "THEOREMS.md", "eighth-theorem-root-and-tool-separation", (
        "If different domains may expose common structures without transferring domain identity, no single domain may own the root.",
        "Therefore domain implementations may reveal METAPAT structure without becoming METAPAT structure by identity.",
    ), ()),
)
