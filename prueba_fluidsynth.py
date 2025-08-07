import fluidsynth, time, pathlib
fs = fluidsynth.Synth()
err = fs.start(driver="dsound")      # <-- cambia driver aquí si falla
print("start =", err)
sfid = fs.sfload(str(pathlib.Path("timpani_collections.sf2").resolve()))
fs.program_select(0, sfid, 0, 0)
fs.noteon(0, 60, 100)
time.sleep(1)
fs.delete()      # libera audio
