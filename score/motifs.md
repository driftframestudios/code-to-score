# Compare a motif over two grooves

A motif is a short musical idea. Run the command from the repository root and open the printed WAV file.

```sh
uv run --locked python -m score.motifs tide
uv run --locked python -m score.motifs chord --transpose 2 -o rehearsals/higher.wav
```

At eight seconds the snare moves from beats two and four to beat three. The four chords repeat and the same lead stays on the same eighth notes. The backing supplies the bass. Both takes run at 120 quarter notes per minute.

[The catalog](motifs.py) maps names to frozen phrases. `theme` uses the list lesson’s pitches. `tide` has a gap after its first note. `reply` leaves the first eighth open. `chord` plays four notes at once. In a slot, `()` means silence at the attack, `(73,)` starts one pitch and `(53, 58, 61, 68)` starts all four. Earlier notes may still ring.

The second command raises the chord by two semitones over the same backing. The key label describes the backing. Use `dataclasses.replace(pick("tide"), tags=("quiet",))` to give a copy a new mood. Tags describe a musical intention. [The mixer](accompaniment.py) chooses the actual samples, rhythm and levels.

[Return to the studio](../README.md)
