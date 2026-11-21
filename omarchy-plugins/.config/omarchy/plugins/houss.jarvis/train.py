"""Teach Jarvis how *you* say "hey Claude".

Run through `jarvis train` (it re-executes this inside Jarvis's virtualenv).

The stock hey_claude model was trained on synthetic American and British
voices only, so it can score a real accent close to zero. This records a few
takes of the user saying the phrase plus some ordinary speech, and fits a
small logistic regression on openWakeWord's own audio embeddings: a "custom
verifier" in openWakeWord's terms. In the daemon the verifier's probability
replaces the stock model's score on every 80 ms frame (a gate of 0).

openWakeWord ships train_custom_verifier, but it only learns from frames the
stock model already scores at 0.5 or more, i.e. from takes that already
work. This version aligns each take on the stock model's peak however low it
is (or on the end of speech when there is no peak), so it learns from exactly
the takes that fail.

Takes are kept in ~/.local/share/houss-jarvis/training, so running it again
adds to them; `jarvis train --reset` starts over.
"""

import glob
import json
import os
import pickle
import shutil
import subprocess
import sys
import time
import wave

import numpy as np

APP = "houss-jarvis"
HERE = os.path.dirname(os.path.realpath(__file__))
DATA_DIR = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), APP)
MODELS_DIR = os.path.join(DATA_DIR, "models")
TRAIN_DIR = os.path.join(DATA_DIR, "training")
POS_DIR = os.path.join(TRAIN_DIR, "positive")
NEG_DIR = os.path.join(TRAIN_DIR, "negative")
SYN_DIR = os.path.join(TRAIN_DIR, "synthetic")
BASE_MODEL = os.path.join(MODELS_DIR, "hey_claude.onnx")
VERIFIER = os.path.join(MODELS_DIR, "hey_claude.verifier.pkl")
VERIFIER_META = os.path.join(MODELS_DIR, "hey_claude.verifier.json")

RATE = 16000
CHUNK = 1280
TAKES = 10

READING = """\
Okay, so this morning I checked the weather and it looked cloudy, maybe some
rain later. Hey, can you remind me to call Clyde about the code review? I
think the cloud bill went up again this month. My cat clawed at the door all
night, so I barely slept. Anyway, let's open the terminal, pull the latest
changes and see if the build passes. Hey Jarvis is a different assistant.
Hello there, how is it going? Let me know when you're free."""

# Spoken by Kokoro's built-in voices as extra "not the wake word" examples:
# sound-alikes the model is known to confuse, plus everyday phrases.
SYNTHETIC = [
    "Hey Clyde, are you coming?", "Hey cloud.", "Okay cloud.", "Hey, Claire!",
    "He clawed at the door.", "Hey, could you?", "Hey Jarvis.", "Hey there.",
    "The cloud is going to rain today.", "Hello, how are you doing?",
    "Can you play some music please?", "Let's go outside.", "Hey guys.",
    "I closed it.", "Hey, look at that.", "It's loud in here.",
    # "hey" on its own and with other names: the first trained model woke on
    # the user's bare "hey", since nothing taught it the second word matters.
    "Hey.", "Hey!", "Hey, hey.", "Hey you.", "Hey Google.", "Hey Siri.",
    "Hey man.", "Hey, what's up?", "Hey, wait.", "Okay.", "Hey Chloe.", "Hey, close it.",
]

# Said by the user in `jarvis train`, as more not-the-wake-word examples.
HEY_PHRASES = ["hey", "hey there", "hey, what's up?", "hey Google", "okay"]
SYNTHETIC_VOICES = ["am_michael", "af_heart", "bm_george", "bf_emma", "am_fenrir", "ff_siwis"]


def bold(text):
    return f"\033[1m{text}\033[0m"


def dim(text):
    return f"\033[2m{text}\033[0m"


def write_wav(path, audio):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(audio.astype(np.int16).tobytes())


def read_wav(path):
    with wave.open(path) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)


class Mic:
    def __init__(self):
        self.proc = subprocess.Popen(["pw-record", "--rate", str(RATE), "--channels", "1",
                                      "--format", "s16", "-"],
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def chunk(self):
        data = self.proc.stdout.read(CHUNK * 2)
        if len(data) < CHUNK * 2:
            raise RuntimeError("the microphone stream ended")
        return np.frombuffer(data, dtype=np.int16)

    def drain(self):
        """Throw away audio buffered while we waited for Enter."""
        os.set_blocking(self.proc.stdout.fileno(), False)
        try:
            while self.proc.stdout.read(65536):
                pass
        except (BlockingIOError, TypeError):
            pass
        os.set_blocking(self.proc.stdout.fileno(), True)

    def close(self):
        self.proc.terminate()


def record_take(mic, vad):
    """Record from 0.6 s before the prompt until 0.6 s after speech ends (4 s max)."""
    mic.drain()
    audio = [mic.chunk() for _ in range(8)]  # lead-in of room sound, ~0.6 s
    print(bold("  ● now"), flush=True)
    vad.reset_states()
    speech = silence = 0
    for _ in range(int(4.0 * RATE / CHUNK)):
        chunk = mic.chunk()
        audio.append(chunk)
        if vad.predict(chunk, frame_size=640) >= 0.5:
            speech += 1
            silence = 0
        else:
            silence += 1
        if speech >= 3 and silence >= 8:
            break
    audio += [mic.chunk() for _ in range(4)]
    return np.concatenate(audio), speech >= 3


def frame_scores(oww, audio, lead_out=None):
    """The stock score and the embedding window the model saw, for every 80 ms chunk.

    Starts like the daemon after a reset: openWakeWord fills its window with
    noise embeddings, then room sound (the clip's own first half second,
    repeated) pushes them out. Windows from that lead-in go to `lead_out`:
    they are exactly what the model sees while nobody is talking.
    """
    oww.reset()
    scores, features = [], []
    room = audio[:RATE // 2] if len(audio) >= RATE // 2 else np.zeros(RATE // 2, dtype=np.int16)
    lead = np.tile(room, 4)[:2 * RATE]  # 2 s: longer than the model's 1.28 s window
    for i in range(0, len(lead) - CHUNK + 1, CHUNK):
        oww.predict(lead[i:i + CHUNK])
        if lead_out is not None:
            lead_out.append(oww.preprocessor.get_features(oww.model_inputs["hey_claude"])[0])
    for i in range(0, len(audio) - CHUNK + 1, CHUNK):
        prediction = oww.predict(audio[i:i + CHUNK])
        scores.append(float(prediction["hey_claude"]))
        features.append(oww.preprocessor.get_features(oww.model_inputs["hey_claude"])[0])
    return np.array(scores), np.array(features)


def speech_span(vad, audio):
    """First and last 80 ms chunk with speech in them."""
    vad.reset_states()
    first, last = None, 0
    for n, i in enumerate(range(0, len(audio) - CHUNK + 1, CHUNK)):
        if vad.predict(audio[i:i + CHUNK], frame_size=640) >= 0.5:
            first = n if first is None else first
            last = n
    return first or 0, last


def take_frames(oww, vad, audio):
    """From one take: windows at the end of the phrase (positive), windows of
    only room sound before it (negative), and the stock model's peak."""
    positive, negative, peak = [], [], 0.0
    for shift in (0, 320, 640, 960):  # small offsets, as openWakeWord's own verifier does
        clip = audio[shift:]
        scores, features = frame_scores(oww, clip, lead_out=negative)
        peak = max(peak, float(scores.max()))
        start, end = speech_span(vad, clip)
        anchor = int(scores.argmax()) if scores.max() >= 0.02 else min(len(scores) - 1, end + 1)
        for k in range(max(0, anchor - 1), min(len(scores), anchor + 2)):
            positive.append(features[k])
        negative += list(features[:max(0, start)])  # still silent: no phrase in the window yet
        # Windows that end well before the phrase does hold "hey" without
        # all of "Claude".
        negative += list(features[start:max(start, end - 4)])
        # And "hey" alone followed by quiet, as when someone just says "hey":
        # cut the take part-way through and let room sound follow.
        if shift == 0 and end > start:
            room = clip[:CHUNK * 6]
            for fraction in (0.4, 0.55):
                cut = (start + int((end - start) * fraction)) * CHUNK
                _, cut_features = frame_scores(oww, np.concatenate([clip[:cut], room, room, room]))
                negative += list(cut_features[start:])
    return positive, negative, peak


def synthesize_negatives():
    import re
    os.makedirs(SYN_DIR, exist_ok=True)
    wanted = {}
    for voice in SYNTHETIC_VOICES:
        for phrase in SYNTHETIC:
            slug = re.sub(r"[^a-z0-9]+", "-", phrase.lower()).strip("-")
            wanted[os.path.join(SYN_DIR, f"{voice}-{slug}.wav")] = (voice, phrase)
    for path in glob.glob(os.path.join(SYN_DIR, "*.wav")):
        if path not in wanted:
            os.remove(path)  # from an older phrase list
    missing = {p: vp for p, vp in wanted.items() if not os.path.exists(p)}
    if not missing:
        return
    from kokoro_onnx import Kokoro
    kokoro = Kokoro(os.path.join(MODELS_DIR, "kokoro", "kokoro-v1.0.onnx"),
                    os.path.join(MODELS_DIR, "kokoro", "voices-v1.0.bin"))
    import scipy.signal
    for path, (voice, phrase) in missing.items():
        lang = {"b": "en-gb", "f": "fr-fr"}.get(voice[0], "en-us")
        samples, sr = kokoro.create(phrase, voice=voice, speed=1.0, lang=lang)
        audio = scipy.signal.resample_poly(samples, RATE, sr)
        write_wav(path, np.clip(audio, -1, 1) * 32767)


def main(argv):
    if "--reset" in argv:
        shutil.rmtree(TRAIN_DIR, ignore_errors=True)
    os.makedirs(POS_DIR, exist_ok=True)
    os.makedirs(NEG_DIR, exist_ok=True)

    import openwakeword
    from openwakeword.model import Model
    from openwakeword.vad import VAD

    oww = Model(wakeword_models=[BASE_MODEL], inference_framework="onnx")
    vad = VAD(model_path=os.path.join(os.path.dirname(openwakeword.__file__),
                                      "resources", "models", "silero_vad.onnx"))

    print(bold("\nTeach Jarvis your \"hey Claude\"\n"))
    print("Jarvis's wake word is paused while this runs.\n")
    mic = Mic()
    stamp = time.strftime("%Y%m%d-%H%M%S")
    try:
        print(bold("Part 1 of 4: stay quiet for 10 seconds."))
        print("This is what your room sounds like when nobody is calling Jarvis.\n")
        input("  Press Enter, then stay silent… ")
        mic.drain()
        print(bold("  ● recording silence"), flush=True)
        room = [mic.chunk() for _ in range(int(10 * RATE / CHUNK))]
        write_wav(os.path.join(NEG_DIR, f"{stamp}-room.wav"), np.concatenate(room))
        print(dim("  done\n"))

        print(bold(f"Part 2 of 4: say \"hey Claude\" {TAKES} times."))
        print("Say it the way you naturally would, not extra carefully. Vary it a little:")
        print("normal, quick, quieter, a bit further from the laptop. Only the phrase, nothing after it.\n")
        take = 0
        while take < TAKES:
            input(f"  Take {take + 1}/{TAKES}: press Enter, then say it… ")
            audio, heard = record_take(mic, vad)
            if not heard:
                print(dim("  didn't catch any speech, again please"))
                continue
            _, _, peak = take_frames(oww, vad, audio)
            write_wav(os.path.join(POS_DIR, f"{stamp}-{take:02d}.wav"), audio)
            verdict = "would have woken it" if peak >= 0.5 else "missed by the stock model"
            print(dim(f"  stock score {peak:.2f}, {verdict}"))
            take += 1

        print(bold("\nPart 3 of 4: say these, which should NOT wake Jarvis."))
        print("Same way as before: Enter, then the phrase.\n")
        for n, phrase in enumerate(HEY_PHRASES):
            while True:
                input(f"  \"{phrase}\": press Enter, then say it… ")
                audio, heard = record_take(mic, vad)
                if heard:
                    break
                print(dim("  didn't catch any speech, again please"))
            write_wav(os.path.join(NEG_DIR, f"{stamp}-hey-{n}.wav"), audio)

        print(bold("\nPart 4 of 4: read this out loud at your normal pace."))
        print("It teaches Jarvis what you sound like when you are NOT calling it.\n")
        print(READING + "\n")
        input("  Press Enter to start, and Enter again when you're done… ")
        mic.drain()
        print(bold("  ● recording"), flush=True)
        import threading
        chunks, done = [], threading.Event()
        def capture():
            while not done.is_set():
                chunks.append(mic.chunk())
        thread = threading.Thread(target=capture, daemon=True)
        thread.start()
        input()
        done.set()
        thread.join(timeout=1)
        write_wav(os.path.join(NEG_DIR, f"{stamp}-reading.wav"), np.concatenate(chunks))
    finally:
        mic.close()

    print(bold("\nTraining…"))
    print(dim("  making sound-alike examples with Kokoro voices (first run only)"))
    synthesize_negatives()
    return fit(oww, vad)


def fit(oww, vad, save=True):
    from openwakeword.custom_verifier_model import flatten_features
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import FunctionTransformer, StandardScaler

    # Negatives: your reading and room recordings, Kokoro sound-alikes, and the
    # silence around every take. The first trained model had no silence among
    # its negatives and woke on a quiet room every few seconds.
    positives, negatives, peaks = [], [], []
    for path in sorted(glob.glob(os.path.join(POS_DIR, "*.wav"))):
        pos, neg, peak = take_frames(oww, vad, read_wav(path))
        positives += pos
        negatives += neg
        peaks.append(peak)
    for path in sorted(glob.glob(os.path.join(NEG_DIR, "*.wav")) + glob.glob(os.path.join(SYN_DIR, "*.wav"))):
        _, features = frame_scores(oww, read_wav(path), lead_out=negatives)
        negatives += list(features)
    features = np.array(positives + negatives)
    labels = np.array([1] * len(positives) + [0] * len(negatives))
    # openWakeWord's own recipe (flattened embeddings, scaled, logistic
    # regression; this pickles the way its Model expects), with classes
    # balanced: ten takes against thousands of frames of other speech.
    verifier = make_pipeline(FunctionTransformer(flatten_features), StandardScaler(),
                             LogisticRegression(C=0.01, class_weight="balanced", max_iter=4000))
    verifier.fit(features, labels)

    # openWakeWord runs a verifier only once the stock score passes a gate.
    # For an accent the stock model scores near zero no gate is low enough,
    # so the gate is 0 and the verifier judges every frame on its own. On
    # simulated accents that caught 12 of 12 unseen phrases with no false
    # wakes in two minutes of other speech, sound-alikes included.
    gate = 0.0
    negative_hits = int((verifier.predict_proba(np.array(negatives))[:, 1] >= 0.5).sum())
    caught = 0
    for path in sorted(glob.glob(os.path.join(POS_DIR, "*.wav"))):
        scores, feats = frame_scores(oww, read_wav(path))
        gated = scores >= gate
        if gated.any() and verifier.predict_proba(feats[gated])[:, 1].max() >= 0.5:
            caught += 1

    if not save:
        return verifier, gate, caught, negative_hits, len(negatives)
    with open(VERIFIER, "wb") as f:
        pickle.dump(verifier, f)
    with open(VERIFIER_META, "w") as f:
        json.dump({"gate": gate, "takes": len(peaks), "trainedAt": time.time(),
                   "stockPeaks": [round(p, 3) for p in peaks]}, f, indent=2)

    stock_ok = sum(p >= 0.5 for p in peaks)
    print(f"\n  Stock model alone: woke on {stock_ok} of {len(peaks)} takes.")
    print(f"  With your verifier: wakes on {caught} of {len(peaks)} takes.")
    print(f"  {negative_hits} false wakes across {len(negatives)} moments of other speech.")
    if negative_hits:
        print(dim("  A few false wakes: running `jarvis train` again with more takes usually fixes it."))
    if min(peaks) < 0.005:
        print(dim("  Some takes scored almost nothing with the stock model; if it still misses,"
                  " record more takes, or rely on \"hey Jarvis\"."))
    print(dim(f"\n  Saved {VERIFIER}"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
