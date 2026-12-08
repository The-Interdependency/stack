class OrderProbe {
    static int mark(char label, int value) {
        System.out.print(label);
        return value;
    }
    static boolean flag(int c) { return mark('X', c) > 0; }
    static int pair(int left, int right) { return 10 * left + right; }

    static int probe(String name, int a, int b, int c) {
        return switch (name) {
            case "arguments" -> pair(mark('L', a), mark('R', b));
            case "precedence" -> mark('A', a) + mark('B', b) * mark('C', c);
            case "grouped" -> (mark('A', a) + mark('B', b)) * mark('C', c);
            case "subtract" -> mark('A', a) - mark('B', b) - mark('C', c);
            case "subtract_right" -> mark('A', a) - (mark('B', b) - mark('C', c));
            case "and_skip" -> (false && flag(c)) ? 1 : 0;
            case "and_take" -> (true && flag(c)) ? 1 : 0;
            case "or_skip" -> (true || flag(c)) ? 1 : 0;
            case "or_take" -> (false || flag(c)) ? 1 : 0;
            case "assignment", "value_first" -> {
                int[] cells = {-1, -1};
                if (name.equals("assignment")) {
                    cells[mark('I', a % 2)] = mark('V', b);
                } else {
                    int value = mark('V', b);
                    cells[mark('I', a % 2)] = value;
                }
                yield cells[a % 2];
            }
            case "sequenced" -> {
                int left = mark('L', a);
                int right = mark('R', b);
                yield pair(left, right);
            }
            case "guarded" -> {
                boolean value = false;
                if (a < b) value = flag(c);
                yield value ? 1 : 0;
            }
            case "swapped" -> {
                int right = mark('R', b);
                int left = mark('L', a);
                yield pair(left, right);
            }
            case "eager" -> {
                boolean value = flag(c);
                yield (false && value) ? 1 : 0;
            }
            default -> throw new IllegalArgumentException(name);
        };
    }
    public static void main(String[] args) {
        int answer = probe(args[0], Integer.parseInt(args[1]), Integer.parseInt(args[2]),
                           Integer.parseInt(args[3]));
        System.out.println(":" + answer);
    }
}
