# Ribbit Web App

This is the official repo for the [Ribbit Web App](https://app.ribbitradio.org)

![Ribbit Icon](/icons/ribbiticon-512.png)

## Welcome to the Ribbit Web App!

The Ribbit Web App is an open-source project developed by the Open Research Institute. It is designed for both developers and ham radio enthusiasts who are interested in exploring the source code that was presented at DEFCON.

With the Ribbit Web App, you can dive deep into the codebase and inspect every aspect of the application. Whether you are a seasoned developer looking to contribute or a ham radio enthusiast curious about the inner workings, this app provides a platform for you to explore and learn.

By accessing the source code, you can gain insights into the innovative techniques and technologies used in the Ribbit Web App. You can also contribute to the project by submitting bug reports, suggesting improvements, or even submitting your own code enhancements.

The code base is entirely written in the index.html file, the only external javascript file is the service-worker.js for caching files for off-line operation and the ribbit.wasm which listens to the microphone and decodes any incoming signals. App icons for phones and browsers live in the icons/ folder; README screenshots live in media/; the over-the-air message format is specified in spec/.

## Update 2026.12.02

There's a draft specification for the next version of Ribbit's message format: Ribbit Payload v1. It replaces today's plain-text header with the record format from Rattlechan, Ahmet Inan's over-the-air message board, so the two projects share a format and Ribbit can grow without breaking older apps. A Python reference encoder and its tests are in the same folder. Comments are welcome as Issues.

## Update 2026.11.25

https://app.ribbitradio.org is live over HTTPS, decodes phone to phone, and has all 9 files correctly cached, including the decoder, so it works offline. Please file an issue if you notice any bugs! Next step is a user interface review and accessibility testing. 

## Update 2024.09.05

Thought I'd post an update to let folks know where things are at, I've been doing some tests with the [compact header](https://ham.okita.ninja/compact.html) building up some functions that will be included in the next update. Once this is done then the code will be integrated with ribbit as a part of sending out header information then the settings page will be updated to reflect the changes.

---

For more information about how Ribbit came to be check out [this repo](https://github.com/OpenResearchInstitute/ribbit) and of course you can read up on the official [web site](https://ribbitradio.org).

## ribbit.wasm

The most important part of the app is the web assembly. To build this you'll need to be a bit familiar with [emscripten](https://emscripten.org/) and the c++ file `ribbit.cc`  located in the webassembly directory. Slight modifications were made based on the [Ribbit Android](https://github.com/OpenResearchInstitute/Ribbit_Android) repo created by [Ahmet Inan](https://github.com/xdsopl) to interface with javascript.

You'll see some `EXTERN EMSCRIPTEN_KEEPALIVE` prefixing some functions in the cc file, this allows javascript to access those functions. I left a few test functions in there just to keep parity with what was shown at DEFCON, but I'll be working on cleaning the test code out with future releases.

## index.html

This is a relatively large file, but for a very simple reason. Avoiding external dependencies, libraries, frameworks and files. With the exception of the service-worker and wasm files, everything required for the app is in the index.html; fonts included.

It's not that I have anything against frameworks like node, electron etc. For novice devs with just a little CSS and HTML experience the flat html structure should be easier to play with.

Monolithic files tend to get awkward to work with, but in this case I figured the best way to reduce file complexity was to avoid referencing too many files.

## PWA status

Ribbit installs as an app (Progressive Web App) from the browser menu and works offline once installed. The service worker caches the page, the decoder, the manifest and the app icons. An in-app install button, a usage instructions page and a "how to share" page are still to come.

### Settings

![Settings page](/media/settings.png)

Station ID can be your callsign, a tactical call sign, or another station ID. Phone number is optional and is not transmitted when left blank.

### Chat

![Chat window](/media/chat.png)

If you have thoughts on either screen, please open an Issue.

## Next Steps

Ribbit Payload v1 (draft spec) is the plan for what goes inside each 256-byte Ribbit transmission. In short:

Station ID only. The Name field goes away. Station ID is packed into 6 bytes of base-40, as Opulent Voice does, using Rattlechan's encoding. It is limited to A–Z, 0–9, - and /, up to 9 characters.
Message numbers and "Heard by" receipts. Each message gets a number. Stations that heard it say so in the unused space of their own later messages, so you can see who received yours. Receipts never cause a transmission on their own.
Optional grid square and phone number, sent only when filled in.
Built on Rattlechan's record format, so new fields can be added later without breaking older apps, and Ribbit and Rattlechan messages make sense to each other.

The switch-over takes two releases: first an app that reads both the old and new formats but still sends the old one, then a release that sends the new format. The web app comes first; the Ribbit Android app will follow later.

To check the reference encoder: python3 spec/test_ribbit_payload.py (plain Python 3, no extra packages).

## Developer Info

If you're interested in more regular updates from Alex, he posts [here](https://ham.okita.ninja/)
