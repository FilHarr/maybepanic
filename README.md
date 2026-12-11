# Maybe Panic

A Kodi 21+ repository for **Una** (`script.una`), a Kodi client for Plex Media Server reworked from
[PlexMod for Kodi](https://github.com/pannal/plex-for-kodi) that installs alongside the stock add-on, together with its
skins - and for **Plex Uno** (`script.plexmod-uno`), the earlier name of the same add-on, and its skins:

| Add-on | For |
| --- | --- |
| `script.una` (Una) | everything |
| `skin.una` (Una) | most devices |
| `skin.una.ce` (Una CoreELEC) | CoreELEC |
| `skin.una.cpm` (Una CE Custom Builds) | CoreELEC custom builds (U3k, avdvplus, p3i, CPM) |
| `script.plexmod-uno` (Plex Uno) | everything |
| `skin.plextuary-uno` (Plextuary Uno) | most devices |
| `skin.plextuaryce-uno` (Plextuary CoreELEC Uno) | CoreELEC |
| `skin.plextuarycpm-uno` (Plextuary CE Custom Builds Uno) | CoreELEC custom builds (U3k, avdvplus, p3i, CPM) |

The skins are pannal's Plextuary builds from [Don't Panic](https://github.com/pannal/dontpanickodi), plus `font8`,
the Inter 4 fonts and a wrapping notification layout. The Una skins are the same skins under Una's names; Una accepts
Plex Uno's skins too, so moving from Plex Uno needs no new skin.

As in Don't Panic, each Kodi version gets its own feed, and the repository add-on picks the right one:

| Kodi | Feed | Skins |
| --- | --- | --- |
| 21 (Omega) | `zips/` | the Una skins, 21.x; Plex Uno's, 0.1.x |
| 22 (Piers) | `piers/zips/` | `skin.una` and `skin.plextuary-uno` 22.x: Kodi 22's Estuary with Plextuary's changes merged in |

The CoreELEC skins join the Kodi 22 feed once CoreELEC has Kodi 22 builds.

## Installing

The same steps, for people installing it, are at [una.daftegg.uk](https://una.daftegg.uk).

First the repository:

1. *Settings → System → Add-ons*: turn on *Unknown sources*
2. *Settings → File manager → Add source*: select *&lt;None&gt;* (not *Browse*), enter `https://una.daftegg.uk`, OK, name
   it *una*, OK
3. *Settings → Add-ons → Install from zip file*: scroll down to *una*, open it and choose the `repository.maybepanic` zip

Then Una:

4. *Settings → Add-ons → Install from repository → Maybe Panic → Video add-ons → Una → Install*
5. Open Una. It offers the Una skin for the device: *Install and switch*, then *Yes* to keep the change
6. Sign in to Plex with the QR code or the code on screen

Or download the repository zip from [una.daftegg.uk](https://una.daftegg.uk) and install it from a local folder in step
3. Una and its skins then update from the repository.

The first time it runs, Una takes the settings and sign-in of Plex Uno where that's been run on the device, or else
PM4K's settings without its sign-in. With Plex Uno, the repository is already there: start at step 4.

## Publishing

```
python build.py --una <path to the script.una checkout>
git add -A && git commit && git push
```

`build.py` zips `addons/*` and Una's committed `HEAD` into `zips/` and `piers/addons/*` into `piers/zips/`,
rewrites each feed's `addons.xml` and its `.md5`, and puts the newest repository zip and the landing page linking it at
the root, which GitHub Pages serves as pm4k.daftegg.uk (see `CNAME`); una.daftegg.uk redirects there. The landing page's
source is `site/index.html`: edit that, not the `index.html` built from it.
A version that's already published is never rebuilt, so bump an add-on's version in its `addon.xml` before publishing
a change to it. Older versions stay listed (Kodi can roll back to them) until their zips are deleted.

`addons/` holds the sources of the Kodi 21 skins and the repository add-on, `piers/addons/` those of the Kodi 22 skins.
Una, Plex Uno and the repository add-on are the same in both feeds: `build.py` copies their zips from `zips/` into
`piers/zips/`. Una's source lives in its own repository. Plex Uno's last version is 0.4.4; its zips stay, so its users
keep what they have.
