use std::io::{self, Read, Write};

fn main() {
    let mut incoming = Vec::new();
    io::stdin().read_to_end(&mut incoming).unwrap();
    incoming.make_ascii_lowercase();
    for b in &mut incoming {
        if *b == 97 { *b = 81; }
    }
    io::stdout().write_all(&incoming).unwrap();
}
