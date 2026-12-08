// Lowercase ASCII letters and replace literal spaces with hyphens.
class Normalize {
    public static void main(String[] arguments) throws java.io.IOException {
        byte[] payload = System.in.readAllBytes();

        for (int at = 0; at < payload.length; at++) {
            int current = payload[at] & 255;
            if (current >= 65 && current <= 90) {
                payload[at] = (byte) (current + 32);
            }
        }
        for (int offset = 0; offset < payload.length; offset++) {
            int octet = payload[offset] & 255;
            if (octet == 32) { payload[offset] = (byte) 45; }
        }

        System.out.write(payload);
        System.out.flush();
    }
}
