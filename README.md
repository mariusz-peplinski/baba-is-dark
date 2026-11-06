# Baba Is Dark

Ciemny schemat kolorów terminala w klimacie palety z gry [Baba Is You](https://lospec.com/palette-list/baba-is-you-default-color):
bardzo ciemne, niemal neutralne tło, umiarkowany kontrast tekstu (ok. 8.5:1) i akcenty nasycone, ale przełamane:
czerwień idzie w róż, zieleń lekko w żółć, niebieski to woda z gry, kursor to flaga.

Dwa warianty tła, akcenty w obu identyczne:

- **Warm** (domyślny): tło `#161512`, ledwie wyczuwalnie ciepłe.
- **Cool**: tło `#11151a`, niebiesko-szare jak plansze w grze.

Podgląd: `preview/baba-is-dark.html` (otwórz w przeglądarce).

## Paleta

| Rola | Warm | Cool |
|---|---|---|
| tło | `#161512` | `#11151a` |
| tekst | `#b3b1ae` | `#aeb1b5` |
| kursor | `#e7d587` | wspólny |
| zaznaczenie | `#432a36` | `#213549` |
| podział paneli / pasek | `#45423e` | `#3d434a` |
| 0 black | `#302d2a` | `#292e35` |
| 1 red | `#e06479` | wspólny |
| 2 green | `#8db456` | wspólny |
| 3 yellow | `#e0b85c` | wspólny |
| 4 blue | `#599fd8` | wspólny |
| 5 magenta | `#d387c2` | wspólny |
| 6 cyan | `#6cc7d7` | wspólny |
| 7 white | `#adaaa7` | `#a8abaf` |
| 8 bright black | `#6e6b67` | `#666c74` |
| 9 bright red | `#f97389` | wspólny |
| 10 bright green | `#9dc861` | wspólny |
| 11 bright yellow | `#f7cb65` | wspólny |
| 12 bright blue | `#65b2f1` | wspólny |
| 13 bright magenta | `#ea97d8` | wspólny |
| 14 bright cyan | `#74ddee` | wspólny |
| 15 bright white | `#e0ddda` | `#dbdee3` |
| 16 orange | `#e5974c` | wspólny |
| 17 pink | `#ea9bc7` | wspólny |

## Instalacja

### WezTerm

Skopiuj `wezterm/*.toml` do `~/.config/wezterm/colors/` i w `.wezterm.lua`:

```lua
config.color_scheme_dirs = { wezterm.home_dir .. '/.config/wezterm/colors' }
config.color_scheme = 'Baba Is Dark (Warm)'   -- albo 'Baba Is Dark (Cool)'
```

### iTerm2

Settings → Profiles → Colors → Color Presets… → Import…, wskaż plik z `iterm2/`, potem wybierz preset z tej samej listy.
Żeby kolor kursora był z palety, w Colors odznacz "Smart box cursor color" (o ile jest włączone).

### Starship

Blok `[palettes.baba_warm]` (albo `baba_cool`) z `starship/baba-palette.toml` wklej do `starship.toml` i ustaw `palette = 'baba_warm'`.
Paleta zakłada, że `color_fg0` to ciemny tekst na pastelowych segmentach, a `color_fg1` to jasny tekst na szarych segmentach
(czas, pixi), więc w formacie tych dwóch segmentów trzeba użyć `color_fg1` zamiast `color_fg0`.

### Claude Code

Skopiuj `claude-code/*.json` do `~/.claude/themes/` i w `~/.claude/settings.json` ustaw:

```json
"theme": "custom:baba-is-dark-warm"
```

(albo `custom:baba-is-dark-cool`), potem uruchom Claude Code ponownie albo wybierz motyw w `/theme`.
Motyw nadpisuje wbudowany `dark`: akcent Claude (spinner i jego błysk) jest niebieski, Clawd biały, wiadomości użytkownika
mają różowe tło, tekst, szarości i zaznaczenie są z wariantu, a tła diffów i bloków to ciemne odcienie akcentów policzone w OKLCH.

## Generowanie

```
python generator.py
```

Kolory liczone są w OKLCH z parametrów w słownikach `ACCENTS` (wspólne akcenty) i `VARIANTS` (tło, temperatura, zaznaczenie)
oraz jasności w funkcji `build()`. Skrypt zapisuje wszystkie pliki w repo, drukuje tabelę kontrastów WCAG
i, jeśli istnieją `~/.config/wezterm/colors/` albo `~/.claude/themes/`, kopiuje tam TOML-e i motywy Claude Code.
