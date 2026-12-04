# Media Kit V1: render adapters

The unchanged master belongs in private archival storage, never the source tree. The five-second silent boot derivative must match SHA-256 49a098db1430c4fae65ae599fc575ba80bef0d15d1d4736e30600a04a5118e01 (3,406,723 bytes). Both adapters use that derivative at 1280×720, 24 fps and 120 frames. They do not download media or use the soundtrack.

- HyperFrames: in a separate render scratch directory copy hyperframes.html to index.html and the verified derivative to boot.mp4 beside it. Use the existing local CLI only; no dependency auto-install. See [composition docs](https://hyperframes.heygen.com/concepts/compositions).
- Remotion: in an already provisioned scratch project put remotion.tsx in src and the derivative in public/boot.mp4. Use the existing supported render CLI; this adapter uses [OffthreadVideo](https://www.remotion.dev/docs/offthreadvideo) for local rendering.
- Keep output separate from original assets. Confirm stream count, 120 frames, resolution, and absence of an audio stream with FFprobe. Do not equate matching media properties with bit-identical output. Cloud rendering, a full trailer, and publication are not authorized here.

The original pipeline/build.py stays unchanged in the archived kit. These are isolated adapter starting points, not proof either renderer was executed.