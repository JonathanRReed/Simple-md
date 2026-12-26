R=/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister
for a in tiny copy; do [ -d "$PWD/$a/SimpleMD.app" ] && $R -u "$PWD/$a/SimpleMD.app" 2>/dev/null; done
I=com.jonathanrreed.simplemd-compare
defaults delete "$I" 2>/dev/null; sleep 1
for f in "$HOME/Library/Preferences/$I.plist" "$HOME/Library/Caches/$I" "$HOME/Library/HTTPStorages/$I" "$HOME/Library/HTTPStorages/$I.binarycookies" "$HOME/Library/Saved Application State/$I.savedState"; do [ -e "$f" ] && { echo "trace $f"; ls -la "$f" | head -5; rm -r "$f"; }; done
sleep 1; python3 state.py now.json >/dev/null; python3 diff.py before.json now.json
