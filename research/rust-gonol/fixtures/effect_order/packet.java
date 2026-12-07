final class ByteProgram {
    private static final java.io.FileInputStream INPUT = new java.io.FileInputStream(java.io.FileDescriptor.in);
    static int take() throws java.io.IOException {
        return Math.max(0, INPUT.read());
    }
    static int put(int value) throws java.io.IOException {
        System.out.write(value);
        System.out.flush();
        if (System.out.checkError()) throw new java.io.IOException();
        return value;
    }
    static int diff(int left, int right) {
        return (left - right) & 255;
    }
    public static void main(String[] args) throws java.io.IOException {
        int left = put(take());
        put(diff(left, put(take())));
        put(take());
        if (System.out.checkError()) throw new java.io.IOException();
    }
}
