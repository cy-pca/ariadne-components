# Earth

`components/earth_view.ari`: the earth and the moon under the sun, where they are now, for an
app's main screen or a viewer window, in every Ariadne host. Live:
[the gallery](https://cy-pca.github.io/ariadne-components/#earth), or
[in the Ariadne shell](https://cy-pca.github.io/ariadne-components/shell/?arg=--open&arg=earth).

The earth and the moon under the sun, where they are now: NASA's Blue Marble, lit for the date
and the UTC time (the sub-solar point and the season's tilt from a low-precision solar
ephemeris), the sun glinting on the oceans, the land's relief and the sea floor's from NOAA's
ETOPO 2022, the cities' lights on the night side, two layers of evolving clouds (today's, from
NASA GIBS, where the network reaches it), the glow of the atmosphere round the limb, the sun in
the sky, and the moon where a lunar series puts it (Meeus's, about 10″), in its phase, its shadow falling on the
earth when it hides the sun. It can be zoomed in on, low over a place. It began as TX.WTF's old
WebGL page background (`web/js/backgrounds/earth.js`, three.js), and it runs both ways: as the
main screen (the full-window main view behind every window) and in a viewer window.

| The main screen (`bin/earth`) | In the Ariadne shell's viewer window | The shell's main screen |
|---|---|---|
| ![](img/earth-main-screen.jpg) | ![](img/earth-shell-window.jpg) | ![](img/earth-shell-main-screen.jpg) |
| **A host's background** (`load:` with `view: main`, `--framing right`) | **arigl-web**, in a browser | **arigl --terminal** (half-blocks) |
| ![](img/earth-host-background.jpg) | ![](img/earth-web.jpg) | ![](img/earth-arigl-terminal.jpg) |
| **Sunrise** (`--framing sunrise`): the sun past the limb, the cities' lights | **The 2026-08-12 eclipse**: the moon's shadow over the North Atlantic | **The moon** (`--framing system --moon-distance 10`): drawn close, in its phase |
| ![](img/earth-sunrise.jpg) | ![](img/earth-eclipse.jpg) | ![](img/earth-system.jpg) |
| **ari** (FTXUI, no GL): the main window | **ari** (tvision): its window | **Close** (`--framing close`), a satellite's view |
| ![](img/earth-ari-main-window.jpg) | ![](img/earth-ari-tvision-window.jpg) | ![](img/earth-close.jpg) |
| **The 2028-12-31 lunar eclipse** (`--framing moon`): the moon in the earth's shadow | **The sea floor** (`--transparency 100 --grid --no-clouds`): the water taken away | **See-through water** (`--transparency 60`): New Zealand's shelves pale through it |
| ![](img/earth-lunar-eclipse.jpg) | ![](img/earth-sea-floor.jpg) | ![](img/earth-sea-glass.jpg) |
| **Zoomed** (`--framing zoom --place -40,172 --altitude 2500`): New Zealand, the sea as photographs show it, its shelves pale and the sun's glint | **Japan, the water taken away** (`--place 37,142 --altitude 2500 --transparency 100`): its relief and the Japan Trench | **The same view before ETOPO**: the GEBCO bump map's steps |
| ![](img/earth-zoom.jpg) | ![](img/earth-zoom-japan.jpg) | ![](img/earth-zoom-before.jpg) |

| | |
|---|---|
| `components/earth_view.ari` | the globe: the scene, its settings, and a terminal fallback |
| `apps/earth/main.ari` | the earth app: the globe as the main screen, with a View menu that moves it into a window and back |
| `apps/catalog.json` | the shell's catalog: Apps > Earth |
| `bin/earth`, `bin/earth.cmd` | the launcher (POSIX sh; Windows cmd) |

## Running it

```sh
bin/earth                                   # arigl: the globe as the main screen
bin/earth -- --spin 240 --framing right     # its options after --
bin/earth --terminal                        # arigl --terminal: the scene in half-blocks or real pixels
bin/earth --shell                           # libcvc's Ariadne shell, with Earth open in its window
bin/earth --offline                         # no network: the packaged clouds, not today's
arigl --shell apps/catalog.json             # the same, by hand: Apps > Earth
```

In a browser: `web/stage.sh <prefix>/share/arigl-web OUT` lays arigl-web's page beside the
documents, with `web/ariadne.config.json` (the app, the files it fetches beside it, and
`--net-allow https://gibs.earthdata.nasa.gov` for today's clouds and `--net-allow
https://cvcpkg.org` for the relief tiers); serve OUT and open it (`ari.html` for the terminal
page).

In the shell, Earth opens in its viewer window. Its application menu's *Show in the main view*
makes it the shell's main screen, and *Show in a window* (or Escape held for a second) puts it
back. Its *Globe* page is in the shell's Settings.

## In another document

Installed (`cvcpkg install ariadne-components`), the component is
`cvc://components/ariadne-components/earth_view.ari`. As a host's background:

```yaml
front: app.front                     # the application in the main view
root:
  - load: cvc://components/ariadne-components/earth_view.ari
    as: earth
    view: main                       # behind every window; leave it out for a viewer window
    argv: [--framing, right, --spin, "240"]
```

From a checkout, load `components/earth_view.ari` by its relative path instead.

## Options

Given on the command line (or a `load:`'s `argv:`), and live afterwards under `earth.*` (its
*Earth controls* window, from its Earth menu's *Settings* (in the Ariadne shell, *Apps > Earth >
Settings*), its settings page, or a program's `state-set`):

| Option | What | Default |
|---|---|---|
| `--time T` | the moment shown, seconds since 1970 UTC | now |
| `--spin S` | seconds a turn: 86400 is real time; 120 two minutes a turn (the clock then runs 720 times as fast, the sun and the moon with it); 0 holds it | 86400 |
| `--turn`, `--no-turn` | whether the earth turns with the time under a still camera (the controls' *Turn with the time*). Off, it holds still where it is, for the mouse alone to turn, and the sun, its light, the moon and the stars go round it as the time runs; the camera's up is then the earth's axis, so north stays up and a drag across turns the view along the parallels | on |
| `--clock` | a clock: the earth held still with the camera over the time zone's meridian (15° an hour from Greenwich's), so the daylight on it tells the time there; turning it on sets the time shown to now, at real time | off |
| `--utc-offset H` | the clock's time zone, in hours from UTC: `-6`, `5.5`, or `-0600` as `date +%z` gives it (the controls' *Time zone*). `bin/earth` passes the host's, and the site's pages the browser's; the shell opens apps without arguments, so there it starts at UTC | UTC |
| `--zone NAME` | the zone's name on the clock's face (`CST`, `America/Chicago`), while the zone is `--utc-offset`'s | none |
| `--clock-face` | the clock's face (the controls' *Clock face*, with the clock on): a window with the time in the zone, the date there, the zone, UTC, and the sun's height over the point under the camera | off |
| `--clouds`, `--no-clouds` | the cloud layers | on |
| `--weather S` | seconds a day of the clouds' weather takes; 0 holds it | 60 |
| `--tiers`, `--no-tiers` | level of detail: the relief tiers, finer tiles of the ground low over it, fetched from cvcpkg the first time the view wants them, where the host's network reaches `https://cvcpkg.org`: the ground's, the sea floor's or the see-through sea's, as `--sea` has it | on |
| `--live-clouds`, `--no-live-clouds` | today's clouds from NASA GIBS, where the host's network reaches `https://gibs.earthdata.nasa.gov` (and has `raster-paint`, after libcvc 4.0.21); else the packaged days | on |
| `--glow`, `--no-glow` | the atmosphere's glow | on |
| `--transparency P` | the water's transparency, percent (the controls' *Water transparency*): 0 is real sea water, opaque, as photographs of the earth show it, with only the shallowest shelves pale through it; as it rises the sea floor shows through deeper (light reaches 12 m at 0, about 136 m at 50, kilometres past 80); 100 takes the water away: the floor at its depth, coloured by it (teal shelves, blue slopes, the abyssal plains deep blue, the trenches violet) | 0 |
| `--sea S` | a shortcut for `--transparency`: `ocean` 0, `glass` 60, `floor` 100 | none |
| `--relief X` | how many times the shading exaggerates the land's relief (the sea floor's a third of it; 0 shades it flat). The ground's shape is true scale either way | 18 |
| `--grid`, `--no-grid` | lines of latitude and longitude: every 30° from afar, then 10, 5, 1 and 0.5 fading in as the camera comes closer, a pixel wide; the equator and the prime meridian stronger | off |
| `--grid-labels` | with the grid, the lines' degrees where they cross the middle of the view (the controls' *Coordinates*): the parallels' up the meridian there, the meridians' along the parallel, at a spacing of the grid's that puts about six lines across the ground in view. Those behind the limb, or near it, are hidden | off |
| `--moon`, `--no-moon` | the moon | on |
| `--moon-distance D` | the moon's distance as drawn: `true`, where it is (56 to 64 earth radii) at its real size, so it is seldom in view; or a number of earth radii, drawn that close and 1.8 times its size (`10` keeps it in view). Its shadow always comes from the real distances | `true` |
| `--sun DEG` | where the camera is: the angle at the earth from the sun round to it. 0 lights the whole face, 90 puts the terminator down the middle, 180 looks at the night side | 30 |
| `--size X` | the globe's size | 1 |
| `--framing F` | `center`; `right` or `left` (beside text, for a background); `close` (near the surface, a satellite's view); `sunrise` (from the night side, the sun coming up past the limb); `system` (back far enough to see the moon go round); `zoom` (low over a place, looking north across it); `moon` (the moon from the earth's side, as an eclipse of it is seen from the ground) | `center` |
| `--place LAT,LON` | `zoom`: the place, in degrees, south and west negative. It turns with the earth and the camera follows it. Without it, the point that faces the camera at the `--sun` angle, with the ground turning under it | the point facing the camera |
| `--altitude KM` | `zoom`: the camera's height over the place. The mouse wheel changes it after that | 1500 |
| `--from T1`, `--to T2` | a span of time to scrub through, `"YYYY-MM-DD HH:MM"` UTC: the clock runs from T1 to T2 at `--spin`'s rate and round again, and the controls' *Time* slider moves it. The controls' *Eclipses* list sets the span round an eclipse to come (below) | none |
| `--at F` | with `--from` and `--to`: how far along the span it starts, 0 to 1 | 0.5 |
| `--view V` | `window` or `main`: where a shell or host shows it as it opens (`main` asks for the main view, `request.main_view`) | `window` |

**Eclipses.** The controls' *Eclipses* list sets the scrubber to five hours round an eclipse,
centred on its greatest, and the view to see it in: the total solar eclipses of 2026-08-12,
2027-08-02 and 2028-07-22, the annular one of 2027-02-06, and the lunar eclipses of 2026-03-03,
2028-12-31, 2029-06-26 and 2029-12-20 (total) and 2028-07-06 (partial), seen in the `moon`
framing. Their times come from this component's own ephemeris (`tools/eclipses.py` finds them),
within a minute or so of the published ones, so each shadow is where the scene draws it:

```sh
bin/earth -- --from "2028-12-31 14:21" --to "2028-12-31 19:21" --framing moon --spin 600
python3 tools/eclipses.py 2027 2031      # the eclipses by this ephemeris, solar and lunar
```

**The zoom.** The mouse wheel's zoom is logarithmic over the ground: each notch takes a tenth off the
camera's height above the ellipsoid from 300 km up, and less toward the clouds, a quarter of that
(2.6%) from 10 km down, so the last hundred kilometres take about 110 notches, not 37. The drag
turns the view by less the lower the camera is, so the ground under the mouse keeps pace. The wheel
stops 2 km up, under the low clouds (2.5 km), and 300 earth radii out.

- **Where libcvc's camera takes its notch size from the document** (the capability
  `camera.zoom_step`, transfix/libcvc#2140, in the release after 4.0.24): the camera's own glide
  does the whole zoom, in every framing, and the earth sizes each notch to the height it is at,
  writing the camera's `settings.zoom_step` as the height changes. The camera scales its distance
  from the orbit's centre by it: the distance that puts the eye a notch lower over the one that
  puts it where it is, along the same line (`orbit-distance-for`). About the earth's middle that
  is (R + q h) / (R + h), q = 0.9 to the notch's share and R the ground's radius under the eye:
  2 km up, about 1 - 8e-6. About a place (the zoom framing) it is nearly q. The last notch above
  the floor lands on it; a notch in from the floor dips under it and is held back, the only time
  the earth writes the camera's distance.
- **On an older libcvc:** in the orbit framings each notch lands at once and the earth writes the
  height it asks for at once too. The zoom framing's wheel is the orbit camera's own, gliding: its
  distance is the height near enough, so its notches are a tenth of it at any height.

The controls' *Camera height* is that height: over the WGS 84 ellipsoid (sea level, not the hills
and mountains), on the line from the earth's centre to the eye, to a tenth of a km below 100 km and
in whole km above.

**The relief tiers.** Low over the ground the atlas's 20 km texels give way to finer tiles of
the ground, fetched as the view wants them (needs libcvc 4.0.22's `lod: { rungs }` ladders and
`cvcpkg://` scene files; a host without them draws the atlas alone):

| | The atlas alone (`--no-tiers`) | With the relief tiers |
|---|---|---|
| New Zealand, 1500 km up (tier 2 under the camera, tier 1 further off) | ![](img/earth-tiers-nz-1500-before.jpg) | ![](img/earth-tiers-nz-1500.jpg) |
| New Zealand's Southern Alps, 400 km up | ![](img/earth-tiers-nz-400-before.jpg) | ![](img/earth-tiers-nz-400.jpg) |
| The Himalaya, 400 km up (`--place 27.5,86.5`, 06:00 UTC) | ![](img/earth-tiers-himalaya-before.jpg) | ![](img/earth-tiers-himalaya.jpg) |

(These pictures are from before the WGS 84 ground; the tiles now lie on the ellipsoid.)

## Hosts

| Host | What it draws |
|---|---|
| `arigl` (a window), arigl-web | the scene, with its shaders (glint, night lights, clouds, glow) |
| `arigl --terminal` | the same scene, rendered offscreen and drawn behind the widgets: half-blocks, or a kitty or Sixel terminal's real pixels |
| `ari` (FTXUI, tvision): no GL | the globe pre-rendered from the same scene for each hour of a day (`components/earth/frames/`), the hour's frame shown: in its window, or, from `apps/earth/main.ari`, as the main window's picture. In a terminal shell, *Set as the main window's picture* asks to make it the shell's |
| a scene host that runs no document shaders | the day map with plain lighting; the clouds and glow are left out |

`requires:` names what it needs: `gl.scene` and `gl.scene.shaders` (both optional, so `ari`
loads it and shows the fallback), and `request.main_view` and `request.main_window` (optional;
granted by a shell or a host that wants to let it ask).

## How it is drawn

- **Two meshes** (`tools/make_sphere.py`). libcvc's `source: { sphere: }` has no texture
  coordinates, so every round thing is a mesh of its own:
  - **The WGS 84 ellipsoid** (`components/earth/globe.ply`, `--wgs84`, a point every 2°): the
    globe and the low clouds, which are its mesh scaled and so keep their height between its
    points; and `shell.ply`, every 3.75°, for the cirrus. Its points are at their geodetic
    latitudes (every map the earth wears is gridded by them), its normals the ellipsoid's. The
    scene's unit of length is its equatorial radius, 6378.137 km; the polar radius is 6356.752 km.
  - **A UV sphere** (`components/earth/sphere.ply`): the moon, the sun, the sky, the glow and the
    shadow's shell.
  - The meshes are as coarse as reads well: a browser without a GPU (headless Chromium's
    SwiftShader, which CI draws with) pays for every vertex.
- **The sun stands still.** It is the scene's one light, and a disc with a glare round it.
  - Each tick a program works out where the sun and the moon are for the moment shown: the sun by
    the Astronomical Almanac's low-precision formulas (about 0.01°), the moon by Meeus's
    *Astronomical Algorithms*, chapter 47 (the ELP-2000/82 series cut to its 60 largest terms in
    longitude, distance and latitude: about 10″; the tables are checked against his example 47.a
    by `tools/eclipses.py --check`). It is worked out again once the moment has moved 30 s.
  - It then tilts the earth's axis toward the sun by the declination and turns the earth so the
    sub-solar meridian faces it. Everything is written as node `matrix` keys, because the DSL
    has no `atan2` or `asin` yet.
  - `--sun` and `--framing` move the camera, not the sun.
  - Held still (`--no-turn`, or the clock), the earth keeps the frame it had as it stopped, and
    the sun goes round it instead: the light's direction, the sun's disc and glare, the moon, its
    shadow and the stars are each put where they are from the earth, so the daylight on the
    ground is the same as when it turns. The cameras' up is then the earth's axis (libcvc's orbit
    camera counts its angles about its `up`), so north stays up and a drag across turns the view
    along the parallels; nothing writes the camera each tick, so a drag is the mouse's alone.
    Turning again, each camera goes where it was over the ground, and the sun where it stands.
  - The clock puts the camera over the time zone's meridian, about the earth's axis, as it starts
    and as the zone or the framing changes. A document has no local time zone (the DSL's
    `time-now` is UTC), so the zone is an argument: `bin/earth` gives the host's (`date +%z`,
    `date +%Z`), and the site's earth pages the browser's (`getTimezoneOffset`, `Intl`).
- **The grid's coordinates** are scene labels (libcvc's `label:`), a pool of 16 in a group that
  turns with the ground, placed again as the middle of the view moves. A label is drawn over
  everything, so one whose point is behind the limb, or near it, is hidden.
- **The globe's texture is an atlas** (`components/earth/textures/earth_atlas.jpg`,
  `tools/make_textures.py`).
  - The day map fills its top half. Below it, at the same resolution, are the ocean mask (red),
    the city lights (green) and the elevation (blue: ETOPO's, below).
  - The material's `uv:` maps the mesh onto the day map, so a host that runs no shaders draws
    the plain globe.
  - The shader is a `shader: fragment:` splice after VTK's texture step. It reads the bottom
    half: it bump-maps the land, shades the sea by its depth, keeps the sun's glint to the water,
    and lights the night side's cities.
  - The splice uses only names both of VTK's polydata mappers have by then (the desktop's and
    WebGL2's low-memory one), which the tests check with `CVCGL_LOWMEM_MAPPER=force`.
- **The clouds** are two shells, about 2.5 km and 10 km above the ellipsoid (the cirrus the
  higher), drifting east over it; the high ground stands up through the low one.
  - **Their relief**: the density is taken as a height and bump-maps the cloud tops (its slope
    from the pixel's neighbours), so the thick of a cloud stands up, lit on its sunward side and
    shaded on the other. It fades close up, where the cover is the 2002 map's texels magnified.
  - The low one takes its texture from NASA's 2002 cloud map. It is thickened or thinned by five
    days of MODIS daily cloud fraction (from GIBS, smoothed to the weather's scale), cross-fading
    from day to day, with fractal noise that forms and breaks the clouds as it goes.
  - The high one is thin cirrus along the parallels.
  - Shaders get no clock, so an animation of the shells' colour carries the weather's time.
- **Today's clouds** take the low shell's place where the host's network reaches GIBS.
  - They are a third shell, wearing a raster the document paints (a live texture,
    `material: { texture: { stream } }`). They turn with the ground, so a cloud stays where it was
    seen, and the noise's detail forms and fades in place with the weather's clock.
  - A program `on_tick` spawns keeps it, so the tick never waits on the network. Each round it
    fetches GIBS's maps of MODIS (Aqua) cloud fraction for the last five days (UTC), with
    `http-get`: the two oldest once, since they are done, and the three newest every round, since
    a day's map fills in over the next two as its swaths are processed (the Pacific last: on
    2027-01-02 the day before yesterday's still lacked 44% of the Pacific and yesterday's 71%,
    where a done day lacks only the 9% between its swaths). It paints them oldest first with
    `raster-paint`, each over the one before, so every place shows the newest day that saw it,
    and the done days fill what the newest lack. It goes round again every three hours.
  - Terra's MODIS maps on GIBS end on 2026-12-02, so the maps are Aqua's.
  - `raster-paint` comes after libcvc 4.0.21. A host without it, with no network, with every
    fetch failing, or without the shaders (`ari`) draws the packaged days as before.
  - Its shader turns GIBS's colours back into the cover: the colour map is 101 colours in 16
    runs, decoded texel by texel (`texelFetch`) before any filtering. The gaps between swaths
    are filled from beside them, and the same noise gives the cover its thick and thin.
- **The moon** is the LRO colour map, bump-mapped from LOLA's heights, at its real size (1737.4
  km) and distance by default. Its near side faces the earth, and the same sun lights it, so it
  shows its phase.
  - **The earth's shadow on it** is worked out per point, as the moon's on the earth is: the share
    of the sun's disc the earth (2% larger for its air) hides from the point, at the moon's real
    distance, however near the moon is drawn. That is the penumbra's dimming, and in the umbra the
    dim copper of the sunsets round the earth's limb. The real distance rides the moon's colour
    (a paused animation, `moon_d`, seeked each tick), since a shader gets no uniforms.
- **The sun** is 350 units out, past the moon (so the moon can cover it), its disc its real size
  (0.2666° across the radius), with a glare round it. The stars are a sphere 400 units out.
- **Its shadow** is a shell round the earth.
  - Its matrix points at the moon, and its bound opacity carries the moon's real distance: the two
    inputs a shader can be given.
  - Each point darkens by the share of the sun's disc the moon hides from it. That gives the
    penumbra, and the umbra's dark spot in a total eclipse; at 2026-08-12 17:46 UTC it lies over
    Iceland.
- **The glow** is a sphere 6% larger, brightest just outside the limb.
- **The relief** is NOAA's ETOPO 2022 (60 arc-seconds), in the atlas's blue channel: the land's
  height and the sea floor's depth, signed and square-root companded so the plains and the shelves
  keep their detail.
  - **The ground is shaped by it**: the globe's vertex shader (a `shader: vertex:` splice after
    VTK's position step) raises each point to its land's height along the ellipsoid's normal, at
    true scale (Everest is 0.14% of the radius), with the sea's surface over the water. The mesh
    has a point every 2°, so the shape is the broad one; the detail is the bump map's (and nearer
    the ground, #7's tiers).
  - **The sea**, at the default transparency of 0, is opaque, as sea water is. Its colour is the
    day map's where the water is shallow enough for the floor to show from orbit, and from 30 m
    to 250 m it gives way to one deep navy: the day map is Blue Marble with its bathymetry shaded
    in, pale over plateaus kilometres down and near black over the trenches, which no photograph
    shows. The floor's relief shades it only over the shallowest shelves (light reaches about
    12 m). The sun's glint is a wind-roughened sea's (Cox and Munk's facets, 4 m/s of wind, with
    water's Fresnel reflectance): a broad, soft patch round the sun's mirror point. The sky shows
    in it at a slant (Fresnel).
  - **The sea floor** (`--transparency 100`) is the same globe a second time (`globe_floor`, shown
    in the first one's place): the same splices with `E_FLOOR` defined, so the vertex shader puts
    the floor at its depth and the fragment shader colours it by its depth, the water taken away.
  - **See-through water** (`--transparency` between) is the floor a third time (`globe_glass`,
    with `E_GLASS` too), its fragment shader laying the water over it: the water's surface is the
    ellipsoid's, and the floor shows through by exp(-depth / reach), where the reach is 12 m /
    (1 - t)^3.5 at transparency t; over it the sea's own colour, the glint and the sky. In the
    floor's own shader, it has the floor's own coastline (each relief tier's, too) and nothing to
    fight in depth. The transparency reaches its shader in the look's colour (the look animation's
    segments, in twentieths), as it reaches the relief tiers' tiles (below).
  - **The ground is a little further in depth** than its place (5e-4 of the clip range in its
    vertex shader), so the low clouds 2.5 km up win the depth test where its triangles stand
    steep to the view, near the limb and the poles.
  - **The look's parameters** ride the globe's colour, since a shader gets no uniforms of its own:
    a paused animation, `look`, sets its green to the relief shading's exaggeration over 40 and
    its blue to the grid on or off; the lighting uses the colour's red alone.
  - The fragment shader bump-maps the land, its relief exaggerated 18 times by default
    (`--relief`), so it shows from orbit. Its slope is taken from
    four taps a texel apart, not from screen derivatives, so a close view is smooth rather than
    faceted texel by texel.
  - The water stays flat for the glint. The sea is lighter over the shelves and darker over the
    deep, and its floor's slopes show through it, most where it is shallow.
- **The relief tiers** give the zoom its detail: a quadtree of tiles just over the globe, turning
  with it (the `tiers` node), each tier a cvcpkg data package cut by `tools/make_tiles.py`:

  | Tier | Package | Tiles | A tile | A texel | Relief | Size |
  |---|---|---|---|---|---|---|
  | 1 | `earth-relief-l1` | 32 | 45 degrees | 4.9 km | ETOPO 2022, 60 arc-seconds | 7.3 MB |
  | 2 | `earth-relief-l2` | 128 | 22.5 degrees | 2.5 km | the same | 18.9 MB |
  | 3 | `earth-relief-l3` | 512 | 11.25 degrees | 1.2 km | ETOPO 2022, 30 arc-seconds | 47.7 MB |

  - Each tile is laid out as the atlas is (the day map over the surface data, with a few texels
    of margin) and drawn with the globe's own shaders (`E_TILE`), on a patch of the globe shipped
    beside it. The patch is a cap of a sphere; the vertex shader puts it on the WGS 84 ellipsoid
    at its points' geodetic latitudes, raises it by its own heights at true scale, and lifts it
    640 to 800 m more (a finer tier higher; more than its facets sag), so the globe beneath,
    whose heights are the atlas's smoothed ones, does not stand up through its valleys.
  - Each tier 1 tile is a ladder (libcvc's `lod: { rungs }`): far off it draws nothing and the
    atlas shows; nearer, the tile; nearer still, its four quarters (tier 2), each a ladder of its
    own quarters (tier 3) and itself. The rungs' errors are the tiles' texel sizes, so a tile
    gives way to its quarters once its texels would cover more than a couple of pixels.
  - A rung's tiles are made the first time the view wants them, once their package is in (the
    `cvcpkg://cy-pca/earth-relief-l<N>@<version>/...` files of its nodes); the coarser rung
    draws meanwhile. Far off, as every framing but `close` and `zoom` is, nothing is fetched.
  - The tiers are on by default where the host's network reaches cvcpkg.org (`bin/earth` and the
    web page allow it). There are three sets of ladders, one for each of the sea's three ways (by
    the transparency: 0, between, 100): `tiers` (the ocean's tiles), `tiers_floor` (the sea floor's,
    `E_FLOOR`) and `tiers_glass` (the floor under see-through water, `E_GLASS`), written by
    `tools/make_tiles.py nodes [--suffix _floor|_glass]`;
    the one for the sea shown has a count of 1, the others 0. Without the network or with
    `--no-tiers` every count is 0, so nothing is fetched and the atlas draws.
  - The tiles wear the globe's look: the relief shading's exaggeration, the grid and the water's
    transparency, as the controls set them.
    - The `look` animation has tracks for the tiles' node ids (`t`, and `q0` to `q3`), with the
      see-through globe's keys, which the ocean's and the floor's tiles read as the globe does.
    - libcvc applies a paused animation only when its time changes, and a tile LOD makes later
      starts in its prototype's colour. So while the tiers are on, `earth-low` puts the look a hair
      (1e-7 s) on or back every sixth tick (`fx.look_nudge`), and a new tile takes it within six
      ticks.
    - A tile's texture coordinates are its picture's, so the grid takes its latitude and longitude
      from its points' directions, as its patch is laid. Its lines fall within a pixel of the globe's.
  - The day map in the tiles is NASA's 5400-texel one enlarged: the finer tiers' detail is the
    relief's.
- **The zoom** puts the orbit camera's centre on the place and works out its angles from the
  place's up and north every tick, with a small polynomial `atan2` (the DSL has none yet). Low over
  the ground the camera's clipping range is set rather than fitted, since the fitted one, sized to
  the sky, would cut the ground away. The cloud layers thin out there, the 2002 map being too
  coarse to look at from so close.
  - Nearer the ground the relief tiers (above) take the atlas's place.

## Offline, and fresher clouds

Everything the earth draws ships with it: the textures in this repository and its cvcpkg
package, and their sources in the `nasa-earth-imagery` and `noaa-etopo-2022` packages. Where the
host's network reaches NASA GIBS (`bin/earth`, `bin/earth.cmd` and the web page allow
`https://gibs.earthdata.nasa.gov` and `https://cvcpkg.org`, and no other origin), today's clouds
come over the packaged days once they are in, and the relief tiers come from cvcpkg.org when a
close view first wants them (and stay in the host's data cache). A native host with no network draws the last cloud maps packaged, and one
that loses it keeps the maps it has painted until it reaches GIBS again; `bin/earth --offline`
asks for no network at all.

The packaged days are refreshed by `tools/refresh-clouds.py` (below, *Refreshing the packaged
clouds*), which `.github/workflows/refresh-clouds.yml` runs every week.

## Refreshing the packaged clouds

```sh
python3 tools/refresh-clouds.py --cvcpkg ~/src/cvcpkg --arigl ~/deps/bin/arigl [--pr]
```

1. It finds the newest five whole days of MODIS (Aqua) cloud fraction on GIBS: each day's map
   must have data over 90% of the globe, as a finished day's does. A recipe that still has
   Terra's days is moved to Aqua's, since Terra's maps end on 2026-12-02.
2. It downloads those days. The rest of what `clouds.jpg` is made from, the 2002 clouds and
   GIBS's colour map, comes from the `nasa-earth-imagery` recipe's URLs, or from `--sources DIR`
   where it holds them; each is checked against the recipe's sha256.
3. It remakes `components/earth/textures/clouds.jpg` (`tools/make_textures.py --only clouds`,
   which needs no ETOPO) and the terminal frames (`tools/render-frames.sh`, which needs a
   display).
4. It writes the five days and their sha256s into `components/earth/NOTICE.md`.
5. In the cvcpkg checkout it bumps the `nasa-earth-imagery` recipe: the version is the day of
   the run, with the new days and sums in `build.sh`.
6. With `--pr` it commits each change on a branch and opens a pull request in
   cy-pca/ariadne-components and in cy-pca/cvcpkg. The cvcpkg branch starts from `main` once
   the recipe is there, else from the recipe's own branch. It never publishes a package:
   publishing is a separate step for the owner.

The workflow runs it on Mondays (and by hand: *Run workflow*). Opening the pull requests needs
the `CLOUDS_REFRESH_TOKEN` secret: a fine-grained token with contents and pull-request write on
both repositories, since a pull request opened with the workflow's own token runs no checks.
Without the secret the workflow runs the refresh anyway and keeps its outputs as an artifact.

## Assets

NASA imagery (Blue Marble Next Generation, The Blue Marble 2002 clouds, Black Marble 2016, MODIS
daily cloud fraction from GIBS, today's at run time, the CGI Moon Kit) and NOAA NCEI's ETOPO 2022
relief, credited in [`components/earth/NOTICE.md`](../components/earth/NOTICE.md) with each source
file's URL and checksum.

- `tools/make_textures.py` remakes the textures from those files: the `nasa-earth-imagery`
  cvcpkg package's `share/nasa-earth-imagery`, and `noaa-etopo-2022`'s `share/noaa-etopo-2022`,
  given as `--etopo`.
- `tools/make_tiles.py` cuts the relief tiers' tiles (`tiles --level N SRC ETOPO OUT`, from the
  same NASA images and ETOPO's 60 arc-second grid for tiers 1 and 2, its 30 arc-second one,
  `noaa-etopo-2022-30s`, for tier 3; under a minute, a minute and two and a half minutes, about
  1.1 GB of memory, the GeoTIFF read a window at a time) and writes the tier 1 ladders into
  `components/earth_view.ari` (`nodes`). The `earth-relief-l1`, `-l2` and `-l3` cvcpkg packages
  (recipes in cy-pca/graphics-assets, published under cy-pca) hold the tiles; the component names
  them by `cvcpkg://` at a pinned version, and the host fetches them at run time.
- `tools/make_sphere.py` makes the sphere mesh, and `tools/render-frames.sh` the terminal frames
  from the scene.
- `tools/make_icons.py` draws the app's icon (`components/earth/icons/earth-<size>.png`, 16 to
  256 px) from the atlas and the clouds: the globe over the Atlantic, its sea as the globe draws
  it, on a transparent background. The component's and the app's `meta.icons` name them, so a
  shell draws it beside the app's name (*Apps > Earth*, the launcher).
- The old page's own textures had no licence and are not used.
