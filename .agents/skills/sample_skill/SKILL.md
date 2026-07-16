---
name: sample_skill
description: A template skill to showcase how workspace customizations are defined.
---

# Sample Skill

This is a template skill to demonstrate how workspace-specific skills can be defined. 
You can create additional folders under `.agents/skills/<skill_name>/` containing a `SKILL.md` file to instruct the agent on specific workflows or commands.

## How to Customize

1. **Frontmatter**: Every `SKILL.md` must have standard YAML frontmatter with `name` and `description` fields.
2. **Body**: Add instructions in markdown format. These will be loaded when the skill is triggered.
3. **Helper files**: You can add optional subdirectories like `scripts/`, `examples/`, `resources/`, or `references/` if your skill requires them.
