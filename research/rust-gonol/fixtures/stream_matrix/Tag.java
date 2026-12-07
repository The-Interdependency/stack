class Tag {
    public static void main(String[] args) throws java.io.IOException {
        byte[] input = System.in.readAllBytes();

        for (int i = 0; i < input.length; i++) {
            int value = input[i] & 255;
            if (value >= 65 && value <= 90) { input[i] = (byte) (value + 32); }
        }

        for (int j = 0; j < input.length; j++) {
            int number = input[j] & 255;
            if (number == 97) { input[j] = (byte) 81; }
        }

        System.out.write(input);
        System.out.flush();
    }
}
