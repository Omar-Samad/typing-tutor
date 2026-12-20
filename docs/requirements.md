ï»¿# Typing Tutor requirements

Software Construction and Development | Engr. Muhammad Umer Haroon | 20 December 2026

## Scope and changes

[Assignment 1](assignment-1.md) preserves the original requirements from commit ebcc435. Team planning moved the desktop prototype to a local browser application. Timed, free and accuracy-focused practice became Time and Words with optional targeted exercises. Correct characters changed from green to white. The curriculum expanded to exactly 120 permanent lessons. The team selected Flask, SQLite, local JSON and vanilla JavaScript. Confirm any required instructor approval of these differences before submission.

### Revision 2 Â· 20 December 2026

Approved for milestones 14â€“21. Add 5,000 words, 1,000 sentences, 300 paragraphs and 150 short stories supplied separately. Keep all content local. Introduce Easy, Medium (default) and Hard. Time accepts all four types. Words accepts random words only. Passage measures elapsed time to complete one authored sentence, paragraph or story without a countdown. Authored text keeps its numbers, punctuation and capitalization. See [the practice contract](practice-content.md) for schemas and compatibility.

Preserve accounts, progress, legacy clients and history. Keep legacy scores separate. Filter history by configuration and compare passages only within the same ID, revision and difficulty. Restart repeats the text. Next Test selects different content if possible. Discard unfinished attempts and deduplicate save retries. The backend accepts expanded and legacy submissions. The revised engine, web screens and supplier collections still require integration.

## Acceptance criteria

1. Register with a name, unique username and email, matching passwords of 8â€“128 characters. Sign in with username or email. Hash passwords and protect writes with CSRF tokens. Isolate private data by session. Never require a network connection after installation.
2. Offer optional Fundamentals above one continuous list. Teach posture, home position, finger assignments, number and letter rows, punctuation, spaces and opposite Shift. Keep all lessons open. Retain a static finger placement guide in Fundamentals. Remove interactive virtual keyboards from Learning and Practice. Use white correct text, red underlined errors, gray remaining text and an amber cursor.
3. Teach home row (1â€“25), upper row (26â€“45), lower row (46â€“60), alphabet (61â€“70), capitals (71â€“80), numbers (81â€“90), punctuation (91â€“100), symbols (101â€“105), sentences (106â€“115) and paragraphs (116â€“120). Finish with at least 90% attempt accuracy at any speed. Preserve a pass after failed repeats and resume at the first incomplete lesson.
4. Time defaults to 30 seconds, with 15/30/60 presets and a 5â€“3600 integer range. Words has 10/30/50/100 presets and a 1â€“1000 range. For random words, numbers and punctuation start off and work independently. Start on the first printable input. Never save a cancelled run. Allow corrections while retaining historical mistakes.
5. Compute net WPM as final correct characters times 12 divided by elapsed seconds. Raw WPM uses all attempts. Accuracy uses correct attempts divided by total attempts. Recompute scores on the server. Browser-submitted counters cannot prove the integrity of a local test.
6. Offer Start or Skip for up to three weak expected characters with at least five attempts and accuracy strictly below 90%. Use only allowed keys. Save drills separately without recursive recommendations.
7. Provide personal history, progress and bests. Rank one qualifying practice result per user for each exact configuration at 90% or better. Sort by speed, accuracy, earlier timestamp and stable ID. Expose only rank, username, WPM and accuracy to signed-in local users.

## Prioritized backlog

| Priority | Owner | Remaining acceptance work |
|---|---|---|
| P0 | Seerat | Integrate content selectors, static placement guide, feedback, form errors, focus and navigation |
| P0 | Omar | Validate supplied files, migrate v1 safely, update APIs and rankings |
| P0 | Kashif | Adapt the engine for Passage, difficulty, Restart and Next Test |
| P0 | Omar and Kashif | Review combined branch changes and rerun the complete suite after integration |
| P0 | All | Review lesson batches, check offline journeys on Windows and verify browser behavior |
| P0 | All | Confirm contribution records, disclosure and instructor requirements, then verify the final archive and narrated video |
| P2 | Team decision | Optional saved preferences and profile editing |

Cloud hosting, multiplayer, remote recovery and mobile typing are outside the current scope.
