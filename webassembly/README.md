# Historical reference: the Ribbit modem in WebAssembly (before 1.0)

**The web app no longer uses this folder.** Since version 1.0, Ribbit sends and receives with ROBUSTO ([modem/](../modem/README.md)). This folder is kept as a reference design: a working example of taking a C++ modem and running it in a browser with [emscripten](https://emscripten.org/), with JavaScript feeding it microphone audio and playing its output.

## What it is

The Ribbit modem by Ahmet Inan (the `dsp/` headers, copyright 2019–2023 Ahmet Inan), as used in the [Ribbit Android](https://github.com/OpenResearchInstitute/Ribbit_Android) app. Alex Okita adapted it for the web app in `ribbit.cc`. The web app used it up to version 0.9.1.

- Audio at 8000 samples per second
- A fixed 256-byte payload in every frame, about 2 seconds of airtime
- Polar error correction with a 32-bit cyclic redundancy check (CRC)

## How JavaScript talked to it

`ribbit.cc` keeps its buffers in WebAssembly memory and exports functions (marked `EMSCRIPTEN_KEEPALIVE`) that hand JavaScript their addresses and sizes. The modem calls back into JavaScript with `EM_ASM`.

| Direction | Function | What it does |
|---|---|---|
| JavaScript → modem | `feed_pointer()`, `feed_length()` | Where to write microphone audio: 2048 samples at a time |
| JavaScript → modem | `digestFeed()` | Decode what was written. The modem cuts it into 160-sample chunks and keeps any leftover samples for next time |
| modem → JavaScript | `fetchDecoded(result)` | A frame decoded; the bytes are at `payload_pointer()`, `payload_length()` |
| JavaScript → modem | `message_pointer()`, `message_length()` | Where to write the 256 bytes to send |
| JavaScript → modem | `initEncoder()` | Encode the message |
| modem → JavaScript | `initEncoded()`, then `readEncoded(count)` | The audio is ready; JavaScript calls `readEncoder()`, and the samples are at `signal_pointer()` |
| modem → JavaScript | `encoderCreated`, `decoderCreated`, `mainCalled` | Start-up notices |

The JavaScript side is in `index.html` as of version 0.9.1 (commit `f31f758`): the module loading and the `init` function, including the resampler that converts a microphone's own rate to 8000 samples per second for browsers (like Firefox) that won't open an 8000 samples per second audio context.

## Building it

This folder doesn't build as it stands: `ribbit.cc` includes `example.hh`, which was never committed here, and the emscripten command that built `ribbit.wasm` wasn't recorded. The last built `ribbit.wasm` is in this repository's history up to version 0.9.1.

Both missing pieces are in Alex Okita's own repository, [badkangaroo/badkangaroo.github.io](https://github.com/badkangaroo/badkangaroo.github.io), where he kept developing Ribbit's WebAssembly modem after this copy:

- **`example.hh`** is at `src/ribbit/src/example.hh` (added March 2025). It's the header of Ahmet Inan's 2019 "WebAssembly Example 3", and only declares functions for a spectrum-display demo that Ribbit doesn't use, so `ribbit.cc` includes it as a leftover from the example it started from.
- **A build command** is on Alex's [build page](https://badkangaroo.github.io/Docs/build.html), with `build.bat` in his repository. It builds his later version, which adds `message_format.cc` and other changes, so its paths and exported functions differ from this folder's. It's a starting point here, not a recipe verified for this copy.

Alex's repository has no license file, so those files are linked rather than copied here. Ahmet's modem source is also in his own repositories, such as [aicodix](https://github.com/aicodix).
