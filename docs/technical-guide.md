# Packer technical guide

## Source and command line

Windows 10/11 and Python 3.10+ are supported by the desktop application.

```sh
python -m pip install -r requirements.txt
python packer.py
python -m unittest discover -s tests
```

The GUI can select a target executable and crop a cover. The CLI works without Qt:

```sh
python dvp.py ./demo ./out/demo.dvp --name Demo --exe Demo.exe --game-id mbo-demo --game-version 0.1.0 --workmods
```

Create a stable lowercase game ID for a compatible game. The ID must match the Workmods game registration and game SDK. Enable Workmods only when the game already supports it.

## Format

DVP packages are ZIP archives with original relative file paths and a single root `manifest.json`. Legacy metadata includes name, exe, version, cover, and size. DVP 2 adds optional game identity, version and integration flags. Reserve the root manifest for the package; older packages remain readable.

The normative [DVP 2 schema](https://github.com/Made-by-One/Made-by-One.github.io/blob/main/spec/dvp-v2.schema.json) and [cross-project compatibility guide](https://github.com/Made-by-One/Made-by-One.github.io/blob/main/spec/README.md) live in the studio repository. See the [previous README](reference/README.md) for the older manifest example.

Published Windows packages include application files and the Python runtime. Extract the full archive before starting the executable.
