# Ribbit's modem: ROBUSTO

From version 1.0, Ribbit sends and receives with **ROBUSTO**, an OFDM (orthogonal frequency-division multiplexing) modem by Ahmet Inan, in 2400 Hz of audio centered at 1500 Hz. ROBUSTO's air interface is frozen: frames sent today decode with every later decoder. Ahmet's Rattlechan message board uses the same modem, and Ribbit's messages use Rattlechan's record format ([spec/RIBBIT_PAYLOAD_V1.md](../spec/RIBBIT_PAYLOAD_V1.md)).

All files here are Ahmet Inan's, used under the 0BSD license in [LICENSE](LICENSE), which lets anyone use, copy and modify them. They are copied as they are, with one exception (below).

| File | What it does | Copied from |
|---|---|---|
| `robusto_encoder_44100.wasm`, `robusto_encoder_48000.wasm` | Turns a payload and station ID into audio | [aicodix/robusto](https://github.com/aicodix/robusto), commit 095fca5 (identical to Rattlechan's copies) |
| `robusto_decoder_44100.wasm`, `robusto_decoder_48000.wasm` | Finds and decodes frames in audio | same |
| `robusto.js` | JavaScript interface to the modules | [aicodix/rattlechan](https://github.com/aicodix/rattlechan), commit 41a79f9 |
| `wasm.js` | Loads the modules; checks the browser supports WebAssembly SIMD | same |
| `receiver.js` | Microphone to decoder, at 44100 or 48000 samples per second | same |
| `capture_worklet.js` | Hands microphone audio to the decoder | same |
| `decoder_worker.js` | Runs the decoder off the main thread | same |
| `transmitter.js` | Plays frames, with the audio quirks of iPhones and Safari handled | same |
| `base40.js` | Station ID encoding for the preamble | Ribbit's own (see below) |

**The one change:** `robusto.js` imported `encodeCall` from Rattlechan's `records.js`, Rattlechan's whole record library. It now imports it from `base40.js`, a small file of Ribbit's that does exactly the same thing, so Ribbit doesn't carry code it doesn't use.

**Browser support:** the modules need WebAssembly SIMD (Chrome 91, Firefox 89 and Safari 16.4 or later). An older browser shows "This browser is too old for Ribbit's modem".

**Updating:** copy newer files from the same two repositories, keep the one-line import change in `robusto.js`, bump `CACHE_NAME` in `service-worker.js`, and run the tests.
