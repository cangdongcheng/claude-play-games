# How the ground reader was made (16 December 2026)

Truth for free: the saved world file knows every tile. It is used **only here**, for training and tests. Reading it while playing
would show caves I have not found, and that would be cheating.

1. `1_pictures.py` takes a picture every 10 s from six films. `world_file.py COPY.wld world.npz` reads a **copy** of the world.
2. `places.py` finds where each picture was taken, by its minimap (1400 of 1552). `fine.py` shifts it until the edges fit.
3. `data.py` cuts tiles and labels them. A quarter of the world (blocks of 40 x 40 tiles) is kept out of the training.
   Left out: pictures with the bag open, and my arena before it was built. `train_ground.py OUT.npz` trains the tile network.
4. `grid_data.py`, `train_grid.py` train the second network, which finds the borders of the tiles; its weights go into `../ground.npz` as `g_...`.
5. `exam.py` tests `../ground.py` with whole pictures; `show_errors.py`, `show.py` draw what it sees.

6. `place_exam.py` stitches the memory of `../place.py` (where am I, counted from my bed) and tests it; `place_player_test.py` tests what `../player.py`
   does with the answer, without the game. New full size pictures from `live.py` go into the memory with `place_exam.py build ../place.npz`.

Training runs in the conda environment `general` (scikit-learn); everything else, and playing, needs only numpy and Pillow.
Data lies in `E:/Claude Play Games/ground`. `data.py` and `grid_data.py` rebuild the deleted training files in under a minute each.

Result, only visible tiles in unseen places: day 99.4 %, night 95.6 %, cave 95.5 %, all 97.7 % (167,408 tiles in 432 pictures).

What this does not show: it is the same world and the same kinds of ground (forest, stone, desert edge); snow, jungle, crimson are hardly
in it. The films are smaller than the live picture. At night and in caves 84 % of the screen is too dark to read. Tested on saved films only.
