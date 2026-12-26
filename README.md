# GRIDLOCK '02

New York City, fall 2002. Skate through Hell’s Kitchen, take a cab through Midtown, or cross the bridge into New Jersey. There are twelve jobs to play through and a whole city to explore between them.

<p align="center">
  <a href="hells-kitchen.jpg"><img src="hells-kitchen.jpg" width="49%" alt="Skating toward a block party in Hell’s Kitchen"></a>
  <a href="midtown.jpg"><img src="midtown.jpg" width="49%" alt="Driving a yellow cab through Midtown at dusk"></a>
</p>

This is the game from Bijan Bowen’s Claude Opus 5.6 test. The entire game lives in [`gridlock.cpp`](gridlock.cpp). It generates the streets, vehicles, people, sound effects and music at startup.

## Run it on Android

The game ships as a native ARM64 Android app. It needs no extra assets: the
native code is all in `gridlock.cpp`, built into `libgridlock.so` by the
`android/` Gradle project (NDK + CMake + OpenGL ES 3.0 + AAudio, touch input
and on-screen controls).

Prebuilt APK (automatic CI build): see the rolling release
[android-latest](https://github.com/FreedoomForm/gridlock-02/releases/tag/android-latest)
— download `gridlock-02-android.apk`, then open it on a phone or tablet
(Android 8.0+, landscape) and install it.

Build it locally (macOS/Linux):

```sh
cd android
gradle assembleDebug
# APK: app/build/outputs/apk/debug/app-debug.apk
```

## Run it on macOS

You’ll need Apple’s Command Line Tools. If you don’t have them, run `xcode-select --install` in Terminal first.

Choose **Code → Download ZIP**, unzip the folder, then open Terminal in the folder containing `gridlock.cpp` and run

```sh
clang++ -std=c++17 -O2 gridlock.cpp -o gridlock \
  -framework Cocoa -framework OpenGL -framework CoreText \
  -framework CoreGraphics -framework AudioToolbox
./gridlock
```

The game uses macOS frameworks and needs no extra assets or libraries.

## First ride

Tap **BOARD** to grab your skateboard, push with **STICK**, and **JUMP** to ollie. Land a trick or wreck a car, then tap **REPLAY** to watch the replay.

| Pill | Action |
| --- | --- |
| STICK | Move or steer |
| JUMP | Jump, ollie, hop or use the handbrake |
| RIDE | Get in or out of a vehicle |
| BOARD | Get on or off the skateboard |
| ACT | Talk, buy something or answer the phone |
| SPRINT | Sprint, manual or wheelie |
| MAP | Open the city map |
| REPLAY | Replay the last trick, stunt or crash |
| II | Pause |
| CAM | Change the camera |
| MUTE | Music on / off |

The game is touch-first. The full set of pills lives at the foot and edge of
the screen, and a mode-specific guide — **STICK / JUMP / RIDE / BOARD / FIRE** on foot, **MANUAL / ACT / BOARD / JUMP** on the board, gas and brakes in the cab — is picked automatically. On a Mac, a keyboard and mouse still work as a fallback (`WASD` or arrow keys to move, mouse to look, the same pills on screen); the build you download on Android runs the on-screen controls instead.

Progress is saved in `~/Library/Application Support/GRIDLOCK 02/save.txt`.
