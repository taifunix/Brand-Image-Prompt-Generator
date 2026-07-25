# Migration Notes

The file CLI (`input/post.txt` → `output/decision-card.md`) remains the local
development and recovery path. Production now has two live adapters:

1. `mysql-worker` reads approved final-post text and writes only
   `external_text_prompt_*`; n8n sends that final package.
2. `manual-prompt-worker` reads the isolated manual control-chat table and
   writes its prompt/status; the TwitterStudio control bot sends it to the
   final-post chat without creating publication state.

The decision core, local profile packs, and manual ChatGPT Images workflow are
identical across all three entry paths. See
[TwitterStudio integration](integrations/twitterstudio.md) for ownership and
state boundaries.
