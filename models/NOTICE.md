# Models

- `yunet.onnx`: YuNet face detector (face_detection_yunet_2023mar) from https://github.com/opencv/opencv_zoo, MIT licence.
- `selfie_segmenter.tflite`: MediaPipe Selfie Segmenter from https://ai.google.dev/edge/mediapipe/solutions/vision/image_segmenter, Apache License 2.0.
- Kokoro-82M narration weights: downloaded separately into `.cache/kokoro`, Apache-2.0, from [hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M). The ONNX distribution is supplied by [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx), whose wrapper is MIT. Download checksums and URLs are in `assets/downloads.lock.json`. No voice model is committed here.
- Faster Whisper speech recognition weights are downloaded separately into `.cache/whisper`; retain their model cards and license notices. User audio is not sent to the model host.
