# Agent Instructions for Renoise Keybinding Modifications

This document provides instructions for AI agents (like Claude Code) to modify Renoise keyboard shortcuts through natural language requests.

## System Overview

This project provides a bidirectional system for managing Renoise keybindings:

```
┌─────────────────┐
│ KeyBindings.xml │  ← Renoise's actual configuration
└────────┬────────┘
         │
         │ export.py (XML → Markdown + Mapping)
         ▼
┌──────────────────────────┐  ┌────────────────────────────┐
│ renoise-shortcuts.md     │  │ renoise-shortcuts.mapping. │
│ (Human/LLM editable)     │  │ json (Machine readable)    │
└───────────┬──────────────┘  └─────────────┬──────────────┘
            │                               │
            │ import.py (Markdown + Mapping → XML)
            ▼                               │
┌─────────────────┐                         │
│ KeyBindings.xml │  ← Updated ─────────────┘
└─────────────────┘
```

**Key Points:**
- The markdown file is **clean and human-readable** (no embedded metadata)
- The mapping file **connects markdown to XML locations** (do not modify this file)
- Changes flow: Edit markdown → Run import.py → XML is updated
- Always re-export after importing to verify changes

## Workflow for Modifying Keybindings

### Standard Workflow

When a user requests a keybinding change, follow these steps:

1. **Export current state**
   ```bash
   python export.py
   ```
   This creates:
   - `output/renoise-shortcuts.md` (editable)
   - `output/renoise-shortcuts.mapping.json` (don't edit)

2. **Edit the markdown file**
   - Open `output/renoise-shortcuts.md`
   - Find the action in the appropriate category/topic
   - Modify the shortcut in the table
   - Save the file

3. **Import changes**
   ```bash
   python import.py
   ```
   This:
   - Detects changes between markdown and mapping
   - Creates automatic backup of XML
   - Writes changes to `KeyBindings.xml`

4. **Verify (optional but recommended)**
   ```bash
   python export.py
   ```
   Re-export to ensure markdown matches XML state

### Example: Change a Single Shortcut

**User Request:** "Change Attach/Detach Mixer View to Command+M"

**Agent Actions:**

1. Run export:
   ```bash
   python export.py
   ```

2. Edit `output/renoise-shortcuts.md`:
   ```markdown
   ## Global

   ### View
   | Shortcut | Action |
   |----------|--------|
   | Command + M | Attach/Detach Mixer View |  ← Changed from "Option + F"
   | Option + D | Attach/Detach Instrument Editor |
   ```

3. Run import:
   ```bash
   python import.py
   ```

4. Verify output shows the change was applied.

### Example: Bind an Unbound Action

**User Request:** "Bind 'Toggle Metronome Precount' to Shift+Command+P"

**Agent Actions:**

1. Run export to find the action:
   ```bash
   python export.py
   ```

2. Find the action in the unbound section and move it to the table:

   **Before:**
   ```markdown
   ### Metronome
   | Shortcut | Action |
   |----------|--------|
   | Command + M | Toggle Metronome |

   **Unbound Actions:**
   - Toggle Metronome Precount
   ```

   **After:**
   ```markdown
   ### Metronome
   | Shortcut | Action |
   |----------|--------|
   | Command + M | Toggle Metronome |
   | Shift + Command + P | Toggle Metronome Precount |

   **Unbound Actions:**
   (empty or other actions)
   ```

3. Run import:
   ```bash
   python import.py
   ```

### Example: Unbind an Action

**User Request:** "Remove the keybinding for 'Recall View Preset 5'"

**Agent Actions:**

1. Run export:
   ```bash
   python export.py
   ```

2. Move the action from the table to the unbound section:

   **Before:**
   ```markdown
   ### View
   | Shortcut | Action |
   |----------|--------|
   | F5 | Recall View Preset 5 |
   | F6 | Recall View Preset 6 |
   ```

   **After:**
   ```markdown
   ### View
   | Shortcut | Action |
   |----------|--------|
   | F6 | Recall View Preset 6 |

   **Unbound Actions:**
   - Recall View Preset 5
   ```

3. Run import:
   ```bash
   python import.py
   ```

### Example: Multiple Changes

**User Request:** "Change all F-key view presets to Command+F1, Command+F2, etc."

**Agent Actions:**

1. Run export:
   ```bash
   python export.py
   ```

2. Edit multiple rows in the markdown:
   ```markdown
   ### View
   | Shortcut | Action |
   |----------|--------|
   | Command + F1 | Recall View Preset 1 |
   | Command + F2 | Recall View Preset 2 |
   | Command + F3 | Recall View Preset 3 |
   | Command + F4 | Recall View Preset 4 |
   | Command + F5 | Recall View Preset 5 |
   ```

3. Run import:
   ```bash
   python import.py
   ```

## Markdown Format Reference

### Structure

```markdown
# Renoise Keyboard Shortcuts
**Version:** 3.5.4
...

## Category Name

### Topic Name
| Shortcut | Action |
|----------|--------|
| Key Combination | Action Name |
| Key Combination | Action Name |

**Unbound Actions:**
- Action Name
- Action Name

---

## Next Category
...
```

### Key Notation

Renoise uses macOS-style key notation:

- `Command` - Command/⌘ key
- `Option` - Option/⌥ key (Alt on other platforms)
- `Shift` - Shift key
- `Control` - Control key
- `+` - Combines keys (e.g., `Command + S`)
- Letter keys: `A`, `B`, `C`, etc.
- Number keys: `1`, `2`, `3`, etc.
- Function keys: `F1`, `F2`, `F3`, etc.
- Special keys: `Space`, `Tab`, `Return`, `Escape`, `Delete`, `Backspace`
- Arrow keys: `Up`, `Down`, `Left`, `Right`

**Examples:**
- `Command + S` - Save
- `Shift + Option + N` - Three-key combination
- `F5` - Single function key
- `Option + Left` - Modifier + arrow key

### Important Rules

1. **Preserve exact action names** - Don't modify the action names, only the shortcuts
2. **Maintain table format** - Keep the pipe-delimited table structure
3. **Alphabetical order** - Keep actions sorted alphabetically within each topic (optional but recommended)
4. **Case sensitivity** - Match the exact capitalization of modifiers (Command, not command)
5. **Spacing** - Use ` + ` (space-plus-space) between key names

## Safety Guidelines

### Always Follow These Rules

1. **Export first**: Always run `python export.py` before making changes
   - This ensures you're working with the latest state
   - Prevents conflicts with manual edits made in Renoise

2. **Use dry-run for verification**:
   ```bash
   python import.py --dry-run
   ```
   - Shows what would change without actually writing
   - Good for verification before committing changes

3. **Backups are automatic**:
   - `import.py` automatically creates timestamped backups
   - Backups are named like `KeyBindings.xml.backup.20260228_153045`
   - Verify backup exists before proceeding with risky changes

4. **Check for conflicts**:
   - Be aware that the same shortcut can't be used for multiple actions in the same context
   - Renoise may override duplicate shortcuts, potentially causing unexpected behavior
   - Consider checking if a shortcut is already in use before assigning it

5. **Re-export for verification**:
   ```bash
   python export.py
   ```
   - After importing, re-export to verify changes
   - Compare the new markdown with your edits
   - Ensures round-trip consistency

### What NOT to Do

1. **Don't modify the mapping file** (`renoise-shortcuts.mapping.json`)
   - This file is generated by export.py
   - Manual edits will be overwritten
   - Only edit the markdown file

2. **Don't skip exports**:
   - Don't edit old markdown files
   - Don't assume the markdown is current
   - Always export first to get the latest state

3. **Don't edit XML directly**:
   - The whole point of this system is to avoid manual XML editing
   - Use the markdown interface instead
   - Manual XML edits will be overwritten if you import after

## Troubleshooting

### Error: "Mapping file not found"

**Cause:** You haven't run export.py yet.

**Solution:**
```bash
python export.py
```

### Error: "XML file not found"

**Cause:** The Renoise version in the mapping doesn't match your current installation.

**Solution:**
```bash
# Re-export with auto-detection
python export.py

# Or specify the correct version
python export.py --version V3.5.4
```

### Warning: "New action found in markdown (not in original mapping)"

**Cause:** You added a new action name that doesn't exist in the original XML.

**Solution:**
- This is usually a typo in the action name
- Check the action name against the original export
- Fix the typo and re-run import

### Verification Failed

**Cause:** The change didn't apply correctly to the XML.

**Solution:**
- Check the console output for specific errors
- Verify the markdown syntax is correct (table format, etc.)
- Try re-exporting and starting over
- Check file permissions on KeyBindings.xml

### Changes Don't Appear in Renoise

**Cause:** Renoise hasn't reloaded the configuration.

**Solution:**
- Restart Renoise
- Keybindings are only loaded at startup

## Advanced Usage

### Dry Run (Preview Changes)

```bash
python import.py --dry-run
```

Shows what would change without actually writing to XML. Good for:
- Previewing complex changes
- Verifying syntax before committing
- Checking for conflicts

### Custom Paths

```bash
# Export to custom directory
python export.py --output ~/Desktop/renoise-shortcuts

# Import from custom paths
python import.py --markdown ~/Desktop/renoise-shortcuts/renoise-shortcuts.md \
                 --mapping ~/Desktop/renoise-shortcuts/renoise-shortcuts.mapping.json
```

### Working with Specific Versions

```bash
# Export from a specific version
python export.py --version V3.5.4

# This is useful if you have multiple Renoise versions installed
```

## Example Agent Response Template

When a user asks to modify keybindings, structure your response like this:

```
I'll help you modify the keybinding for [action]. Let me:

1. Export the current keybindings
2. Make the requested change
3. Import the changes back to Renoise
4. Verify the change was applied

[Run export.py]
[Edit markdown file]
[Run import.py]
[Show success message]

Done! The keybinding for [action] has been changed to [shortcut].

Note: You'll need to restart Renoise for the changes to take effect.
```

## FAQ

**Q: Can I edit the markdown in a text editor?**
A: Yes! That's the whole point. Edit it however you like, then run import.py.

**Q: Will this work on Windows/Linux?**
A: The scripts are cross-platform, but key notation might differ (e.g., "Ctrl" instead of "Command"). Currently optimized for macOS.

**Q: What if I make a mistake?**
A: Automatic backups are created. You can restore from `KeyBindings.xml.backup.*` files. Or just re-export and start over.

**Q: Can I use this to create a custom preset?**
A: Yes! Export, edit extensively, import. You can even save the markdown file as a preset and import it on other machines.

**Q: How do I see all unbound actions?**
A: Run export.py and search the markdown for "**Unbound Actions:**" sections.

**Q: Can I add new actions?**
A: No, you can only modify existing actions defined in the XML. New actions must be added through Renoise's scripting system.

## Summary

**For most requests, follow this simple pattern:**

1. `python export.py` - Get current state
2. Edit `output/renoise-shortcuts.md` - Make changes
3. `python import.py` - Write changes back
4. Restart Renoise - Load new keybindings

That's it! The system handles all the complex XML manipulation for you.
