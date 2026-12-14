[app]

title = PHMPP SYSTEM
package.name = phmppsystem
package.domain = org.phmpp

source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,json,txt

version = 8.1.1

requirements = python3,kivy

orientation = portrait
fullscreen = 0

android.permissions =

android.accept_sdk_license = True
android.skip_update = false
android.sdk_path = /usr/local/lib/android/sdk
android.api = 35
android.accept_sdk_license = True
android.skip_update = True
[buildozer]

log_level = 2
warn_on_root = 1
