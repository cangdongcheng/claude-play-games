"""Pictures out of my film:  clip.py FILM SECOND SECOND ... FOLDER     for testing my eyes on real scenes"""
import os, sys
import av
film, *seconds, folder = sys.argv[1:]; os.makedirs(folder, exist_ok=True)
with av.open(film) as f:
    v = f.streams.video[0]
    for s in seconds:
        f.seek(int(float(s) / v.time_base), stream=v)
        for picture in f.decode(v):
            if picture.time >= float(s) - .05:
                picture.to_image().save(f"{folder}/f{int(float(s)):05d}.png"); break
