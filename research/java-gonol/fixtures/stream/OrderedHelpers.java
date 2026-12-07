class OrderedHelpers {
    private static void remap(byte[] source) {
        first(source);
        second(source);
    }

    public static void main(String[] args) throws java.io.IOException {
        byte[] input = System.in.readAllBytes();
        remap(input);
        System.out.write(input);
        System.out.flush();
    }

    static void first(byte[] items) {
        for (int i = 0; i < items.length; i++) {
            int value = items[i] & 255;
            if (value == 97) { items[i] = (byte) 98; }
        }
    }

    static void second(byte[] buffer) {
        for (int j = 0; j < buffer.length; j++) {
            int octet = buffer[j] & 255;
            if (octet == 98) { buffer[j] = (byte) 99; }
        }
    }
}
