SPACING AND TYPE (not cramped, page scroll is allowed on every page except where noted)
- Body 15px/1.6. Nav 14px/500. h1 28-30px/700. Section title 20px. Card title 17-18px/600. Small text 13px, never below 12px.
- Card padding 24px, grid gap 24px, radius 14px, section spacing 32px. Buttons 40px high, inputs 44px high.
- Content container max-width 1240px centred, padding 32px (20px mobile). The page scrolls normally. No heading above 32px in the app (landing hero excepted).

COLOURS (solid only)
Neutrals: --bg #FAF9F6, --surface #FFFFFF, --surface-2 #F2F0EB, --border #E7E4DC, --text #1B2621, --muted #66726B.
Brand: --emerald #1A6B4F (dark #0F3D2E, tint #E4F0EA), --gold #B98A3E (ink #8A6224, tint #F7EEDB).
Page accents (each page sets --accent, --accent-dark, --accent-tint via <body data-page="...">):
  dashboard/bmi/goal: emerald
  workout:  #2F5FA8 / dark #1E3F73 / tint #E5EEF9
  diet:     #C2622D / dark #8E4318 / tint #FBEADD
  recovery: #1F8A8A / dark #0F5C5C / tint #DFF1F0
  progress: #7B4FA3 / dark #53317A / tint #EEE6F6
Meal slot colours: breakfast amber #C98A2B, lunch teal #1F8A8A, dinner plum #7B4FA3, snack coral #C4584E (each with a tint).
BMI: blue / emerald / amber / coral.
Theme: light only. Set the light theme before first paint and persist "light" in localStorage; ignore saved dark preferences and operating-system dark mode.

PAGE HEADER PATTERN
Every app page starts with a solid --accent-dark band (radius 16px, padding 28px 32px) containing: small gold eyebrow, white h1, one muted-white line, and the primary action on the right. Content cards sit below on --bg.

INTERACTION
- Transitions 150-250ms ease on hover, selection, checkbox, progress bars, and tab/day switching.
- Cards: border shifts to --accent on hover. Selected items: 2px --accent border, --accent-tint background, check badge.
- Respect prefers-reduced-motion.

CONTENT RULES
- Never use strikethrough on completed items (muted text + check only).
- Never show placeholder chips like "Muscle not mapped" or "Rest as needed". Show a chip only when real data exists.
- Never show an unrelated photo. If no matching media exists, show a clean labelled placeholder.
- Encouraging language only, no guilt wording. Calories are estimates.
