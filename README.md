# Ribbit Web App

This is the official repo for the [Ribbit Web App](https://app.ribbitradio.org)

![Ribbit Icon](/icons/ribbiticon-512.png)

## Welcome to the Ribbit Web App!

The Ribbit Web App is an open-source project developed by the Open Research Institute. It is designed for both developers and ham radio enthusiasts who are interested in exploring the source code that was presented at DEFCON.

With the Ribbit Web App, you can dive deep into the codebase and inspect every aspect of the application. Whether you are a seasoned developer looking to contribute or a ham radio enthusiast curious about the inner workings, this app provides a platform for you to explore and learn.

By accessing the source code, you can gain insights into the innovative techniques and technologies used in the Ribbit Web App. You can also contribute to the project by submitting bug reports, suggesting improvements, or even submitting your own code enhancements.

The app itself is the `index.html` file. Next to it are `service-worker.js`, which caches the files for offline operation, and the `modem/` folder, which holds the ROBUSTO modem that sends and receives messages. App icons for phones and browsers live in the `icons/` folder; README screenshots live in `media/`; the over-the-air message format is specified in `spec/`.

## Update 2026.12.03: Ribbit 1.0

Ribbit 1.0 moves to [ROBUSTO](https://github.com/aicodix/robusto), Ahmet Inan's newer modem, which he designed with Ribbit in mind, and sends messages in the [Ribbit Payload v1](spec/RIBBIT_PAYLOAD_V1.md) format, built on the records of his [Rattlechan](https://github.com/aicodix/rattlechan) message board. What changes for you:

- **Short messages go out in about half the time** (1.1 seconds instead of 2), and decode at a lower signal-to-noise ratio. Full-length messages take up to 2.7 seconds.
- **"Heard by" receipts.** Stations that hear your message say so in the spare room of their own next messages, and Ribbit shows it under yours: "Heard by W6ORI".
- **Ribbit and Rattlechan share a modem and a message format**, so improvements to ROBUSTO reach Ribbit too.

**Versions before 1.0 can't hear 1.0, and 1.0 can't hear them.** Since 0.9.1, a refresh brings in a new version, so everyone can update in a moment. If yours still shows an older version, close Ribbit completely and open it again once.

## Update 2026.12.02

There's a draft specification for the next version of Ribbit's message format: [Ribbit Payload v1](spec/RIBBIT_PAYLOAD_V1.md). It replaces today's plain-text header with the record format from [Rattlechan](https://github.com/aicodix/rattlechan), Ahmet Inan's over-the-air message board, so the two projects share a format and Ribbit can grow without breaking older apps. A Python reference encoder and its tests are in the same folder. Comments are welcome as Issues.

## Update 2026.11.25

<https://app.ribbitradio.org> is live over HTTPS, decodes phone to phone, and has all 9 files correctly cached, including the decoder, so it works offline. Please file an issue if you notice any bugs! Next step is a user interface review and accessibility testing. 

## Update 2024.09.05

Thought I'd post an update to let folks know where things are at, I've been doing some tests with the [compact header](https://ham.okita.ninja/compact.html) building up some functions that will be included in the next update. Once this is done then the code will be integrated with ribbit as a part of sending out header information then the settings page will be updated to reflect the changes.

---

For more information about how Ribbit came to be check out [this repo](https://github.com/OpenResearchInstitute/ribbit) and of course you can read up on the official [web site](https://ribbitradio.org).

## The modem: modem/

From 1.0, Ribbit sends and receives with ROBUSTO, an OFDM (orthogonal frequency-division multiplexing) modem by [Ahmet Inan](https://github.com/xdsopl). The `modem/` folder holds its WebAssembly modules and the audio code from his Rattlechan, used as they are under the 0BSD license. [modem/README.md](modem/README.md) says where each file came from and how to update them.

The modem Ribbit used before 1.0, also by Ahmet, was built with [emscripten](https://emscripten.org/) from `ribbit.cc` in the `webassembly` directory, based on the [Ribbit Android](https://github.com/OpenResearchInstitute/Ribbit_Android) app. That source stays in the repository as a historical reference design, labeled as such in [webassembly/README.md](webassembly/README.md); the app no longer uses it.

## index.html

This is a relatively large file, but for a very simple reason. Avoiding external dependencies, libraries, frameworks and files. Apart from the service worker and the modem, everything required for the app is in the index.html; fonts included.

It's not that I have anything against frameworks like node, electron etc. For novice devs with just a little CSS and HTML experience the flat html structure should be easier to play with.

Monolithic files tend to get awkward to work with, but in this case I figured the best way to reduce file complexity was to avoid referencing too many files.

## PWA status

Ribbit installs as an app (Progressive Web App) from the browser menu and works offline once installed. The service worker caches the page, the modem, the manifest and the app icons. Since 0.9.1, refreshing the page brings in a new version: a "Ribbit has been updated" button appears, and tapping it reloads. An in-app install button, a usage instructions page and a "how to share" page are still to come.

### Settings

![Settings page](/media/settings.png)

Station ID can be your callsign, a tactical call sign, or another station ID: up to 9 letters, digits, `-` or `/`. Phone number is optional and is not transmitted when left blank.

### Chat

![Chat window](/media/chat.png)

Under your own messages, "Heard by" lists the stations that have reported hearing them.

If you have thoughts on either screen, please open an Issue.

## Next Steps

Ribbit 1.0 sends [Ribbit Payload v1](spec/RIBBIT_PAYLOAD_V1.md) over ROBUSTO. Still to do:

- **Testing on real radios**, including VOX (voice-operated transmit) keying: 1.0 leads each frame with 0.14 seconds of noise, as Rattlechan does. Radios that need longer to key will need a setting for it.
- **Output level and lead-in settings**, as Rattlechan has. 1.0 sends at the same average level as earlier versions.
- **Listen before talk**: not sending while the channel is busy. ROBUSTO measures the channel for this; Rattlechan's thresholds need recordings from real radios.
- **Receipts that survive a reload.** "Heard by" lines are kept only while the app is open.
- **High frequency (HF) performance.** Earlier simulations found ROBUSTO stronger than the old modem on quiet channels, and weaker on the standard "disturbed" mid-latitude channel, which fades about once a second. They used an earlier ROBUSTO, and will be repeated and published.
- **The [Ribbit Android](https://github.com/OpenResearchInstitute/Ribbit_Android) app**, which will follow later.

To check the reference encoder: `python3 spec/test_ribbit_payload.py` (plain Python 3, no extra packages).

## Developer Info

If you're interested in more regular updates from Alex, he posts [here](https://ham.okita.ninja/)
