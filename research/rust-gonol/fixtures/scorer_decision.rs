pub fn decide(hypotheses: usize, candidates: usize, remaining: usize, validation: usize) -> (&'static str, &'static str) {
    if candidates == 0 { ("FALSIFIED", "No candidate fits discovery.") }
    else if remaining == 0 { ("FALSIFIED", "Validation contradicted every discovery survivor.") }
    else if hypotheses == 1 { ("UNRESOLVED", "The sole declared rule fits, but no rival was tested.") }
    else if candidates > 1 { ("UNRESOLVED", "Discovery did not distinguish a single candidate.") }
    else if validation == 0 { ("UNRESOLVED", "No held-out observations were supplied.") }
    else { ("IDENTIFIED", "One discovery candidate matched all held-out observations.") }
}
