# Review guide

## What failure looks like here
- **Privacy leak:** a real name, client, email, home path or personal fact in any tracked file.
- An agent prompt that writes private context into a repo or an external service.
- An agent whose `tools` are broader than it needs (for example, a read-only agent with Write).
- An orchestrator routing table that names an agent that doesn't exist, or misses a new one.
- A skill that overwrites the user's existing `~/.yara` files.
- Broken manifest JSON or frontmatter (the plugin fails to load).

## Skip
Wording and style in prompts unless it changes behaviour. Template placeholder text.
