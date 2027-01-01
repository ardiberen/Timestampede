# Microsoft Store (MSIX) build

The GitHub zip release is unchanged. Each build of `.github/workflows/release.yml` (every published release, every
automatic yt-dlp release and every manual test run) also makes an unsigned MSIX package from the same app folder,
after the zip is done, with the Store identity below. It's kept as the run's **microsoft-store-package** artifact; it isn't attached to the GitHub
release. You upload it to Partner Center, and the Store signs it.

## How the Store build differs
It's the same `Timestampede.exe`. The app sees that it's running from a package and then:
- **No GitHub update notice or check.** The Store keeps it up to date. Settings shows
  "Version x.y.z (updates come from the Microsoft Store)"; the Help button stays.
- **Keeps its settings and logs in the package's own folder:**
  `%LOCALAPPDATA%\Packages\<package family name>\LocalCache\Roaming\StreamTimestamper`. Inside a package, Windows
  redirects writes to `%APPDATA%` to exactly that folder. Using it directly means "Open settings folder",
  "Open log folder" and the speech-model folder show the real files in File Explorer, which runs outside the
  package. Results stay in `Documents\Stream Timestamps`, which isn't redirected.
- **Doesn't set its own taskbar ID,** so the running window and the Start menu entry share one taskbar icon.

A Store copy and a zip copy keep separate settings.

## Version numbers
The package version is `1.x.y.0` for app version `0.x.y` (0.14.0 → 1.14.0.0). The Store needs the last part to be
0, and each submission to have a higher version than the one before. If `version.py` ever reaches 1.0.0, the build
stops with a message so the mapping can be decided then (`msix_version()` in `.github/scripts/make_msix.py`).

## Store identity
The package is built with the identity Partner Center reserved for Timestampede (Product management → Product
identity):

| Partner Center field | Value |
|---|---|
| Package/Identity/Name | `Ardiberen.Timestampede` |
| Package/Identity/Publisher | `CN=D52EE124-07B4-48F9-89A1-F7A04FD1FF8D` |
| Package/Properties/PublisherDisplayName | `Ardiberen` |

They're in `.github/scripts/make_msix.py` (`IDENTITY_NAME`, `IDENTITY_PUBLISHER`, `PUBLISHER_DISPLAY_NAME`). They
aren't secret: every installed copy's manifest shows them. If Partner Center ever shows different values, change
them there.

## Getting the package
- **Test run:** GitHub → **Actions → Release build → Run workflow** (pick the branch), wait for it to finish, then
  download **microsoft-store-package** at the bottom of the run's page.
- **Release:** every published release's run has the same artifact.

GitHub hands out artifacts as a `.zip`. Unzip it to get `Timestampede-1.x.y.0-x64.msix`.

## Testing it on your PC before submitting
The package is unsigned, so Windows won't install it by double-clicking. Use Developer Mode, which registers the
unpacked package and gives it the same package identity and folder redirection as a Store install:

1. **Settings → System → For developers → Developer Mode: On.** On Windows 10 it's under Update & Security.
2. In PowerShell, in the folder with the `.msix`:
   ```powershell
   $msix = Get-Item .\Timestampede-*-x64.msix
   Copy-Item $msix "$env:TEMP\timestampede-msix.zip" -Force
   Expand-Archive "$env:TEMP\timestampede-msix.zip" "$env:USERPROFILE\TimestampedeMsixTest" -Force
   Remove-Item "$env:USERPROFILE\TimestampedeMsixTest\AppxBlockMap.xml", "$env:USERPROFILE\TimestampedeMsixTest\[[]Content_Types[]].xml" -ErrorAction SilentlyContinue
   Add-AppxPackage -Register "$env:USERPROFILE\TimestampedeMsixTest\AppxManifest.xml"
   ```
   If Windows Security's **Controlled folder access** is on, it blocks the new exe from saving in Documents the
   first time: open Windows Security → **Protection history**, pick the "Protected folder access blocked" entry
   for Timestampede.exe and click **Allow on device**. (The zip copy needs the same once; it's a different exe.)
3. Start **Timestampede** from the Start menu (not from that folder; it needs to start as a package), then check:
   - [ ] The Start menu and taskbar show the app's icon, and the running window sits on that same taskbar icon.
   - [ ] **Settings:** no "Updates" row; "Version … (updates come from the Microsoft Store)"; **Help & report a
         problem** opens the GitHub help page.
   - [ ] **Settings → Open settings folder** opens `…\AppData\Local\Packages\<…>\LocalCache\Roaming\StreamTimestamper`
         with `settings.json` in it.
   - [ ] Save a Gemini API key, close the app, start it again: the key is still there.
   - [ ] Do a run (AI chat mode works without a key). On the Results page: **Open in Notepad**, **Show in folder**
         and **Copy all** work.
   - [ ] **Open log folder** (Run page) shows the run's log file, and **Open Transcripts folder** opens too.
   - [ ] **Report this result** (Results page) opens your email app with the report filled in, and **Open a
         GitHub issue** opens the browser.
   - [ ] Transcribe a short stream on your PC: the speech model downloads and lands in that settings folder's
         `models` folder.
4. Remove it afterwards:
   ```powershell
   Get-AppxPackage *Timestampede* | Remove-AppxPackage
   ```
   The package's settings folder goes with it. `Documents\Stream Timestamps` stays.
5. Optional: turn Developer Mode off again.

**Optional extra check:** the **Windows App Certification Kit** (part of the Windows SDK installer: tick only
"Windows App Certification Kit") runs the same technical tests as the Store. It has to install the package, so the
package must be signed first, with a test certificate whose subject matches the package's Publisher. Partner
Center runs these tests on every submission anyway.

## Submitting
- **Packages:** upload the `.msix`.
- **Privacy policy URL:** <https://github.com/ardiberen/Timestampede/blob/main/PRIVACY.md>
- **Generative AI:** say that the product uses live generative AI, both in the Partner Center question and in the
  Store description. For example: "Uses Google's Gemini AI, with your own free API key, to find each caller's
  segment and write short summaries."
- **Restricted capability `runFullTrust`:** the justification can say: "Timestampede is a desktop (Win32) app
  packaged with MSIX. It needs full trust to run as a normal desktop program: file dialogs, opening results in
  Notepad and File Explorer, and running its bundled helper programs."
- **Reports (policy 11.16):** the Results page's **Report this result** button sends reports to
  streamtimestamper.help@protonmail.com or a GitHub issue. Reply to them and fix or tighten what they point
  out: the policy asks you to act on reports.
- **Notes for certification** (the testers need a way in without your API key): "No account needed. In the left
  sidebar, set 'Timestamps with' to 'AI chat', paste a YouTube live stream link on the Run page, press Start; the
  app prepares text: on the Results page, '1. Copy for AI chat', paste it into any AI chat, copy the chat's answer, then '2. Paste the answer'. The Gemini mode needs a
  free key from aistudio.google.com/apikey."
- **Age rating questionnaire:** answer for AI-generated text and for content from the internet (YouTube
  transcripts).

## Keeping the Store copy working
The GitHub zips get a new version automatically when yt-dlp updates for a YouTube change. Store copies only update
after a new submission passes certification, which takes hours to a few days. When an automatic release comes
out, download that run's **microsoft-store-package** and submit it.
