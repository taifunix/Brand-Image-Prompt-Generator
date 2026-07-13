# Decision Card

The Decision Card is the sole manual-render handoff. It is English-only and
contains no raw post, internal reasoning, competing concepts, or unapproved
facts.

```markdown
# Decision Card
## Target ChatGPT Project
## Active Project Sources (already uploaded)
## Prompt
## Acceptance checklist
## Do not change
```

For profiles with persistent ChatGPT Project Sources, the Card names the active
minimal subset; it does not ask the operator to upload the same assets again.
For a profile without persistent Sources, the heading remains `Upload exactly
these files`. The active asset set is:

1. canonical character reference, always;
2. helper or mascot reference only when used;
3. one additional pose, rendering, project, UI, or logo reference only when
   critical.

The active manifest never contains more than three references. It may point to
a larger permanent Project Source set — for example the full eight-file
Navigator reference pack — but it never asks the renderer to treat every source
as equally active for one render. ChatGPT Project Instructions provide
permanent brand policy; the Decision Card is the fixed decision for one render
and overrides no profile locks.

Each active source is named twice: with its stable `asset_id` in the manifest
and with its exact basename (for example, `AI_SPARK_REFERENCE.png`) inside the
render prompt. This prevents a renderer from treating `AI_SPARK` or a panel
title as an ambiguous reference. A profile can declare `helper_assets` to map
each helper ID to its dedicated canonical reference file; a selected helper is
then automatically included in the active set.
