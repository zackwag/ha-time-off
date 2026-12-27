# Changelog

## [2.1.0](https://github.com/zackwag/ha-time-off/compare/v2.0.1...v2.1.0) (2026-12-27)


### Features

* ask for the duration and copy the area when adding a device ([#28](https://github.com/zackwag/ha-time-off/issues/28)) ([29705f8](https://github.com/zackwag/ha-time-off/commit/29705f86d883246906bb18e72515c31b4c12f59d))


### Bug Fixes

* fire the timer expired trigger for devices from other integrations ([#29](https://github.com/zackwag/ha-time-off/issues/29)) ([2d98696](https://github.com/zackwag/ha-time-off/commit/2d98696af4fc77c2599a8834d74cc680b3d51ab9))

## [2.0.1](https://github.com/zackwag/ha-time-off/compare/v2.0.0...v2.0.1) (2026-12-27)


### Bug Fixes

* keep settings when a managed entity is renamed ([#24](https://github.com/zackwag/ha-time-off/issues/24)) ([6ac02c4](https://github.com/zackwag/ha-time-off/commit/6ac02c428874136725a02542ad211c8bfadc8f51))
* show Time Off entries as devices, not services ([#26](https://github.com/zackwag/ha-time-off/issues/26)) ([3c72dc1](https://github.com/zackwag/ha-time-off/commit/3c72dc16b0f86ffcf91a562428f156afc7c1bc03))
* use the current default after a run ends during downtime ([#25](https://github.com/zackwag/ha-time-off/issues/25)) ([9846c62](https://github.com/zackwag/ha-time-off/commit/9846c62e76547d97f5748daa6c49f509c5678624))

## [2.0.0](https://github.com/zackwag/ha-time-off/compare/v1.2.3...v2.0.0) (2026-12-27)


### ⚠ BREAKING CHANGES

* `sensor.*_off_after` is removed. Use `sensor.*_time_remaining` for the minutes left on the running countdown.

### Features

* replace Off After sensor with Time Remaining ([c7d9271](https://github.com/zackwag/ha-time-off/commit/c7d9271a46c1094bd3ba2b5780c9394a3177d08f))

## [1.2.3](https://github.com/zackwag/ha-time-off/compare/v1.2.2...v1.2.3) (2026-12-27)


### Bug Fixes

* include platform in device triggers ([#19](https://github.com/zackwag/ha-time-off/issues/19)) ([ae62f33](https://github.com/zackwag/ha-time-off/commit/ae62f33f15c991743e9288f5fb0fd359bd3ee422))

## [1.2.2](https://github.com/zackwag/ha-time-off/compare/v1.2.1...v1.2.2) (2026-12-27)


### Bug Fixes

* add English translations so entities get their names ([#16](https://github.com/zackwag/ha-time-off/issues/16)) ([b093ed2](https://github.com/zackwag/ha-time-off/commit/b093ed26f1bcc949f1fa71baab34983d2400a756))

## [1.2.1](https://github.com/zackwag/ha-time-off/compare/v1.2.0...v1.2.1) (2026-10-22)


### Bug Fixes

* configure release-please to bump manifest.json version ([#10](https://github.com/zackwag/ha-time-off/issues/10)) ([37a1e8a](https://github.com/zackwag/ha-time-off/commit/37a1e8a14a21243044baff51150a5b3598b3dbd3))

## [1.2.0](https://github.com/zackwag/ha-time-off/compare/v1.1.1...v1.2.0) (2026-10-22)


### Features

* add brand images for integration icon ([#7](https://github.com/zackwag/ha-time-off/issues/7)) ([f65333b](https://github.com/zackwag/ha-time-off/commit/f65333bc03ff8e509a31093f04e9009bd93f54c4))


### Code Refactoring

* use homeassistant.turn_off for all domains except vacuum ([#4](https://github.com/zackwag/ha-time-off/issues/4)) ([5b11cac](https://github.com/zackwag/ha-time-off/commit/5b11cacb770e05aa180c5a55e7439be86e3f609d))

## [1.1.1](https://github.com/zackwag/ha-time-off/compare/v1.1.0...v1.1.1) (2026-10-22)


### Bug Fixes

* remove unused context param and fix inconsistent time util ([#1](https://github.com/zackwag/ha-time-off/issues/1)) ([cf18598](https://github.com/zackwag/ha-time-off/commit/cf18598634c8218735cb7a4c70a51a60e4c696a6))

## [1.1.0](https://github.com/zackwag/ha-time-off/compare/v1.0.0...v1.1.0) (2026-10-22)


### Features

* initial commit of Time Off integration ([95c33e4](https://github.com/zackwag/ha-time-off/commit/95c33e4a325fb5a56ef5c023319df71ac401f545))


### Code Refactoring

* dict lookup for turn-off services, extract binary sensor closures to methods ([#2](https://github.com/zackwag/ha-time-off/issues/2)) ([dedbef2](https://github.com/zackwag/ha-time-off/commit/dedbef23d8ae557998f3c41486b1111e5fa9fdc1))

## 1.0.0

### Features

- Auto-off timers for Home Assistant devices (lights, fans, switches, covers, climate, media players, and more)
- Configurable default duration per device (0-1440 minutes)
- Trigger Only mode: fire an event on expiry without turning the device off
- Timer Active binary sensor with expiry timestamp and remaining time attributes
- Off After diagnostic sensor showing the active countdown duration
- Services: `start_timer`, `stop_timer`, `set_off_after`
- Device trigger for automations: "When timer expires"
- Timer persistence and recovery across HA restarts
- Automatic entity rename tracking
