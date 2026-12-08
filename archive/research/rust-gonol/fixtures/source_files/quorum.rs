fn count_at_or_above(votes: Vec<usize>, minimum: usize) -> usize {
    let mut qualified: Vec<usize> = vec![];
    for vote in votes.clone() {
        if (vote.clone() >= minimum.clone()) {
            qualified.push(vote.clone());
        }
    }
    return (qualified.clone()).len();
}
