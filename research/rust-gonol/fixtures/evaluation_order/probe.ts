declare const process: { argv: string[], stdout: { write(text: string): unknown } };

function mark<T>(label: string, value: T): T {
    process.stdout.write(label);
    return value;
}

function pair(left: number, right: number): number {
    return 10 * left + right;
}

function probe(name: string, a: number, b: number, c: number): number | boolean {
    switch (name) {
        case "arguments": return pair(mark("L", a), mark("R", b));
        case "precedence": return mark("A", a) + mark("B", b) * mark("C", c);
        case "grouped": return (mark("A", a) + mark("B", b)) * mark("C", c);
        case "subtract": return mark("A", a) - mark("B", b) - mark("C", c);
        case "subtract_right": return mark("A", a) - (mark("B", b) - mark("C", c));
        case "and_skip": return false && mark("X", c > 0);
        case "and_take": return true && mark("X", c > 0);
        case "or_skip": return true || mark("X", c > 0);
        case "or_take": return false || mark("X", c > 0);
        case "assignment":
        case "value_first": {
            const cells = [-1, -1];
            if (name === "assignment") {
                cells[mark("I", a % 2)] = mark("V", b);
            } else {
                const value = mark("V", b);
                cells[mark("I", a % 2)] = value;
            }
            return cells[a % 2];
        }
        case "sequenced": {
            const left = mark("L", a);
            const right = mark("R", b);
            return pair(left, right);
        }
        case "guarded": {
            let value = false;
            if (a < b) value = mark("X", c > 0);
            return value;
        }
        case "swapped": {
            const right = mark("R", b);
            const left = mark("L", a);
            return pair(left, right);
        }
        case "eager": {
            const value = mark("X", c > 0);
            return false && value;
        }
        default: throw Error(name);
    }
}

const [nameArg, aArg, bArg, cArg] = process.argv.slice(2);
const result = probe(nameArg, Number(aArg), Number(bArg), Number(cArg));
process.stdout.write(":" + Number(result) + "\n");
