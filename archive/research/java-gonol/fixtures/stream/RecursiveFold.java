class RecursiveFold {
    public static void main(String[] args) throws java.io.IOException {
        byte[] input = System.in.readAllBytes();
        substitute(input, 0);
        System.out.write(input);
        System.out.flush();
    }
    static void substitute(byte[] input, int i) {
        if (i == input.length) { return; }
        if ((input[i] & 255) == 98) { input[i] = (byte) 33; }
        substitute(input, i + 1);
    }
}
