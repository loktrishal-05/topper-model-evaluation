# TOPPER media generation prompts

Status: source generation prompts retained for future replacements. User-supplied clips have been converted and wired into the app. Six opaque icon backgrounds were cleaned with the built-in imagegen tool. See docs/frontend-media-manifest.json for actual source mappings.
Use DESIGN_DIRECTION.md as the visual contract. Supplied dark clips are motion references, not accepted light-theme production assets.

| Use | Clips / images | Save as |
|---|---|---|
| Landing hero | 3 × 8s; problem → transformation → resolved | public/media/landing-1.mp4, landing-2.mp4, landing-3.mp4 |
| Sign-in background | 2 × 8s seamless loops | public/media/signin-1.mp4, signin-2.mp4 |
| Sign-up/access background | 2 × 8s seamless loops | public/media/signup-1.mp4, signup-2.mp4 |
| Logo full + mark | 2 transparent PNG images | public/brand/logo.png, logo-mark.png |
| Feature/navigation icons | 12 transparent PNG images | public/brand/{projects,overview,experiments,datasets,models,artifacts,review,reports,activity,operations,settings,compare}.png |
| Assistant avatar | 0; no assistant implemented | Not needed |

The sign-up clips do not imply public registration exists. The inspected backend has login but no public sign-up endpoint.

## Generation guidance

Generate landing clips in order. Reuse the prior clip's last frame as the next image reference if supported.
Keep lens, materials, illumination and composition consistent. Generate several takes only if needed to obtain a coherent match.
The no-text restriction applies to video and icon art; the full logo is the deliberate static exception.
Loop instructions are acceptance criteria, not guarantees from a generator: inspect the seam afterward.
Do not reuse the supplied clip containing faces or the dark lightning footage under a light veil.

## Seven copy-paste video prompts

### landing-1.mp4: Act 1: scattered samples

> Show eight unmarked translucent specimen tiles at irregular angles on a pale mineral laboratory table. They represent separate evaluation outputs before comparison. Small restrained teal edge details connect the same material family, but the specimens remain separated. A slow lateral dolly reveals depth without implying failure or chaos. Main geometry occupies the right 55%; the left 45% remains bright, quiet and uncluttered for live HTML copy. End with a stable wide composition that can lead into alignment. Use this exact palette: mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417. Bright premium daylight grade; light surfaces dominate. Cinematic physically plausible ceramic, frosted optical glass and satin metal; teal is the only strong accent. 16:9, 1920×1080 or higher, 24fps, exactly 8 seconds, no audio. Slow steady camera with smoothly eased movement, no cuts. No text, letters, numbers, logos, watermarks, faces, people, interface screenshots or readable markings. No black background, lightning, neon, flashing, crowded particles or dramatic exposure shifts.

### landing-2.mp4: Act 2: alignment

> Continue the exact specimen material, lighting, table and camera height from landing-1. The unmarked tiles gently slide into paired lanes through an optical alignment frame. One thin teal guide sweeps steadily across their edges; nothing flashes or bursts. Motion shows organization and comparison, not automatic approval. End with precisely arranged blank paired samples, viewed from the same wide three-quarter angle. Right 55% carries the movement; left 45% stays bright and quiet. Use the previous clip's last frame as the image reference when supported. Use this exact palette: mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417. Bright premium daylight grade; light surfaces dominate. Cinematic physically plausible ceramic, frosted optical glass and satin metal; teal is the only strong accent. 16:9, 1920×1080 or higher, 24fps, exactly 8 seconds, no audio. Slow steady camera with smoothly eased movement, no cuts. No text, letters, numbers, logos, watermarks, faces, people, interface screenshots or readable markings. No black background, lightning, neon, flashing, crowded particles or dramatic exposure shifts.

### landing-3.mp4: Act 3: traceable evidence

> Continue the exact paired specimens from landing-2. Show a resolved, orderly arrangement of translucent evidence layers on a porcelain pedestal with restrained teal alignment edges. The objects are stationary; a subtle soft daylight reflection completes one slow cycle and returns to its initial state. Locked camera. Right 55% contains the arrangement, left 45% stays bright and empty. No trophy, tick mark, score or success badge. Seamless loop: match first and last frames in composition, object position, light and exposure. Use landing-2's final frame as reference when supported. Use this exact palette: mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417. Bright premium daylight grade; light surfaces dominate. Cinematic physically plausible ceramic, frosted optical glass and satin metal; teal is the only strong accent. 16:9, 1920×1080 or higher, 24fps, exactly 8 seconds, no audio. Slow steady camera with smoothly eased movement, no cuts. No text, letters, numbers, logos, watermarks, faces, people, interface screenshots or readable markings. No black background, lightning, neon, flashing, crowded particles or dramatic exposure shifts.

### signin-1.mp4: Quiet optical bench

> A nearly still optical alignment instrument made of frosted glass and satin metal stands at the far left of a pale laboratory table. One faint teal reflection breathes slowly and completes a cycle. Centre 50% remains bright, almost textureless and empty behind the sign-in form; details stay at the edges. Trustworthy, quiet and spacious. Locked camera. Seamless loop: first frame equals last frame, with matching illumination. Use this exact palette: mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417. Bright premium daylight grade; light surfaces dominate. Cinematic physically plausible ceramic, frosted optical glass and satin metal; teal is the only strong accent. 16:9, 1920×1080 or higher, 24fps, exactly 8 seconds, no audio. Slow steady camera with smoothly eased movement, no cuts. No text, letters, numbers, logos, watermarks, faces, people, interface screenshots or readable markings. No black background, lightning, neon, flashing, crowded particles or dramatic exposure shifts.

### signin-2.mp4: Calibrated layers

> Several thin unmarked frosted-glass specimen layers rest in a neat stack near the far right edge, illuminated by diffuse morning light. A tiny teal edge highlight completes one slow cyclic reflection. Preserve the same scale, exposure and lens as signin-1 so crossfading is gentle. Centre 50% stays bright, quiet and empty behind the form. Locked camera, seamless loop with matching first/last frames. Use this exact palette: mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417. Bright premium daylight grade; light surfaces dominate. Cinematic physically plausible ceramic, frosted optical glass and satin metal; teal is the only strong accent. 16:9, 1920×1080 or higher, 24fps, exactly 8 seconds, no audio. Slow steady camera with smoothly eased movement, no cuts. No text, letters, numbers, logos, watermarks, faces, people, interface screenshots or readable markings. No black background, lightning, neon, flashing, crowded particles or dramatic exposure shifts.

### signup-1.mp4: A place at the bench

> An orderly light laboratory bench has a paired optical frame on the left. One unmarked translucent tile gently settles into an open place alongside the others, suggesting joining a shared workspace. Use a complete slow cycle that returns to the original resting position with no abrupt reset. Keep the right 55% bright, nearly textureless and empty for the access/onboarding form. Warmly welcoming without people. Locked camera, seamless loop, first and last frames identical. Use this exact palette: mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417. Bright premium daylight grade; light surfaces dominate. Cinematic physically plausible ceramic, frosted optical glass and satin metal; teal is the only strong accent. 16:9, 1920×1080 or higher, 24fps, exactly 8 seconds, no audio. Slow steady camera with smoothly eased movement, no cuts. No text, letters, numbers, logos, watermarks, faces, people, interface screenshots or readable markings. No black background, lightning, neon, flashing, crowded particles or dramatic exposure shifts.

### signup-2.mp4: Shared alignment

> Two understated frosted-glass alignment structures share one thin teal guide at the left edge of a spacious porcelain laboratory table. Light reflections shift subtly in a complete cycle; the structures stay still. Welcoming, collaborative and calm. Match signup-1's camera, daylight exposure and materials. Keep right 55% bright, quiet and empty for live form text. Locked camera, seamless first/last frame match. Use this exact palette: mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417. Bright premium daylight grade; light surfaces dominate. Cinematic physically plausible ceramic, frosted optical glass and satin metal; teal is the only strong accent. 16:9, 1920×1080 or higher, 24fps, exactly 8 seconds, no audio. Slow steady camera with smoothly eased movement, no cuts. No text, letters, numbers, logos, watermarks, faces, people, interface screenshots or readable markings. No black background, lightning, neon, flashing, crowded particles or dramatic exposure shifts.

## Static logo prompts

### logo.png: full lockup

> Create a precise flat vector-style brand lockup for TOPPER, a model-evaluation workbench. A compact mark of paired specimen planes aligned by a short calibration guide sits to the left of the exact word TOPPER, uppercase, using the clear sturdy geometry of Bricolage Grotesque. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; visible mark and lettering #183337 with one restrained #126B62 alignment detail. Transparent background, 2400×800 PNG, generous clear space, no tagline, no mockup, no shadows, no gradients, no glow, no extra words, no watermark. Keep recognizable at small size.

Generated lettering must be checked. If it is distorted, use the mark-only image and render the word TOPPER in live HTML rather than ship broken text.

### logo-mark.png: mark only

> Create the exact same compact mark as the full TOPPER lockup: two paired specimen planes aligned by one short calibration guide, simple flat vector-style silhouette, no lettering. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; #183337 primary geometry and one restrained #126B62 guide. Transparent background, 1024×1024 PNG, centered with 15% clear space, no letters, numbers, text, watermark, shadow, gradient or mockup. Recognizable at 24px.

## Consistent icon family

Shared style line (already prefixed to every copy-paste prompt): Flat technical icon family, 256×256 transparent PNG, consistent optical size within 24px inset, 2px stroke at a 48px design grid, rounded 2px stroke joins, no shadows, no gradients, no 3D, no letters/numbers/text or watermark. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; primary visible stroke #183337 and exactly one small accent element #126B62. Do not fill transparent background.

These are optional brand artwork; retain installed Phosphor icons for keyboard controls and utility actions rather than wait for generated PNGs.

### projects.png

> Flat technical icon family, 256×256 transparent PNG, consistent optical size within 24px inset, 2px stroke at a 48px design grid, rounded 2px stroke joins, no shadows, no gradients, no 3D, no letters/numbers/text or watermark. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; primary visible stroke #183337 and exactly one small accent element #126B62. Do not fill transparent background. Depict three stacked specimen trays. Match the exact family style and stroke weight. Keep the shape simple and unambiguous.

### overview.png

> Flat technical icon family, 256×256 transparent PNG, consistent optical size within 24px inset, 2px stroke at a 48px design grid, rounded 2px stroke joins, no shadows, no gradients, no 3D, no letters/numbers/text or watermark. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; primary visible stroke #183337 and exactly one small accent element #126B62. Do not fill transparent background. Depict three vertical measurement bars with no numerals. Match the exact family style and stroke weight. Keep the shape simple and unambiguous.

### experiments.png

> Flat technical icon family, 256×256 transparent PNG, consistent optical size within 24px inset, 2px stroke at a 48px design grid, rounded 2px stroke joins, no shadows, no gradients, no 3D, no letters/numbers/text or watermark. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; primary visible stroke #183337 and exactly one small accent element #126B62. Do not fill transparent background. Depict a simple laboratory flask. Match the exact family style and stroke weight. Keep the shape simple and unambiguous.

### datasets.png

> Flat technical icon family, 256×256 transparent PNG, consistent optical size within 24px inset, 2px stroke at a 48px design grid, rounded 2px stroke joins, no shadows, no gradients, no 3D, no letters/numbers/text or watermark. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; primary visible stroke #183337 and exactly one small accent element #126B62. Do not fill transparent background. Depict three aligned blank specimen tiles. Match the exact family style and stroke weight. Keep the shape simple and unambiguous.

### models.png

> Flat technical icon family, 256×256 transparent PNG, consistent optical size within 24px inset, 2px stroke at a 48px design grid, rounded 2px stroke joins, no shadows, no gradients, no 3D, no letters/numbers/text or watermark. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; primary visible stroke #183337 and exactly one small accent element #126B62. Do not fill transparent background. Depict one calibration cube. Match the exact family style and stroke weight. Keep the shape simple and unambiguous.

### artifacts.png

> Flat technical icon family, 256×256 transparent PNG, consistent optical size within 24px inset, 2px stroke at a 48px design grid, rounded 2px stroke joins, no shadows, no gradients, no 3D, no letters/numbers/text or watermark. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; primary visible stroke #183337 and exactly one small accent element #126B62. Do not fill transparent background. Depict a specimen storage box. Match the exact family style and stroke weight. Keep the shape simple and unambiguous.

### review.png

> Flat technical icon family, 256×256 transparent PNG, consistent optical size within 24px inset, 2px stroke at a 48px design grid, rounded 2px stroke joins, no shadows, no gradients, no 3D, no letters/numbers/text or watermark. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; primary visible stroke #183337 and exactly one small accent element #126B62. Do not fill transparent background. Depict two paired sample frames under a simple magnifying lens. Match the exact family style and stroke weight. Keep the shape simple and unambiguous.

### reports.png

> Flat technical icon family, 256×256 transparent PNG, consistent optical size within 24px inset, 2px stroke at a 48px design grid, rounded 2px stroke joins, no shadows, no gradients, no 3D, no letters/numbers/text or watermark. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; primary visible stroke #183337 and exactly one small accent element #126B62. Do not fill transparent background. Depict a blank document with a folded corner and no writing. Match the exact family style and stroke weight. Keep the shape simple and unambiguous.

### activity.png

> Flat technical icon family, 256×256 transparent PNG, consistent optical size within 24px inset, 2px stroke at a 48px design grid, rounded 2px stroke joins, no shadows, no gradients, no 3D, no letters/numbers/text or watermark. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; primary visible stroke #183337 and exactly one small accent element #126B62. Do not fill transparent background. Depict a clock face with hands but no numerals. Match the exact family style and stroke weight. Keep the shape simple and unambiguous.

### operations.png

> Flat technical icon family, 256×256 transparent PNG, consistent optical size within 24px inset, 2px stroke at a 48px design grid, rounded 2px stroke joins, no shadows, no gradients, no 3D, no letters/numbers/text or watermark. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; primary visible stroke #183337 and exactly one small accent element #126B62. Do not fill transparent background. Depict a simple calibration gear. Match the exact family style and stroke weight. Keep the shape simple and unambiguous.

### settings.png

> Flat technical icon family, 256×256 transparent PNG, consistent optical size within 24px inset, 2px stroke at a 48px design grid, rounded 2px stroke joins, no shadows, no gradients, no 3D, no letters/numbers/text or watermark. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; primary visible stroke #183337 and exactly one small accent element #126B62. Do not fill transparent background. Depict three adjustment sliders without labels. Match the exact family style and stroke weight. Keep the shape simple and unambiguous.

### compare.png

> Flat technical icon family, 256×256 transparent PNG, consistent optical size within 24px inset, 2px stroke at a 48px design grid, rounded 2px stroke joins, no shadows, no gradients, no 3D, no letters/numbers/text or watermark. Use mineral off-white #F3F6F4, pale mint #E5EFEC, porcelain #FAFCFB, smoked petrol ink #183337, calibration teal #126B62, restrained semantic green #236B45 and ochre #815417; primary visible stroke #183337 and exactly one small accent element #126B62. Do not fill transparent background. Depict two parallel specimen lanes joined by one short guide. Match the exact family style and stroke weight. Keep the shape simple and unambiguous.

## Conversion after approval and accepted media

Keep source files untouched. Convert derived copies into public/media:
- H.264 MP4, yuv420p, faststart, no audio.
- VP9 WebM, no audio.
- JPEG poster from a carefully selected stable frame.
- WEBP derived versions of accepted static PNG logos/icons. Keep transparent alpha.
- Verify duration, resolution, audio absence, successful decoding and the poster paths.

Example commands (templates, not executed):

```powershell
ffmpeg -i source.mp4 -an -c:v libx264 -crf 23 -preset medium -pix_fmt yuv420p -movflags +faststart public/media/landing-1.mp4
ffmpeg -i source.mp4 -an -c:v libvpx-vp9 -crf 32 -b:v 0 public/media/landing-1.webm
ffmpeg -ss 1 -i source.mp4 -frames:v 1 -q:v 2 public/media/landing-1.jpg
ffmpeg -i public/brand/logo.png -c:v libwebp -quality 90 public/brand/logo.webp
```

Repeat with each approved filename. Do not upscale existing 720p sources and label them native 1080p.
For the selected pinned-video archetype (b), no frame-sequence extraction is needed.
If the user later chooses (a), concatenate the three matching accepted clips first, then extract 10fps WEBP frames; verify the actual 200–260 count, exact filename pattern and <12MB total before coding its canvas loader.

## Acceptance checklist for delivered sources

| Check | Current status |
|---|---|
| Three coherent daylight landing acts | Replacement sources not yet generated |
| Two calm sign-in loops | Not yet supplied |
| Two calm access/onboarding loops | Not yet supplied |
| No baked-in video text, faces or logos | New sources must be inspected |
| Native 1080p+, 16:9, 8 seconds, 24/30fps | Supplied sources are 720p / 24fps / 8s |
| No audio | Supplied sources contain audio streams; derived web assets must strip them |
| Resolved/auth first-last frame match | Not yet measured |
| Static logo lettering and icon consistency | Not yet generated |
