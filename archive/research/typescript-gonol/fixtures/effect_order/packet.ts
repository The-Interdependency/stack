export {};
declare function require(name: "node:fs"): {
    readSync(fd: number, data: Uint8Array, offset: number, length: number, pos: null): number;
    writeSync(fd: number, data: Uint8Array, offset: number, length: number): number;
};
const fs = require("node:fs");
function take(): number {
    const data = new Uint8Array(1);
    return fs.readSync(0, data, 0, 1, null) === 0 ? 0 : data[0];
}
function put(value: number): number {
    if (fs.writeSync(1, Uint8Array.of(value), 0, 1) !== 1) throw new Error("byte write");
    return value;
}
function diff(left: number, right: number): number {
    return (left - right) & 255;
}
function run(): void {
    put(diff(put(take()), put(take())));
    put(take());
}
run();
