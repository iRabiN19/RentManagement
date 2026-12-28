# Rent mobile app (Android)

Flet 1.2 Android app. Phase 7 foundation: welcome + diagnostics screens.

## Run on PC
```
cd apps/mobile
flet run
```

## Build APK
```
cd apps/mobile
python ../../scripts/prepare_mobile.py   # stages rentcore
flet build apk
```
Output: `build/apk/app-release.apk`.

## Install on phone
Copy `build/apk/app-release.apk` to the phone and tap it, or use `adb install -r build/apk/app-release.apk`.

## Device checks
Open the app, press "Run device checks", read the six cards. Record results.