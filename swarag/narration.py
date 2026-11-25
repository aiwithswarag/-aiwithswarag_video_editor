"""Local Kokoro narration. Provider selection never falls back to a hosted API."""
from pathlib import Path
import json
import os
import tempfile
import wave
from .runtime import ROOT, write_json
from .timeline import number


def model_directory():
    return Path(os.environ.get('SWARAG_KOKORO_CACHE', ROOT / '.cache/kokoro'))


def available():
    directory = model_directory()
    return all((directory / name).is_file() for name in ('kokoro-v1.0.onnx', 'voices-v1.0.bin'))


def voices():
    if not available():
        return []
    import numpy as np
    with np.load(model_directory() / 'voices-v1.0.bin', allow_pickle=False) as data:
        return sorted(data.files)


def synthesize(text, output, *, voice='am_michael', language='en-us', speed=1.0, overwrite=False):
    if not isinstance(text, str) or not text.strip() or len(text) > 100000:
        raise ValueError('Narration needs 1–100,000 characters of text')
    speed = number(speed, 'narration speed', .5, 2)
    if not available():
        raise RuntimeError('Local Kokoro models are missing. Run Setup.ps1 -Narration once to download public weights.')
    if voice not in voices():
        raise ValueError(f'Unknown local voice: {voice}')
    output = Path(output).resolve()
    if output.suffix.lower() != '.wav':
        raise ValueError('Narration output must be a WAV file')
    if output.exists() and not overwrite:
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    import numpy as np
    import onnxruntime as ort
    from kokoro_onnx import Kokoro
    directory = model_directory()
    options = ort.SessionOptions()
    options.intra_op_num_threads = min(4, os.cpu_count() or 1)
    session = ort.InferenceSession(str(directory / 'kokoro-v1.0.onnx'), sess_options=options, providers=['CPUExecutionProvider'])
    engine = Kokoro.from_session(session, str(directory / 'voices-v1.0.bin'))
    print(f'Generating narration locally with {voice}', flush=True)
    samples, rate = engine.create(text, voice=voice, speed=speed, lang=language)
    if not len(samples) or not np.isfinite(samples).all():
        raise RuntimeError('Narrator returned invalid audio')
    with tempfile.NamedTemporaryFile(suffix='.wav', dir=output.parent, delete=False) as f:
        partial = Path(f.name)
    try:
        with wave.open(str(partial), 'wb') as wav:
            wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(rate)
            wav.writeframes((np.clip(samples, -1, 1) * 32767).astype('<i2').tobytes())
        os.replace(partial, output)
    finally:
        partial.unlink(missing_ok=True)
    report = {'path': str(output), 'duration': len(samples) / rate, 'sample_rate': rate,
              'voice': voice, 'language': language, 'speed': speed, 'provider': 'local-kokoro',
              'model_license': 'Apache-2.0', 'generated_voice': True}
    write_json(output.with_suffix('.narration.json'), report)
    return report
