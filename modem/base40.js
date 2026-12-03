// Station IDs as ROBUSTO's preamble and Rattlechan's records carry them:
// up to 9 characters read as one base-40 number, the first character the
// most significant digit, stored as a 48-bit little-endian integer.
// Digits: 0 space, 1 unused, 2 "-", 3 "/", 4-13 "0"-"9", 14-39 "A"-"Z".
// Ribbit's own small replacement for the encodeCall of Rattlechan's
// records.js, which robusto.js imports (spec/RIBBIT_PAYLOAD_V1.md, section 6).

const ALPHABET = ' ?-/0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ';

export function encodeCall(call) {
	if (typeof call !== 'string' || call.length < 1 || call.length > 9)
		throw new RangeError('call sign must be 1..9 characters');
	const s = call.toUpperCase();
	if (s[0] === ' ')
		throw new RangeError('call sign cannot start with a space');
	let value = 0;
	for (const c of s) {
		const digit = ALPHABET.indexOf(c);
		if (digit < 0 || digit === 1)
			throw new RangeError(`invalid call sign character ${JSON.stringify(c)}`);
		value = value * 40 + digit;      // below 40^9 < 2^53, so exact
	}
	const bytes = new Uint8Array(6);
	for (let i = 0; i < 6; ++i) {
		bytes[i] = value % 256;
		value = Math.floor(value / 256);
	}
	return bytes;
}
