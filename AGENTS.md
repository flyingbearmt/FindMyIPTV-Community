# FindMyIPTV Community

For playlist requests, follow [PROMPT.md](PROMPT.md) on the user's actual network. Use the existing CLI. Keep playlists and reports local.

For development, run `python3 -m unittest discover -s tests -v`. Keep tests offline and fixtures synthetic. Fixed catalogs live in `tools/catalog.py`, HLS sampling in `tools/hls.py`, and selection and file export in `findmyiptv.py`. Feed samples to FFmpeg over stdin.
