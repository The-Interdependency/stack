export {};
// A synchronous binary filter with local declarations for the Node file API.
declare function require(id: 'node:fs'): {
    readFileSync(fd: number): Uint8Array;
    writeFileSync(fd: number, data: Uint8Array): void;
};
const files = require('node:fs');
let payload: Uint8Array = files.readFileSync(0);

payload = payload.map((c: number): number =>
    c >= 65 && c <= 90 ? c + 32 : c);
payload = payload.map((ch: number): number => ch === 32 ? 45 : ch);

files.writeFileSync(1, payload);
