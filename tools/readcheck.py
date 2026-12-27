"""Did the narrator read the beat as written? Local speech recognition, compared with the text.

  python tools/readcheck.py "testo atteso" take.wav [--lang it]     # check one recording

Used by present.py: after each take, the audio is transcribed on this computer (faster-whisper,
nothing is uploaded) and compared word by word with the beat's text. A take is flagged when
words of the text are missing or changed, or when several words were added (a repeated phrase).

What is not checked, because recognition writes them in too many ways: numbers (digits and
number words), and short function words (articles, "di", "e", ...), which recognition itself
often drops. Names are matched loosely ("Tyndall" heard as "Tindal" still counts).

The model is downloaded once, on first use (Whisper "small", about 480 MB, multilingual).
Needs: faster-whisper (conda-forge). Without it, checking is simply off.
"""
from __future__ import annotations

import argparse
import difflib
import queue
import re
import threading
import unicodedata

import numpy as np

MODEL = "small"
SIMILAR = 0.75     # character similarity above which two words count as the same word
MAX_EXTRA = 3      # this many added words (or more) flag the take

# words recognition drops or adds freely: not worth flagging
FUNCTION = {
    "it": set("il lo la i gli le l un uno una un' di a da in con su per tra fra e ed o "
              "del dello della dei degli delle al allo alla ai agli alle dal dallo dalla dai "
              "dagli dalle nel nello nella nei negli nelle sul sullo sulla sui sugli sulle "
              "che ci si ne c".split()),
    "en": set("a an the of to in on at by for and or with from as is it's".split()),
}
NUMBER_WORDS = {
    "it": set("zero uno una due tre quattro cinque sei sette otto nove dieci undici dodici venti "
              "trenta quaranta cinquanta sessanta settanta ottanta novanta cento mille mila "
              "milioni milione miliardi miliardo virgola percento cento per".split()),
    "en": set("zero one two three four five six seven eight nine ten eleven twelve twenty thirty "
              "forty fifty sixty seventy eighty ninety hundred thousand million millions billion "
              "point percent".split()),
}
SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉⁰¹²³⁴⁵⁶⁷⁸⁹", "01234567890123456789")


def words(text: str, lang: str) -> list[str]:
    """Lowercase words without accents, punctuation, numbers and function words."""
    t = unicodedata.normalize("NFKD", text.translate(SUBSCRIPTS).lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[’'`]", " ", t)                    # l'acqua -> l acqua
    out = []
    for w in re.findall(r"[a-z0-9]+", t):
        if any(c.isdigit() for c in w) and not re.fullmatch(r"[a-z]+\d+|\d+[a-z]+", w):
            continue                                # a number
        if w in FUNCTION.get(lang, set()) or w in NUMBER_WORDS.get(lang, set()):
            continue
        out.append(w)
    return out


def letters(text: str) -> str:
    """All the letters and digits of a text, lowercase, without accents or spaces."""
    t = unicodedata.normalize("NFKD", text.translate(SUBSCRIPTS).lower())
    return "".join(c for c in t if c.isalnum() and not unicodedata.combining(c))


def inside(w: str, s: str, threshold: float = 0.8) -> bool:
    """Is w in s, allowing one or two letters to differ?"""
    if w in s:
        return True
    for n in (len(w) - 1, len(w), len(w) + 1):
        for i in range(0, max(len(s) - n + 1, 0)):
            if difflib.SequenceMatcher(None, w, s[i:i + n]).ratio() >= threshold:
                return True
    return False


def same(a: str, b: str) -> bool:
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= SIMILAR


def compare(expected: str, heard: str, lang: str) -> dict:
    """missing: words of the text not heard; extra: words heard but not in the text."""
    e, h = words(expected, lang), words(heard, lang)
    missing, extra = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, e, h, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        a, b = e[i1:i2], h[j1:j2]
        # inside a changed block, pair words that are close enough (recognition spelling)
        used = set()
        for w in a:
            k = next((k for k, x in enumerate(b) if k not in used and same(w, x)), None)
            if k is None:
                missing.append(w)
            else:
                used.add(k)
        extra += [x for k, x in enumerate(b) if k not in used]
    # Recognition often splits or joins words ("ghiacci" -> "gli acci", "ondate" -> "non date"):
    # a word still counts if it is found, nearly intact, in the other text without spaces.
    # Short words ("non", "più") must match exactly: they are too easy to find inside others.
    hs, es = letters(heard), letters(expected)
    missing = [w for w in missing if not (len(w) >= 4 and inside(w, hs))]
    # a fragment of a word of the text is no extra word; a whole word of the text heard twice is
    extra = [x for x in extra if not (len(x) >= 4 and x not in e and inside(x, es))]
    score = 1.0 - len(missing) / max(len(e), 1)
    ok = not missing and len(extra) < MAX_EXTRA
    return {"ok": ok, "score": round(score, 3), "missing": missing, "extra": extra}


class Checker:
    """Transcribes takes in a background thread, so recording never waits for it.

    submit(key, text, audio, sr) queues a take; results() returns the finished ones as
    (key, result) pairs, result = compare(...) plus "heard". If faster-whisper is missing or
    the model can't load, `error` says why and nothing is checked.
    """

    def __init__(self, lang: str, model: str = MODEL, threads: int = 4):
        self.lang, self.model_name, self.threads = lang, model, threads
        self.todo: queue.Queue = queue.Queue()
        self.done: queue.Queue = queue.Queue()
        self.error = ""
        self.ready = False
        threading.Thread(target=self._run, daemon=True).start()

    def submit(self, key, text: str, audio: np.ndarray, sr: int):
        if not self.error:
            self.todo.put((key, text, audio, sr))

    def results(self) -> list:
        out = []
        while not self.done.empty():
            out.append(self.done.get())
        return out

    def _run(self):
        try:
            from faster_whisper import WhisperModel
            model = WhisperModel(self.model_name, device="cpu", compute_type="auto",
                                 cpu_threads=self.threads)
            self.ready = True
        except Exception as e:  # missing package, no network on first download, ...
            self.error = f"reading check off ({type(e).__name__}: {e})"
            return
        while True:
            key, text, audio, sr = self.todo.get()
            try:
                heard = transcribe(model, audio, sr, self.lang)
                self.done.put((key, {**compare(text, heard, self.lang), "heard": heard}))
            except Exception as e:
                self.done.put((key, {"ok": True, "error": str(e)}))


def to16k(audio: np.ndarray, sr: int) -> np.ndarray:
    from scipy.signal import resample_poly
    from math import gcd
    a = audio.astype(np.float32)
    if np.issubdtype(audio.dtype, np.integer):
        a = a / 32768
    g = gcd(int(sr), 16000)
    return resample_poly(a, 16000 // g, int(sr) // g).astype(np.float32)


def transcribe(model, audio: np.ndarray, sr: int, lang: str) -> str:
    segs, _ = model.transcribe(to16k(audio, sr), language=lang, beam_size=5,
                               condition_on_previous_text=False, vad_filter=False)
    return " ".join(s.text.strip() for s in segs).strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text")
    ap.add_argument("wav")
    ap.add_argument("--lang", default="it")
    ap.add_argument("--model", default=MODEL)
    a = ap.parse_args()
    import wave
    from faster_whisper import WhisperModel
    with wave.open(a.wav) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16)
        if w.getnchannels() > 1:
            x = x.reshape(-1, w.getnchannels()).mean(axis=1)
        sr = w.getframerate()
    heard = transcribe(WhisperModel(a.model, device="cpu", compute_type="auto"), x, sr, a.lang)
    r = compare(a.text, heard, a.lang)
    print(f"heard:   {heard}\n{'OK' if r['ok'] else 'CHECK'}  score {r['score']}"
          f"  missing {r['missing']}  extra {r['extra']}")


if __name__ == "__main__":
    main()
