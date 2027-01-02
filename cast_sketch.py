"""Turn a "Claude Calling Orson" sketch into sound, with an ElevenLabs voice for everyone who speaks.

    python cast_sketch.py script "Claude Calling Orson - Nobody Seems to Be Doing Anything About It.md"
    python cast_sketch.py voices
    python cast_sketch.py check "casting/Nobody Seems to Be Doing Anything About It.txt"
    python cast_sketch.py speak "casting/Nobody Seems to Be Doing Anything About It.txt" --part "Big letters"

script  Works out who says every line, and writes it to the casting folder for you to read and change.
        When Claude reads from a diary or a letter, the words are looked up in diaries.db and go to whoever wrote them.
        Also adds anyone new to casting/voices.json, with an empty space for their voice.
voices  Lists the voices in your ElevenLabs account, with the ids to copy into voices.json.
check   Counts the lines and characters, and says who still needs a voice. Sends nothing and costs nothing.
speak   USES CREDITS. Records the sketch in pieces, joins them, and saves one .wav in casting/audio.
        --part records one section only, which is a cheap way to try the voices.
        Every piece is kept, so running it again only pays for pieces whose words, voices or model have changed.
        --redo 3 records piece 3 again, if you didn't like how it came out.

A silence in the sketch ends a piece, and becomes a real silence. You can add directions inside a line: [whispering] They never come down on the sand.
For a sound effect, add a line like this to the script: # (Sound, 2 seconds, 40%: one drip of water into a bucket)
The percentage is how loud, and can be left out. Sounds cost 40 credits a second, and the same words twice are only paid for once.
voices and speak need a line ELEVENLABS_API_KEY=... in a file called .env in this folder. Git ignores that file.
Your sketch is never changed. Needs nothing but Python.
"""
import argparse
import array
import hashlib
import json
import os
import re
import sqlite3
import sys
import urllib.error
import urllib.parse
import urllib.request
import wave
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASTING = HERE / "casting"
VOICES = CASTING / "voices.json"
API = "https://api.elevenlabs.io"
MODEL = "eleven_v4"
RATE = 24000        # sound samples a second. 44100 needs a dearer plan
SOUNDS, LOUD = "eleven_text_to_sound_v3", 40      # the model for sound effects, and how loud they usually are, in %
LONGEST = 2000      # characters in one piece: ElevenLabs says longer ones may be cut short
GAP, NEW_PART, SILENCE = 0.4, 1.5, 2.5      # seconds of quiet: between pieces, between sections, and for (Silence.)
SHORTEST = 5        # quotes of fewer words than this ("some") stay with whoever is quoting them

HELP = """\
# Who says what. Change anything you like, then run: python cast_sketch.py check, and then speak.
# Each line is NAME: words. Lines with no gap between them are one paragraph, and the voice changes in the middle.
# "## " starts a new section. "# (Silence.)" is a pause. "# (Sound, 2 seconds: a drip)" is a sound effect.
# Other lines starting with "# " are notes, and aren't spoken.
"""


# ---- who wrote it?
def plain(text):
    """Only the letters and numbers, so that a comma or a different quote mark doesn't matter."""
    return " ".join(re.sub(r"[^a-z0-9 ]", "", text.lower().replace("-", " ")).split())


def read_writings():
    """Everything the creatures wrote, as (name, words): first what was kept, then the versions that weren't."""
    kept, unused = set(), set()
    with closing(sqlite3.connect(f"{(HERE / 'diaries' / 'diaries.db').as_uri()}?mode=ro", uri=True)) as db:
        for table in ("diaries", "letters"):
            for creature, voice, text, versions in db.execute(f"SELECT creature, voice, text, versions FROM {table}"):
                name = "PLAIN" if voice == "plain" else {1: "VERA", 2: "PIM"}.get(creature, f"NO. {creature}")
                if text:
                    kept.add((name, plain(text)))
                unused.update((name, plain(v["text"])) for v in json.loads(versions or "[]"))
    return kept, unused


def who_wrote(quote, writings):
    """The only creature who wrote these words, or None if nobody did, or if several did."""
    words = plain(quote)
    if len(words.split()) < SHORTEST:
        return None
    for group in writings:
        names = {name for name, text in group if f" {words} " in f" {text} "}
        if names:
            return names.pop() if len(names) == 1 else None
    return None


# ---- the sketch
def read_sketch(text):
    """The sketch as a list of ("part", title), ("note", words) and ("speech", name, words)."""
    found, speaker = [], None
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n")):
        block = " ".join(block.split())
        said = re.match(r"\*\*([^*:]+):\*\*\s*(.*)", block)
        if not block or set(block) == {"-"} or block.startswith("## "):
            continue
        if block.startswith("### "):
            found.append(("part", block[4:]))
        elif said:
            speaker = said[1].upper()
            found.append(("speech", speaker, said[2]))
        elif re.fullmatch(r"\*[^*]+\*", block) or speaker is None:      # a stage direction, or the small print
            found.append(("note", block.strip("*")))
        else:
            found.append(("speech", speaker, block))                    # the same person, carrying on
    return found


def split_speech(speaker, words, writings, halves):
    """One speech as [(name, words)], giving quotes from diaries and letters to the creatures who wrote them."""
    words = words.replace("“", '"').replace("”", '"')
    bits = words.split('"')                                             # every second bit is inside quote marks
    if len(bits) % 2 == 0:
        return [(speaker, words)]
    pieces = []
    for i, bit in enumerate(bits):
        owner = (halves.get(bit) or who_wrote(bit, writings)) if i % 2 else None
        if owner:
            pieces.append([owner, bit.strip()])
        else:
            bit = f'"{bit}"' if i % 2 else bit
            if pieces and pieces[-1][0] == speaker:
                pieces[-1][1] += bit
            else:
                pieces.append([speaker, bit])
    return [(name, text.strip()) for name, text in pieces if plain(text)]


def rejoin(found, writings):
    """A quote broken off with "..." and picked up later: find its owner from the two halves together."""
    owners, open_quote = {}, None
    for n, item in enumerate(found):
        if item[0] == "speech":
            for quote in re.findall(r'"([^"]+)"', item[2]):
                if open_quote and quote.startswith("..."):
                    owner = who_wrote(open_quote[1] + " " + quote, writings)
                    if owner:
                        owners[open_quote] = owners[(n, quote)] = owner
                open_quote = (n, quote) if quote.endswith("...") else None
    return owners


def make_script(sketch):
    writings = read_writings()
    found = read_sketch(sketch.read_text(encoding="utf-8"))
    halves = rejoin(found, writings)
    lines = [HELP]
    for n, item in enumerate(found):
        if item[0] == "part":
            lines.append(f"\n## {item[1]}\n")
        elif item[0] == "note":
            lines.append(f"# {item[1]}\n")
        else:
            here = {quote: owner for (where, quote), owner in halves.items() if where == n}
            pieces = split_speech(item[1], item[2], writings, here)
            lines.append("\n".join(f"{name}: {text.replace('*', '')}" for name, text in pieces) + "\n")
    return "\n".join(lines)


def read_script(text):
    """The script as [(title, [paragraph])], each paragraph a list of (name, words).
    None is a silence, and a tuple (seconds, loudness, description) is a sound effect."""
    parts, paragraph = [("Opening", [])], []
    for number, line in enumerate([*text.splitlines(), ""], 1):
        line = line.strip()
        if line.startswith("## "):
            parts.append((line[3:], []))
            paragraph = []
        elif not line:
            paragraph = []
        elif line.lower().startswith("# (silence"):
            parts[-1][1].append(None)
            paragraph = []
        elif line.lower().startswith("# (sound"):
            sound = re.fullmatch(r"# \(sound, ([\d.]+) seconds?(?:, (\d+)%)?: (.+)\)", line, re.I)
            if not sound or not 0.5 <= float(sound[1]) <= 30:
                sys.exit(f"Line {number} should look like this, with 0.5 to 30 seconds: # (Sound, 2 seconds, 40%: one drip of water)")
            parts[-1][1].append((float(sound[1]), int(sound[2] or LOUD), sound[3]))
            paragraph = []
        elif not line.startswith("#"):
            said = re.match(r"([^a-z:]+):\s*(.+)", line)
            if not said:
                sys.exit(f'Line {number} doesn\'t start with a NAME in capitals and a colon: "{line[:60]}"')
            if not paragraph:
                parts[-1][1].append(paragraph)
            paragraph.append((said[1].strip(), said[2]))
    return [part for part in parts if part[1]]


# ---- ElevenLabs
def key():
    if os.environ.get("ELEVENLABS_API_KEY"):
        return os.environ["ELEVENLABS_API_KEY"]
    env = HERE / ".env"
    for line in env.read_text(encoding="utf-8-sig").splitlines() if env.exists() else []:
        name, _, value = line.partition("=")
        if name.strip() == "ELEVENLABS_API_KEY" and value.strip():
            return value.strip().strip("\"'")
    sys.exit("No key found. Put a line ELEVENLABS_API_KEY=... in a file called .env in this folder.")


def ask(path, message=None):
    """Ask ElevenLabs for something. Gives back the raw answer."""
    headers = {"xi-api-key": key(), "Content-Type": "application/json"}
    body = json.dumps(message).encode() if message else None
    try:
        with urllib.request.urlopen(urllib.request.Request(API + path, body, headers), timeout=300) as answer:
            return answer.read()
    except urllib.error.HTTPError as problem:
        sys.exit(f"ElevenLabs said no ({problem.code}): {problem.read().decode(errors='replace')[:600]}")
    except urllib.error.URLError as problem:
        sys.exit(f"Couldn't reach ElevenLabs: {problem.reason}")


def list_voices():
    page = ""
    while page is not None:
        answer = json.loads(ask("/v2/voices?" + urllib.parse.urlencode({"page_size": 100, **({"next_page_token": page} if page else {})})))
        for v in answer["voices"]:
            about = ", ".join(str(x) for x in (v.get("labels") or {}).values() if x)
            print(f"{v['voice_id']}  {v['name']}" + (f"  ({about})" if about else ""))
        page = answer.get("next_page_token") if answer.get("has_more") else None


def pieces_of(parts):
    """The script cut into pieces short enough to record, as [(seconds of quiet before it, [(name, words)] or a sound effect)]."""
    pieces = []
    for _, paragraphs in parts:
        quiet, run = NEW_PART, []
        for paragraph in [*paragraphs, None]:
            if isinstance(paragraph, list):
                run.append(paragraph)
                continue
            for piece in cut(run):                          # a silence or a sound ends the run of talking
                pieces.append((quiet, piece))
                quiet = GAP
            run = []
            if paragraph is None:
                quiet = SILENCE
            else:
                pieces.append((quiet, paragraph))
                quiet = GAP
    return pieces


def cut(run):
    """Paragraphs with no pause between them, as pieces of about the same size."""
    sizes = [sum(len(words) for _, words in paragraph) for paragraph in run]
    fair = sum(sizes) / max(1, -(-sum(sizes) // LONGEST))                   # so that the last piece isn't a scrap
    piece, size = [], 0
    for paragraph, more in zip(run, sizes):
        if piece and (size + more > LONGEST or size >= fair):
            yield piece
            piece, size = [], 0
        piece, size = piece + paragraph, size + more
    if piece:
        yield piece


def prepare(heard, seconds, percent):
    """A sound effect ready to join in: one channel, its loudest moment at this percentage of the most there can be, and faded out."""
    samples = array.array("h", heard)
    if len(samples) > 1.5 * seconds * RATE:                 # they come in stereo, with left and right taking turns
        samples = [(left + right) / 2 for left, right in zip(samples[::2], samples[1::2])]
    scale, end = 32767 * percent / 100 / max(1, max(map(abs, samples))), len(samples)
    fade = RATE // 4
    return array.array("h", (round(x * scale * min(1, (end - n) / fade)) for n, x in enumerate(samples))).tobytes()


def speak(parts, voices, out, model, redo):
    """Record whatever hasn't been recorded already, then join it all up."""
    kept = CASTING / "audio" / "pieces"
    kept.mkdir(parents=True, exist_ok=True)
    pieces, sound = pieces_of(parts), b""

    def record(n):
        """Make sure piece n is on the disk. Gives back its file, and whether it had to be recorded."""
        piece = pieces[n - 1][1]
        if isinstance(piece, tuple):
            path, message = "/v1/sound-generation", {"model_id": SOUNDS, "text": piece[2], "duration_seconds": piece[0]}
        else:
            path = "/v1/text-to-dialogue"
            message = {"model_id": model, "inputs": [{"text": words, "voice_id": voices[name]} for name, words in piece]}
        file = kept / (hashlib.sha256(json.dumps(message, sort_keys=True).encode()).hexdigest()[:20] + ".pcm")
        fresh = n in redo or not file.exists()
        if fresh:
            heard = ask(f"{path}?output_format=pcm_{RATE}", message)
            if len(heard) < RATE // 5 or len(heard) % 2:
                sys.exit(f"Piece {n} came back empty or broken, so it wasn't kept. The ones before it are safe.")
            file.write_bytes(heard)
        return file, fresh

    with ThreadPoolExecutor(2) as pool:                     # two at a time
        try:
            takes = list(pool.map(record, range(1, len(pieces) + 1)))
        except BaseException:
            pool.shutdown(cancel_futures=True)              # something went wrong, so don't pay for any more
            raise
    for n, ((quiet, piece), (file, fresh)) in enumerate(zip(pieces, takes), 1):
        heard = file.read_bytes()
        if isinstance(piece, tuple):
            heard = prepare(heard, piece[0], piece[1])
            about = f"{piece[0]:g} seconds of sound"
            first = piece[2]
        else:
            about = f"{sum(len(w) for _, w in piece):,} characters"
            first = f"{piece[0][0]}: {piece[0][1]}"
        at = len(sound) / RATE / 2 + (quiet if sound else 0)
        sound += (b"" if not sound else bytes(2 * int(RATE * quiet))) + heard
        print(f"Piece {n:2} of {len(pieces)}, from {int(at // 60)}:{int(at % 60):02}, {about}, "
              f"{'recorded' if fresh else 'already had it'}: {first[:50]}", flush=True)
    with wave.open(str(out), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(sound)
    print(f"Saved {out} ({len(sound) / RATE / 120:.1f} minutes)")


def load_voices():
    return json.loads(VOICES.read_text(encoding="utf-8")) if VOICES.exists() else {}


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("do", choices=["script", "voices", "check", "speak"])
    a.add_argument("file", nargs="?", type=Path)
    a.add_argument("--part", help="one section, by its title")
    a.add_argument("--model", default=MODEL, help=f"an ElevenLabs model id (usually {MODEL})")
    a.add_argument("--redo", type=int, nargs="+", default=[], help="pieces to record again, by number")
    a.add_argument("--again", action="store_true", help="write the script again, losing any changes you made to it")
    a = a.parse_args()
    if a.do == "voices":
        return list_voices()
    if not a.file or not a.file.exists():
        sys.exit(f"Which file? {a.file or 'Nothing'} isn't there.")

    if a.do == "script":
        out = CASTING / (a.file.stem.removeprefix("Claude Calling Orson - ") + ".txt")
        if out.exists() and not a.again:
            sys.exit(f"{out} is already there, perhaps with changes of yours. Add --again to write over it.")
        text = make_script(a.file)
        CASTING.mkdir(exist_ok=True)
        out.write_text(text, encoding="utf-8")
        a.file = out
        print(f"Wrote {out}")

    parts = read_script(a.file.read_text(encoding="utf-8-sig"))
    if a.part:
        titles = [title for title, _ in parts]
        parts = [part for part in parts if part[0].lower() == a.part.lower()]
        if not parts:
            sys.exit(f"No section called {a.part}. There are: {', '.join(titles)}")
    count = {}
    for name, words in (piece for _, paragraphs in parts for paragraph in paragraphs
                        if isinstance(paragraph, list) for piece in paragraph):
        lines, letters = count.get(name, (0, 0))
        count[name] = lines + 1, letters + len(words)
    voices = load_voices()
    if a.do == "script" and set(count) - set(voices):
        voices = {**voices, **{name: "" for name in count if name not in voices}}
        VOICES.write_text(json.dumps(voices, indent=2), encoding="utf-8")
    for name, (lines, letters) in sorted(count.items(), key=lambda c: -c[1][1]):
        print(f"{name:10}{lines:5} lines{letters:8,} characters   {voices.get(name) or 'NO VOICE YET'}")
    print(f"{'Total':10}{sum(n for n, _ in count.values()):5} lines{sum(n for _, n in count.values()):8,} characters, in {len(parts)} sections")
    sounds = {(p[0], p[2]) for _, paragraphs in parts for p in paragraphs if isinstance(p, tuple)}
    if sounds:
        print(f"Sounds    {len(sounds):5} different, {sum(s for s, _ in sounds):g} seconds, about {sum(s for s, _ in sounds) * 40:,.0f} credits")

    if a.do == "speak":
        missing = [name for name in count if not voices.get(name)]
        if missing:
            sys.exit(f"Nothing sent. These need a voice in {VOICES}: {', '.join(missing)}")
        name = a.file.stem + (f" - {parts[0][0]}" if a.part else "")
        speak(parts, voices, CASTING / "audio" / f"{name}.wav", a.model, a.redo)


if __name__ == "__main__":
    main()
