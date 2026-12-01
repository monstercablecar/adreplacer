# Source your own documentaries

This guide is included in the source repository; documentary files are not.

## Starter collection

`catalog/hubble.json` records 40 official ESA/Hubble short documentary episodes, their direct MP4/M4V links, exact source-page credits, and license information. The current selection favors narrated Hubblecast episodes over the shorter “Light” news clips. These are astronomy shorts, not a claim of 40 full-length documentaries across many topics.

[ESA/Hubble's usage policy](https://esahubble.org/copyright/) licenses its videos under CC BY 4.0 with clear, visible credit and exceptions for separate assets. The app displays the catalog credit below playback and preserves the film's own credits. Do not imply endorsement. Standalone music and logos have separate restrictions. Re-check the item page and policy before reuse or redistribution.

## Import a film

1. Find a documentary on the creator's site, [Wikimedia Commons](https://commons.wikimedia.org/), an official institutional archive, or a rights-cleared collection.
2. Verify permission to **download and use the specific film**. Free streaming does not establish download or redistribution rights. Do not treat every Internet Archive upload as legally verified.
3. Prefer public-domain works, CC0, CC BY, or CC BY-SA. Review attribution and share-alike conditions. Noncommercial licenses are not equivalent to unrestricted free use. Do not bypass DRM or access controls.
4. Download using the official link. Keep the title, author, exact credit, original page, license URL, and any exceptions with the file.
5. Choose Import videos in the app. For displayed attribution, use a JSON manifest as shown below and Import downloaded catalog instead.
6. The player remembers progress; removing a library entry does not delete the source video.

```json
[
  {
    "file": "my-film.mp4",
    "title": "Documentary title",
    "credit": "Exact attribution required by the rights holder",
    "source": "https://creator.example/film",
    "license": "CC BY 4.0"
  }
]
```

Keep the manifest beside the video. The URL above is an illustrative placeholder, not a suggested film.

## Build a varied rotation

A useful target is 8 space films, 8 nature/ocean films, 8 history/archaeology films, 8 science/engineering films, and 8 culture/human-story films. This is a curation plan, not the contents of the initial astronomy collection. Favor intelligible narration, strong storytelling, and natural stopping points. Retain full attribution and record factual publication dates, since older science documentaries can contain outdated claims.

NASA is another source, but [NASA's media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/) contain third-party exceptions; not every NASA-hosted film or soundtrack is unrestricted. Check each item. Media licenses are separate from this application's PolyForm Noncommercial source license; do not relabel them.

## Before a future GitHub upload

Keep films under `media/` or outside the repository. `.gitignore` excludes common video formats, media contents, state, downloads, and build products. Inspect the staged file list before publishing; ignore rules do not remove previously tracked files. Include code, catalog metadata and this guide only. Publication remains on hold at the user's request.
