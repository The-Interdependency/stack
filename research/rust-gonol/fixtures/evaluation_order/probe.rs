fn mark<T>(label: char, value: T) -> T {
    print!("{}", label);
    value
}

fn pair(left: i32, right: i32) -> i32 {
    10 * left + right
}

fn probe(name: &str, a: i32, b: i32, c: i32) -> i32 {
    match name {
        "arguments" => pair(mark('L', a), mark('R', b)),
        "precedence" => mark('A', a) + mark('B', b) * mark('C', c),
        "grouped" => (mark('A', a) + mark('B', b)) * mark('C', c),
        "subtract" => mark('A', a) - mark('B', b) - mark('C', c),
        "subtract_right" => mark('A', a) - (mark('B', b) - mark('C', c)),
        "and_skip" => (false && mark('X', c > 0)) as i32,
        "and_take" => (true && mark('X', c > 0)) as i32,
        "or_skip" => (true || mark('X', c > 0)) as i32,
        "or_take" => (false || mark('X', c > 0)) as i32,
        "assignment" | "value_first" => {
            let mut cells = [-1, -1];
            let index = (a % 2) as usize;
            if name == "assignment" {
                cells[mark('I', index)] = mark('V', b);
            } else {
                let value = mark('V', b);
                cells[mark('I', index)] = value;
            }
            cells[index]
        }
        "sequenced" => {
            let left = mark('L', a);
            let right = mark('R', b);
            pair(left, right)
        }
        "guarded" => {
            let mut value = false;
            if a < b { value = mark('X', c > 0); }
            value as i32
        }
        "swapped" => {
            let right = mark('R', b);
            let left = mark('L', a);
            pair(left, right)
        }
        "eager" => {
            let value = mark('X', c > 0);
            (false && value) as i32
        }
        _ => panic!("unknown probe"),
    }
}

fn main() {
    let mut args = std::env::args().skip(1);
    let name = args.next().unwrap();
    let values: Vec<i32> = args.map(|v| v.parse().unwrap()).collect();
    let answer = probe(&name, values[0], values[1], values[2]);
    println!(":{}", answer);
}
