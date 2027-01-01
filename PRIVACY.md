# Privacy policy

*Last updated: January 1, 2027. Applies to Timestampede (formerly Stream Timestamper) from the Microsoft Store and
from this project's GitHub Releases page.*

Timestampede is a free, open-source Windows app. It has no accounts, no servers of its own, no ads, no analytics
and no telemetry. The developer never receives anything you do in the app. What the app sends goes straight from
your PC to the services below, and only when you use the feature that needs it.

## What stays on your PC

- **Your settings:** presets, prompts, known names and other options. Your Gemini API key is encrypted with your
  Windows login (Windows DPAPI) before it's saved.
- **Your results:** timestamp lists, transcripts (`.srt`), notes and clip lists, in your output folder
  (`Documents\Stream Timestamps` unless you change it).
- **Logs** of the last 10 runs, with your API key removed, in the app's settings folder.
- **Speech models** for transcribing on your PC, if you download one.
- **Audio** the app downloads to transcribe a stream. It's deleted once the transcript is made.

The app's files stay on your PC until you delete them. Uninstalling the Microsoft Store version removes its
settings folder. Your output folder is kept, because it's yours.

## What is sent, and to whom

### YouTube (Google)
When you give the app a YouTube link, or run the Queue, it asks YouTube for:
- that stream's details,
- its captions,
- or its audio (only when you transcribe it on your PC),
- and, for a channel or playlist link, the list of its videos.

This works like watching YouTube in a browser without signing in. The app never uses your YouTube or Google
account, or any browser cookies. YouTube sees your IP address and which videos were asked for. Google's privacy
policy applies: <https://policies.google.com/privacy>.

### Google Gemini API (only with "Timestamps with: Gemini")
To find the timestamps, the app sends these to Google's Gemini API:
- the transcript of the stream,
- your prompt settings (show name and description, what to look for, known names),
- your API key, which identifies you to Google.

Nothing is sent to Gemini in "AI chat" mode. Google's Gemini API terms decide how Google handles this. With a free
(unpaid) API key, Google says it may use what you send to improve its products, and people at Google may read it.
With a paid key it says it doesn't. See <https://ai.google.dev/gemini-api/terms> and
<https://policies.google.com/privacy>. Don't put anything private in the prompt settings.

### AI chat mode
The app sends nothing. It saves a text file for you to copy into any AI chat you choose (Claude, ChatGPT, the
Gemini website…). That service's own privacy policy applies to what you paste there.

### Hugging Face (only if you download a speech model)
The first time you transcribe with a model size, the app asks before it downloads the model from Hugging Face
(huggingface.co). Hugging Face sees your IP address and which model was downloaded. The app turns off the Hugging
Face library's telemetry. Their policy: <https://huggingface.co/privacy>.

### GitHub (only in copies from the GitHub Releases page)
Those copies check GitHub once a day for a newer version. This sends a request to api.github.com with a generic
app name and no personal information, and you can turn it off in Settings. The Microsoft Store version never does
this, because the Store keeps it up to date. GitHub's policy:
<https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement>.

### Links you click
Buttons like "Open AI Studio", "Open YouTube Studio", "Open AI chat" and "Help & report a problem" open the page in
your web browser. **Report this result** opens your email app (or a GitHub issue in your browser) with a message
naming the result file, its stream link and the app version. Nothing is sent unless you send it. After that, the site's own policy applies.

## Microsoft Store
If you install the app from the Microsoft Store, Microsoft may collect installation and crash information under
its own privacy statement (<https://privacy.microsoft.com/privacystatement>). The app adds nothing to that.

## Children
The app isn't directed at children under 13 and doesn't knowingly collect anything from anyone.

## Changes and contact
Changes to this policy are made in this file, with the date at the top. Its full history is public on GitHub.
Questions: streamtimestamper.help@protonmail.com, or open an issue on
<https://github.com/ardiberen/Timestampede/issues>.
