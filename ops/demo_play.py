"""Play the music of predicted MusicXML lines: MusicXML -> MIDI -> WAV/MP3 with a soundfont, optionally played.

  .venv-audio/bin/python ops/demo_play.py <file.musicxml | folder> [more ...] [--out DIR] [--play] [--mp3] [--bpm 90]

Per input prints: the MIDI/WAV/MP3 paths written, duration in seconds, number of notes.
music21 refusing a file is the one caught case: it is logged and our minimal reader (pitch, duration, chord, tie, rest, backup) is used.
"""
import argparse, shutil, subprocess, sys, wave
import xml.etree.ElementTree as ET
from pathlib import Path

import mido, numpy as np, tinysoundfont
from music21 import converter, midi, tempo

ROOT = Path(__file__).resolve().parent.parent
SOUNDFONT = ROOT / "data/tools/soundfonts/TimGM6mb.sf2"
RATE = 44100
STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def minimal_midi(path: Path, bpm: float) -> mido.MidiFile:
    """Our own reader: both staves, chords, ties, rests, backup/forward; no repeats, no grace-note timing."""
    part_notes = []  # (start_div, dur_div, pitch)
    for part in ET.parse(path).getroot().iter("part"):
        t, divisions, last_start, open_ties = 0, 1, 0, {}
        for m in part.iter("measure"):
            m_start = t
            for e in m:
                if e.tag == "attributes" and e.find("divisions") is not None:
                    divisions = int(e.find("divisions").text)
                elif e.tag == "backup":
                    t -= int(e.find("duration").text)
                elif e.tag == "forward":
                    t += int(e.find("duration").text)
                elif e.tag == "note":
                    if e.find("grace") is not None:
                        continue
                    dur = int(e.find("duration").text)
                    start = last_start if e.find("chord") is not None else t
                    if e.find("pitch") is not None:
                        p = e.find("pitch")
                        alter = int(float(p.findtext("alter", "0")))
                        pitch = 12 * (int(p.findtext("octave")) + 1) + STEP[p.findtext("step")] + alter
                        tie_types = {x.get("type") for x in e.findall("tie")}
                        if pitch in open_ties and "stop" in tie_types:
                            open_ties[pitch][1] += dur
                            if "start" not in tie_types:
                                del open_ties[pitch]
                        else:
                            note = [start / divisions, dur / divisions, pitch]
                            part_notes.append(note)
                            if "start" in tie_types:
                                open_ties[pitch] = note
                    last_start = start
                    if e.find("chord") is None:
                        t += dur
    mid = mido.MidiFile(ticks_per_beat=480)
    events = []
    for start, dur, pitch in part_notes:
        events.append((round(start * 480), 1, mido.Message("note_on", note=pitch, velocity=80)))
        events.append((round((start + dur) * 480), 0, mido.Message("note_off", note=pitch)))
    track = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm))])
    last = 0
    for tick, _, msg in sorted(events, key=lambda x: (x[0], x[1])):
        track.append(msg.copy(time=tick - last))
        last = tick
    mid.tracks.append(track)
    return mid


def to_midi(path: Path, midi_path: Path, bpm: float) -> str:
    try:
        score = converter.parse(str(path))
        if not score.flatten().getElementsByClass(tempo.MetronomeMark):
            score.insert(0, tempo.MetronomeMark(number=bpm))
        mf = midi.translate.streamToMidiFile(score)
        mf.open(str(midi_path), "wb"); mf.write(); mf.close()
        return "music21"
    except Exception as err:   # the one caught case: music21 refuses our output
        print(f"  music21 refused {path.name}: {type(err).__name__}: {err}; using the minimal reader", file=sys.stderr)
        minimal_midi(path, bpm).save(str(midi_path))
        return "minimal"


def render(midi_path: Path, wav_path: Path) -> tuple[float, int]:
    synth = tinysoundfont.Synth(samplerate=RATE)
    sf = synth.sfload(str(SOUNDFONT))
    for ch in range(9):   # acoustic grand piano on every melodic channel
        synth.program_select(ch, sf, 0, 0)
    chunks, notes = [], 0
    for msg in mido.MidiFile(str(midi_path)):   # iteration yields delays in seconds
        n = int(round(msg.time * RATE))
        if n:
            chunks.append(np.frombuffer(synth.generate(n), dtype=np.float32))
        if msg.type == "note_on" and msg.velocity > 0:
            synth.noteon(msg.channel, msg.note, msg.velocity); notes += 1
        elif msg.type in ("note_off", "note_on"):
            synth.noteoff(msg.channel, msg.note)
    chunks.append(np.frombuffer(synth.generate(RATE), dtype=np.float32))   # 1 s release tail
    audio = np.concatenate(chunks)
    peak = float(np.abs(audio).max()) or 1.0
    pcm = (audio / peak * 0.9 * 32767).astype("<i2")
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(pcm.tobytes())
    return len(audio) / 2 / RATE, notes


def play(path: Path):
    for player in ("paplay", "aplay", "afplay"):
        if shutil.which(player):
            subprocess.run([player, str(path)], check=True)
            return
    print(f"  no audio player found; play this file instead: {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, default=Path("demo_audio"))
    ap.add_argument("--play", action="store_true")
    ap.add_argument("--mp3", action="store_true", help="also write an MP3 (needs ffmpeg)")
    ap.add_argument("--bpm", type=float, default=90)
    a = ap.parse_args()
    files = [f for p in a.inputs for f in (sorted(p.glob("*.musicxml")) if p.is_dir() else [p])]
    a.out.mkdir(parents=True, exist_ok=True)
    for f in files:
        midi_path, wav_path = a.out / (f.stem + ".mid"), a.out / (f.stem + ".wav")
        reader = to_midi(f, midi_path, a.bpm)
        seconds, notes = render(midi_path, wav_path)
        if notes == 0:
            print(f"{f.stem}: no audio (0 notes parsed)")
            continue
        written = [midi_path, wav_path]
        if a.mp3:
            mp3 = wav_path.with_suffix(".mp3")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path), "-b:a", "96k", str(mp3)], check=True)
            written.append(mp3)
        print(f"{f.stem}: {seconds:.1f} s, {notes} notes, reader={reader}; wrote " + " ".join(map(str, written)))
        if a.play:
            play(wav_path)


if __name__ == "__main__":
    main()
