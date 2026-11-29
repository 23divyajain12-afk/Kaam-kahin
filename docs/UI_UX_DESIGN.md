# UI / UX Design

A minimal, voice-first interface for people who may read slowly, use a cheap phone in sunlight, and have never used a marketplace app. The design has one memorable element, the **Bol button**, and one carefully quiet component that carries the trust story, the **parchi** (the confirmation slip). Everything else steps back.

## 1. Who and what

| | |
|---|---|
| Primary users | Daily-wage and migrant workers, small contractors in Pune |
| Devices | Mid/low-end Android, mobile Chrome, patchy 4G, outdoors in glare |
| Languages | Hindi, Marathi, English, with Devanagari treated as first-class |
| Primary job | Say what you need or can do, then tap one clear button to confirm |
| Emotional goal | "This is fair and I understand what I am agreeing to" |

Design consequence: speech first, one decision per screen, big numbers, words next to every icon, and a visible record of every promise.

## 2. Concept: limewash and the contractor's chit

The visual world comes from the sites these users work on.

- **Chuna** (limewash): the cool, chalky off-white of a freshly painted wall becomes the background.
- **Neel** (indigo): the blue traditionally added to limewash, and the colour of a worker's pen ink, becomes the text and structure.
- **Haldi** (turmeric): one saturated yellow reserved for speaking. If it is yellow, you can talk to it.
- **Parchi**: the paper chit a contractor writes an amount on. Every agreement is shown as one.

### Design review against defaults

First instinct was a warm cream page with a terracotta accent and a serif headline. That is the stock "friendly craft" look and says nothing about this product, so it was replaced. Other defaults rejected:

| Default avoided | Replacement |
|---|---|
| Cream background + clay accent | Cool limewash background + indigo ink, yellow only for voice |
| Rows of identical rounded cards | Lists are plain ruled rows; only the focused item becomes a sheet |
| ALL-CAPS tracked eyebrow labels | Sentence case, label only when the screen needs it |
| Monospace for small data | Single humanist family; tabular numerals for money |
| One radius everywhere | Radius follows role (see §5) |
| Fade-up on every section | One orchestrated moment plus motion that answers a tap |
| Numbered 01/02/03 decoration | Numbers only where order is real (assignment progress) |

## 3. Design tokens

### Colour

| Token | Light | Dark | Use |
|---|---|---|---|
| `--chuna` | `#F2F5F3` | `#10142A` | Page background |
| `--kagaz` | `#FFFFFF` | `#181E3A` | Sheets, parchi, inputs |
| `--neel` | `#232F73` | `#AEBBFF` | Primary actions, links, structure |
| `--syahi` | `#151A2E` | `#EEF1F8` | Body text (ink) |
| `--dhuan` | `#5B6478` | `#9AA3BA` | Secondary text |
| `--rekha` | `#D8DDE6` | `#2A3158` | Dividers, input borders |
| `--haldi` | `#F2A900` | `#F2A900` | Voice only: Bol button, listening state |
| `--hara` | `#1F7A4D` | `#5CCB93` | Confirmed, paid, success |
| `--laal` | `#C2332B` | `#FF8A80` | Errors, destructive |

Contrast: `--syahi` on `--chuna` ≈ 16:1; `--dhuan` on `--chuna` ≈ 5.4:1; ink text on `--haldi` passes AA. Never place white text on `--haldi`.

```css
:root {
  --chuna:#F2F5F3; --kagaz:#FFFFFF; --neel:#232F73; --syahi:#151A2E;
  --dhuan:#5B6478; --rekha:#D8DDE6; --haldi:#F2A900; --hara:#1F7A4D; --laal:#C2332B;
  color-scheme: light dark;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --chuna:#10142A; --kagaz:#181E3A; --neel:#AEBBFF; --syahi:#EEF1F8;
    --dhuan:#9AA3BA; --rekha:#2A3158; --hara:#5CCB93; --laal:#FF8A80;
  }
}
body { background: var(--chuna); color: var(--syahi); }
```

Default to light mode: outdoor glare. Dark is optional and follows the system.

### Typography

One family: **Mukta** (Ek Type). It carries Latin, Devanagari (Hindi and Marathi) with matching weights, so mixed-script lines look like one voice. Fallback: `"Noto Sans Devanagari", system-ui, sans-serif`.

| Role | Size / line-height | Weight |
|---|---|---|
| Money (wage amount) | 56 / 1.1 | 800, tabular numerals |
| Screen title | 32 / 1.3 | 700 |
| Section title | 22 / 1.4 | 700 |
| Body | 18 / 1.65 | 500 |
| Secondary | 16 / 1.6 | 500 |
| Button | 20 / 1.2 | 700 |

Rules: minimum 16 px anywhere. Devanagari needs the generous line-height above; do not tighten it. Line length under 36 characters on mobile. Left-aligned throughout; numbers right-aligned in tables. Subset fonts to the needed weights (500, 700, 800) and `font-display: swap`.

### Space and shape

- 4 px base grid. Page padding 20 px. Vertical rhythm 12 / 20 / 32.
- Touch targets: 48 px minimum, **64 px** for the main action on a screen.
- Radius by role: sheets 24 px top corners; buttons 14 px; inputs 12 px; Bol button full circle; parchi 4 px with a torn bottom edge; status chips 999 px.
- Elevation: no drop shadows on list items. Only the active sheet and the parchi cast a soft shadow, so depth always means "this is the thing to act on".

### Motion tokens

`--ease: cubic-bezier(.2,.8,.2,1)`; durations 120 ms (press), 240 ms (sheet), 600 ms (stamp). All motion disabled under `prefers-reduced-motion`, replaced by instant state changes.

## 4. The memorable element: Bol (बोल)

A large yellow circle docked at the centre of the bottom bar, the only saturated yellow in the app.

| State | Look | Copy under it |
|---|---|---|
| Idle | Haldi disc, ink microphone, slow-breathing ring (4 s, subtle) | बोलिए / बोला / Speak |
| Listening | Disc grows to 96 px; the ring becomes a **brush-stroke waveform** as browser recognition receives speech; interim transcript appears live | सुन रहा हूँ |
| Thinking | Stroke settles into a flat line, three dots | समझ रहा हूँ |
| Speaking | Disc turns neel, white sound arcs | (reply text shown above) |
| Unavailable | Disc grey, hatch pattern, no pulse when browser speech is unsupported or microphone permission is denied | आवाज़ अभी चालू नहीं |

Behaviour: use browser `SpeechRecognition` with `hi-IN`, `mr-IN`, or `en-IN`; show the interim transcript live and send the final recognized text to `/api/agent/message`. Support **press and hold to talk, release to send**, with a tap-to-toggle alternative. Haptic tick on start and end. A cancel zone appears when the finger slides up. Browser `speechSynthesis` speaks replies when available; every reply is also written on screen. No audio is uploaded to the server.

The waveform is the one orchestrated moment on first load: on the landing screen the stroke paints itself once across the screen behind the headline, then rests. It never repeats.

## 5. Layout

Single column, mobile first. On desktop the app stays a centred 440 px column on a plain `--chuna` field; no multi-column dashboards.

```text
┌──────────────────────────┐
│ ‹  Page title        🔔  │  56 px top bar (back, title, notifications)
├──────────────────────────┤
│                          │
│  One task per screen.    │
│  Content scrolls here.   │
│                          │
├──────────────────────────┤
│  काम     ( 🎤 )    मैं   │  bottom bar: 3 items, Bol centred
│ jobs      Bol     profile │
└──────────────────────────┘
```

Bottom bar items (icon **and** word): **काम** (work), **मेरा काम / My work** (assignments), **मैं** (profile). Bol sits between the first two. Employers see **मेरे काम पोस्ट** instead of search.

Lists are ruled rows, not cards:

```text
 पेंटर · हिंजेवाड़ी                    ₹700
 कल, सुबह 9 बजे · 5 लोग चाहिए       प्रति दिन
─────────────────────────────────────────────
 मिस्त्री · बाणेर                       ₹900
 शुक्रवार, सुबह 8 बजे · 2 लोग          प्रति दिन
```

The focused item opens as a bottom **sheet** (24 px top radius, drag handle), not a new page, so the user keeps their place.

## 6. Key screens

### 6.1 Landing (works with no env vars)

```text
┌──────────────────────────┐
│  काम कहीं                │
│                          │
│  बोलिए, काम मिल जाएगा।   │  title, 32 px
│  Speak. Find work.       │
│  Hire people you trust.  │
│                          │
│  ~~~~~ brush stroke ~~~~ │  paints once, then rests
│                          │
│  भाषा चुनें               │
│  [ हिन्दी ] [ मराठी ] [ English ] │  each in its own script, 64 px
│                          │
│  [ खाता बनाएँ ]               │  primary, 64 px
│  [ लॉग इन करें ]              │  secondary
│                          │
│  ⓘ आवाज़ अभी सेट नहीं है।     │  only if /api/health says so
└──────────────────────────┘
```

The setup notice is a single quiet line with `--dhuan` text and an info icon, not a banner. Admin detail (which key is missing) shows only after tapping it.

### 6.2 Create account and log in

Three fields, nothing else.

```text
┌──────────────────────────┐
│ ‹  खाता बनाएँ              │
│                          │
│ आपका नाम                  │
│ [ रमेश कुमार        🎤 ]   │  mic fills the field by voice
│                          │
│ मोबाइल नंबर                │
│ [ +91 | 98765 43210 🎤 ]  │  numeric keypad
│                          │
│ पासवर्ड                    │
│ [ ••••••          दिखाएँ ] │  typed only, no mic
│ कम से कम 6 अक्षर           │
│                          │
│ ☐ मैं नियम मानता/मानती हूँ    │
│                          │
│ [ आगे बढ़ें ]               │  64 px
│ पहले से खाता है? लॉग इन करें  │
└──────────────────────────┘
```

Next screen: "आप क्या हैं?" with two large choices, **मैं काम खोजता/खोजती हूँ** (worker) and **मुझे लोग चाहिए** (employer). Then the voice-or-manual profile and location step.

Rules:
- Name and number can be dictated; the **password field never has a mic** and is never spoken aloud.
- Show/hide uses the word "दिखाएँ / छुपाएँ", not an eye icon alone.
- Hint appears before the user types; errors appear under the field in plain words ("नंबर 10 अंकों का होना चाहिए").
- Login is the same screen with two fields. After 5 wrong tries: "बहुत बार गलत हुआ। 15 मिनट बाद फिर कोशिश करें।"
- "पासवर्ड भूल गए?" opens a short sheet: contact support (demo: operator resets it).
- Remember the mobile number on the device so a returning user only types the password.

### 6.2a My skills (change any time)

Reached from **मैं → मेरे हुनर**, and by Bol at any time ("मुझे टाइल का काम भी आता है").

```text
┌──────────────────────────┐
│ ‹  मेरे हुनर               │
│                          │
│ ★ पेंटिंग        4 साल  ✕ │  primary skill marked with a star
│   दीवार फिनिशिंग   2 साल  ✕ │
│   टाइल           1 साल  ✕ │
│                          │
│ [ + हुनर जोड़ें ]           │
│ या बोलिए: "मुझे प्लंबिंग भी  │
│ आती है"                    │
│                          │
│ बदलाव तुरंत लागू होते हैं।   │
└──────────────────────────┘
```

- Adding opens a sheet of skill pictograms with words; one tap adds it, then asks for years of experience (stepper, optional).
- Removing shows a toast "हटाया · पूर्ववत" for 6 seconds instead of a confirmation dialog; the change is reversible.
- Tap the star to set the primary skill.
- Notes shown once in plain words: "पुराने आवेदन और चुने हुए काम नहीं बदलेंगे।"
- A worker cannot remove their last skill; the screen says "कम से कम एक हुनर चाहिए".
- After any change, the job list refreshes so new matches appear straight away.

### 6.3 Worker home

Top: a one-line greeting and the primary question, "आज कैसा काम चाहिए?", answered by Bol or by tapping a skill row. Below: nearby jobs as ruled rows, nearest first, each with distance. The first visible row is the best match.

### 6.4 Employer: post work by voice

The user speaks; a **draft sheet** rises and fills in as the agent extracts fields. Missing fields show as plain underlined blanks with a tappable prompt ("कितने लोग चाहिए?"), not red errors.

```text
┌──────────────────────────┐
│ आपने कहा                  │
│ "कल सुबह नौ बजे हिंजेवाड़ी │
│  में पाँच पेंटर…"          │
├──────────────────────────┤
│ काम        पेंटिंग        │
│ जगह        हिंजेवाड़ी, पुणे │
│ दिन        कल, 30 नवंबर   │
│ समय        सुबह 9 बजे     │
│ लोग        5              │
│ मज़दूरी    ₹700 प्रति दिन │
│ किसके लिए  ______  ← blank│
├──────────────────────────┤
│ [ पोस्ट करें ]  [ बदलें ] │
└──────────────────────────┘
```

Every row is tappable to edit manually. The same sheet works for voice and manual entry.

### 6.5 Team builder (worker)

Linear and visual: a row of circular slots showing target size, filled with initials as members accept.

```text
  टीम: 3 में से 2
  ( रमेश ✓ )  ( अमित ✓ )  ( + )
  सुरेश को बुलाया…  प्रतीक्षा
  [ और लोग सुझाइए ]
```

Invitations arrive as a sheet: who invited you, the job, the pay offered, and two buttons "टीम में आऊँगा" / "नहीं".

### 6.6 Consent before numbers are shared

When selected, the worker sees one calm screen with one decision.

```text
  आपको चुना गया
  सुनील ठेकेदार · पेंटिंग · हिंजेवाड़ी

  अगर आप हाँ कहेंगे, तो
  आपका नंबर सुनील को दिखेगा
  और उनका नंबर आपको।

  [ हाँ, नंबर साझा करें ]
  [ नहीं ]
```

The consent sentence is never hidden or collapsed and is read aloud by default.

### 6.7 The parchi: agreement slip

The signature component for trust. A white paper strip with a torn bottom edge, a soft shadow, and slight 0.6° rotation so it reads as a physical chit. It is the only component with a rotation or a torn edge.

```text
 ┌────────────────────────────┐
 │ रमेश ↔ सुनील ठेकेदार        │
 │ पेंटिंग · हिंजेवाड़ी · 30 नवं │
 │                            │
 │        ₹ 800               │  56 px, tabular numerals
 │   प्रति दिन, हर मज़दूर को    │  payment basis in words, 22 px
 │                            │
 │  रमेश  ✓ भेजा  10:42        │
 │  सुनील  ⏳ पक्का करना बाकी   │
 ╰┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄╯  torn edge
   [ हाँ, यह सही है ]  [ बदलें ]
```

Design rules:
- **Payment basis is always written in a full sentence** ("हर मज़दूर को" / "पूरी टीम को मिलाकर"). Never abbreviate it.
- Each party's confirmation shows name, tick state and time.
- When both confirm, a **stamp** lands on the slip (see §8) and the status becomes "पक्का".
- A rejected or countered proposal stays in history below as a struck-through, greyed slip so the record is visible.
- The agent reads the slip aloud before the confirm buttons enable.

### 6.8 Assignment progress

The only place numbers are used as order: a horizontal strip of 6 segments, filled in `--neel` as the assignment advances.

`चुना गया → नंबर साझा → भाव तय → पक्का → काम चालू → पूरा`

Current step is labelled; completed steps show a tick. Tapping a step explains it in one sentence.

### 6.9 Rating

After completion: a full-screen question, one at a time.

1. "काम कैसा रहा?" Five large stars (56 px each), each with a word underneath on selection: बहुत खराब, ठीक नहीं, ठीक, अच्छा, बहुत अच्छा.
2. Up to three category questions as thumbs-up/thumbs-down chips ("समय पर पैसा मिला?"), optional.
3. Optional voice comment.
4. Read-back: "रमेश को 5 सितारे। भेजें?"

Ratings are shown on profiles as a number with count ("4.6 · 23 काम") and the most recent short comments.
The category step offers up to three yes/no prompts. A review can be reported from the comment card; flagged reviews immediately stop contributing to the profile averages. On completed work, My work shows "Rate now" until the current party has rated every required counterpart.
The assignment detail shows "Paid" for a payer's claim and "Received" for its payee. These payment actions do not alter the agreement slip.

## 7. Components

| Component | Notes |
|---|---|
| `BolButton` | Five states from §4; detects browser speech support and exposes `onTranscript` |
| `Parchi` | Props: parties, amount, basis, confirmations, status |
| `Row` | Ruled list row, single line title + single line meta + right-aligned value |
| `Sheet` | Bottom sheet, focus trapped, drag to dismiss, `Esc` closes |
| `ConfirmCard` | Renders any pending agent action: readback text, Yes (64 px), No |
| `StatusStrip` | Six-step assignment progress |
| `TeamSlots` | Circular member slots |
| `StarRating` | Large stars with word labels |
| `ServiceNotice` | Quiet one-line notice for `not_configured` services |
| `LangSwitch` | Languages shown in their own script |
| `EmptyState` | Plain sentence + one action |
| `Toast` | Same verb as the button that caused it |

Suggested frontend structure:

```text
frontend/src/
  app/            routes, layout, providers
  features/       auth, jobs, teams, assignments, agreements, ratings, voice
  components/     BolButton, Parchi, Row, Sheet, ConfirmCard, StatusStrip …
  lib/            api.ts, sse.ts, i18n.ts, health.ts, speech.ts
  styles/         tokens.css, base.css
  locales/        hi.json, mr.json, en.json
  public/         manifest.webmanifest, sw.js, icons
```

## 8. Motion

| Moment | Motion | Duration |
|---|---|---|
| Landing, first load only | Brush stroke paints across once, then rests | 1.6 s |
| Press Bol | Disc grows 72 → 96 px, ring becomes waveform | 120 ms |
| Sheet open / close | Slide up with `--ease` | 240 ms |
| Both confirmed | **Stamp**: "पक्का" lands on the parchi (scale 1.4 → 1, slight rotation settle), single haptic | 600 ms |
| Selection tick | Checkmark draws | 180 ms |

No scroll-triggered entrances, no hover effects on rows, no looping decoration except the very slow idle ring on Bol (disabled under reduced motion). Skeleton screens use a static grey block with a single shimmer under 1 s.

## 9. Copy

Principles: plain verbs, sentence case, active voice, one job per sentence. The same action keeps the same name everywhere. Errors say what happened and what to do, with no apology and no blame.

| Moment | Hindi | Marathi | English |
|---|---|---|---|
| Speak prompt | बोलिए | बोला | Speak |
| Find work | काम खोजें | काम शोधा | Find work |
| Post work | काम पोस्ट करें | काम पोस्ट करा | Post work |
| Create account | खाता बनाएँ | खाते तयार करा | Create account |
| Log in | लॉग इन करें | लॉग इन करा | Log in |
| Wrong password | पासवर्ड गलत है। फिर कोशिश करें। | पासवर्ड चुकीचा आहे. पुन्हा प्रयत्न करा. | Password is wrong. Try again. |
| Skill added | हुनर जुड़ गया | कौशल जोडले गेले | Skill added |
| Skill removed | हुनर हटाया · पूर्ववत | कौशल काढले · पूर्ववत | Skill removed · Undo |
| Confirm | हाँ, पक्का करें | हो, पक्के करा | Yes, confirm |
| Change | बदलें | बदला | Change |
| Success toast | पक्का हो गया | पक्के झाले | Confirmed |
| Waiting on other party | सुनील के पक्का करने का इंतज़ार | सुनीलच्या पक्के करण्याची प्रतीक्षा | Waiting for Sunil to confirm |
| Mic denied | माइक की अनुमति नहीं मिली। फ़ोन की सेटिंग में माइक चालू करें; अगर ब्राउज़र आवाज़ नहीं पहचानता, तो टाइप करें। | मायक्रोफोनची परवानगी मिळाली नाही. फोनच्या सेटिंगमध्ये मायक्रोफोन सुरू करा; ब्राउझर आवाज ओळखत नसेल, तर टाइप करा. | Microphone access was denied. Turn it on in phone settings; if this browser does not support speech, type instead. |
| Location denied | जगह नहीं मिली। अपना इलाका बोलकर या चुनकर बताइए। | जागा मिळाली नाही. तुमचा परिसर बोलून किंवा निवडून सांगा. | Location is off. Say or pick your area. |
| Voice not set up | इस ब्राउज़र में आवाज़ की सुविधा नहीं है। आप टाइप करके काम कर सकते हैं। | या ब्राउझरमध्ये आवाजाची सुविधा नाही. तुम्ही टाइप करून काम करू शकता. | Voice is not supported in this browser. You can still type. |
| Offline | इंटरनेट नहीं है। जुड़ते ही आगे बढ़ेंगे। | इंटरनेट नाही. जोडताच पुढे जाऊ. | No internet. We'll continue when you're back online. |

Have native Hindi and Marathi speakers review all strings before the demo. Regional phrasing for money and time matters more than literal translation.

Number formatting: Indian grouping (₹1,25,000), Devanagari or Latin digits per user language setting, default Latin digits for money to avoid misreading.

Empty states: "अभी कोई काम पास में नहीं है। दायरा बढ़ाएँ।" with one button ("दायरा बढ़ाएँ"), never a blank screen.

## 10. Accessibility and low-end performance

- Contrast AA minimum; critical text AAA.
- Visible focus ring: 3 px `--neel` offset 2 px, on every interactive element.
- Never rely on colour alone: confirmed = tick + word; error = icon + sentence.
- All icons paired with text. Icon-only controls get `aria-label`.
- Every spoken reply has the same text on screen.
- Full manual path for every voice action.
- `prefers-reduced-motion`, `prefers-color-scheme`, and text-scaling to 200% supported.
- Initial JS under 150 KB gzip; route-level code splitting; fonts subset; images avoided (pictograms are inline SVG).
- Service worker caches the shell so the landing page opens offline.
- Test on a real ₹8,000 Android phone in sunlight before the demo.

## 11. PWA

`manifest.webmanifest`: name "काम कहीं", `display: standalone`, `theme_color: #F2F5F3`, `background_color: #F2F5F3`, icons 192/512 with maskable. The icon: a yellow disc (Bol) on neel with a single brush stroke.

## 12. Demo-friendly states

- A "Demo" switch (visible only when `SEED_DEMO_DATA=true`) that signs in as a seeded worker or employer with one tap, no typing, so the story can be shown even if SMS is delayed. Real OTP remains the default path.
- Pre-seeded Hinjewadi jobs so the first screen is never empty.
- Voice fallback: if browser speech recognition fails twice or is unsupported, the sheet offers typing instead of looping.
