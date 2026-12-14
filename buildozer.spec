[app]

title = PHMPP SYSTEM
package.name = phmppsystem
package.domain = org.phmpp

source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,json,txt

version = 8.1.1

requirements = python3,kivy
p4a.branch = develop

orientation = portrait
fullscreen = 0

android.permissions =

android.sdk_path = /home/runner/.buildozer/android/platform/android-sdk
android.api = 35
android.accept_sdk_license = True
android.skip_update = False 
[buildozer]

log_level = 2
warn_on_root = 1 
