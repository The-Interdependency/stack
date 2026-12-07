export {};
declare function require(id: "node:fs"): {
    readFileSync(fd: number): Uint8Array;
    writeFileSync(fd: number, data: Uint8Array): void;
};
const fs = require("node:fs");
let input: Uint8Array = fs.readFileSync(0);
input = input.map((ch: number): number => ch >= 65 && ch <= 90 ? ch + 32 : ch);
input = input.map((ch: number): number => ch === 97 ? 81 : ch);
fs.writeFileSync(1, input);
