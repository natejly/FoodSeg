Run A (oracle name + GT masks), MF3D e2e. Medians of the signed bias (%) and median / mean APE (%).

### orbit, non-bowl

| config | volume | n mesh / sheet | bias vs mesh | APE vs mesh | bias vs sheet | APE vs sheet |
|---|---|---|---|---|---|---|
| baseline | envelope (plane closing) | 125 / 290 | +23.7 | 23.7 / 32.1 | +25.9 | 26.2 / 43.5 |
| baseline | solid est (env / ratio) | 125 / 290 | +11.4 | 14.8 / 21.1 | +14.5 | 16.0 / 31.7 |
| plane_fix | envelope (plane closing) | 125 / 290 | +21.3 | 21.3 / 29.9 | +23.4 | 23.5 / 41.2 |
| plane_fix | solid est (env / ratio) | 125 / 290 | +9.8 | 12.7 / 19.1 | +12.6 | 15.4 / 29.8 |
| plane_fix+carve | envelope (plane closing) | 125 / 290 | +21.3 | 21.3 / 29.9 | +23.4 | 23.5 / 41.2 |
| plane_fix+carve | solid est of carved | 125 / 290 | -5.0 | 7.1 / 9.3 | -3.5 | 7.5 / 15.2 |
| plane_fix+carve | carved = volume_ml | 125 / 290 | -0.3 | 3.2 / 7.8 | +1.3 | 3.7 / 15.1 |

| config | n | mass_pipe bias | mass_pipe APE | kcal APE (oracle name) | kcal APE (true density x vol_env) |
|---|---|---|---|---|---|
| baseline | 290 | +21.1 | 32.5 / 60.8 | 34.0 / 67.8 | 28.8 / 46.9 |
| plane_fix | 290 | +17.1 | 30.5 / 56.1 | 31.9 / 63.1 | 26.4 / 44.8 |
| plane_fix+carve | 290 | +0.9 | 25.9 / 37.8 | 27.1 / 42.6 | 26.4 / 44.8 |

### top1, non-bowl

| config | volume | n mesh / sheet | bias vs mesh | APE vs mesh | bias vs sheet | APE vs sheet |
|---|---|---|---|---|---|---|
| baseline | envelope (plane closing) | 125 / 290 | +26.8 | 26.8 / 39.0 | +30.4 | 30.7 / 50.6 |
| baseline | solid est (env / ratio) | 125 / 290 | +13.8 | 15.7 / 27.6 | +16.3 | 18.2 / 38.0 |
| plane_fix | envelope (plane closing) | 125 / 290 | +25.9 | 25.9 / 38.7 | +30.3 | 30.5 / 50.2 |
| plane_fix | solid est (env / ratio) | 125 / 290 | +14.8 | 15.0 / 26.9 | +15.8 | 17.2 / 37.5 |
| plane_fix+carve | envelope (plane closing) | 125 / 290 | +25.9 | 25.9 / 38.7 | +30.3 | 30.5 / 50.2 |
| plane_fix+carve | solid est of carved | 125 / 290 | +25.2 | 25.2 / 36.7 | +27.2 | 28.6 / 47.8 |
| plane_fix+carve | carved = volume_ml | 125 / 290 | +35.5 | 35.5 / 47.2 | +39.1 | 39.1 / 59.8 |

| config | n | mass_pipe bias | mass_pipe APE | kcal APE (oracle name) | kcal APE (true density x vol_env) |
|---|---|---|---|---|---|
| baseline | 290 | +27.4 | 35.7 / 68.0 | 39.6 / 75.5 | 34.1 / 54.3 |
| plane_fix | 290 | +24.5 | 34.6 / 64.1 | 37.4 / 71.5 | 33.4 / 53.9 |
| plane_fix+carve | 290 | +38.6 | 43.0 / 73.5 | 45.0 / 81.5 | 33.4 / 53.9 |

### orbit, all 299

| config | volume | n mesh / sheet | bias vs mesh | APE vs mesh | bias vs sheet | APE vs sheet |
|---|---|---|---|---|---|---|
| baseline | envelope (plane closing) | 126 / 299 | +23.9 | 23.9 / 32.0 | +26.4 | 27.2 / 44.4 |
| baseline | solid est (env / ratio) | 126 / 299 | +11.3 | 14.5 / 21.0 | +14.8 | 16.2 / 32.2 |
| plane_fix | envelope (plane closing) | 126 / 299 | +21.4 | 21.4 / 29.8 | +23.7 | 24.3 / 42.2 |
| plane_fix | solid est (env / ratio) | 126 / 299 | +9.8 | 12.5 / 19.0 | +13.2 | 15.6 / 30.3 |
| plane_fix+carve | envelope (plane closing) | 126 / 299 | +21.4 | 21.4 / 29.8 | +23.7 | 24.3 / 42.2 |
| plane_fix+carve | solid est of carved | 126 / 299 | -5.2 | 7.1 / 9.4 | -3.5 | 7.4 / 15.0 |
| plane_fix+carve | carved = volume_ml | 126 / 299 | -0.4 | 3.2 / 7.7 | +1.3 | 3.7 / 15.1 |

| config | n | mass_pipe bias | mass_pipe APE | kcal APE (oracle name) | kcal APE (true density x vol_env) |
|---|---|---|---|---|---|
| baseline | 299 | +21.4 | 34.6 / 61.6 | 35.1 / 68.4 | 29.5 / 47.7 |
| plane_fix | 299 | +18.5 | 32.4 / 56.9 | 33.2 / 63.7 | 27.1 / 45.6 |
| plane_fix+carve | 299 | +2.2 | 25.5 / 37.2 | 26.7 / 41.9 | 27.1 / 45.6 |

### top1, all 299

| config | volume | n mesh / sheet | bias vs mesh | APE vs mesh | bias vs sheet | APE vs sheet |
|---|---|---|---|---|---|---|
| baseline | envelope (plane closing) | 126 / 299 | +27.2 | 27.2 / 39.0 | +31.3 | 31.3 / 51.6 |
| baseline | solid est (env / ratio) | 126 / 299 | +14.2 | 15.8 / 27.5 | +16.9 | 18.7 / 38.5 |
| plane_fix | envelope (plane closing) | 126 / 299 | +26.0 | 26.0 / 38.7 | +31.1 | 31.2 / 51.2 |
| plane_fix | solid est (env / ratio) | 126 / 299 | +14.9 | 15.1 / 26.8 | +16.8 | 17.4 / 38.1 |
| plane_fix+carve | envelope (plane closing) | 126 / 299 | +26.0 | 26.0 / 38.7 | +31.1 | 31.2 / 51.2 |
| plane_fix+carve | solid est of carved | 126 / 299 | +25.0 | 25.0 / 36.6 | +27.6 | 30.2 / 48.3 |
| plane_fix+carve | carved = volume_ml | 126 / 299 | +35.9 | 35.9 / 47.2 | +41.0 | 41.0 / 60.8 |

| config | n | mass_pipe bias | mass_pipe APE | kcal APE (oracle name) | kcal APE (true density x vol_env) |
|---|---|---|---|---|---|
| baseline | 299 | +29.5 | 38.7 / 68.9 | 40.6 / 76.1 | 35.0 / 55.3 |
| plane_fix | 299 | +27.9 | 35.7 / 65.1 | 39.3 / 72.2 | 34.7 / 54.8 |
| plane_fix+carve | 299 | +39.9 | 44.4 / 74.4 | 47.7 / 82.2 | 34.7 / 54.8 |

