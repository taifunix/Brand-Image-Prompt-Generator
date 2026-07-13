# Migration Notes

The MVP uses `input/post.txt` and `output/decision-card.md` so it can be tested
without changing TwitterStudio. Production migration replaces these two adapter
boundaries only: read the approved `final_post` from MySQL and write the Card,
run ID, status and manifest back to MySQL. n8n then appends that field to the
Telegram final-post message. The decision core, profile packs and manual
ChatGPT Images workflow remain unchanged.
