# Renoise Keyboard Shortcut Cheatsheet Generator

A bidirectional system for managing Renoise keyboard shortcuts through human-readable markdown files.

## Overview

Renoise stores keyboard shortcuts in `KeyBindings.xml`, which is difficult to read and edit manually. This project provides:

1. **Export**: Convert XML → Markdown (human-readable) + JSON mapping (machine-readable)
2. **Import**: Convert modified Markdown → XML (write back to Renoise config)

This enables:
- 📄 Easy-to-read cheatsheets for quick reference
- ✏️ Simple editing of keybindings in markdown format
- 🤖 AI-assisted keybinding modifications through natural language
- 🔄 Round-trip editing with automatic verification

## Features

- ✅ Pure Python (stdlib only, no dependencies)
- ✅ Auto-detects latest Renoise version
- ✅ Automatic backups before modifying XML
- ✅ Dry-run mode to preview changes
- ✅ Change verification
- ✅ **Collision detection** - Warns about duplicate shortcuts
- ✅ Clean, readable markdown output
- ✅ Preserves unbound actions
- ✅ Fast execution (<1 second)

## Installation

No installation required! Just Python 3.7+ (comes with macOS).

```bash
# Clone the repository
git clone https://github.com/sigma/renoise-cheatsheet.git
cd renoise-cheatsheet

# Verify Python is available
python3 --version
```

## Quick Start

### Generate a Cheatsheet

```bash
# Auto-detect latest Renoise version and export
python3 export.py
```

This creates:
- `output/renoise-shortcuts.md` - Human-readable cheatsheet
- `output/renoise-shortcuts.mapping.json` - Mapping to XML structure

### Modify Keybindings

1. **Export current state:**
   ```bash
   python3 export.py
   ```

2. **Edit the markdown file:**
   Open `output/renoise-shortcuts.md` in any text editor and modify the shortcuts.

   For example, change:
   ```markdown
   | Option + F | Attach/Detach Mixer View |
   ```
   to:
   ```markdown
   | Command + M | Attach/Detach Mixer View |
   ```

3. **Import changes:**
   ```bash
   python3 import.py
   ```

4. **Restart Renoise** to load the new keybindings.

## Usage

### Export Options

```bash
# Auto-detect latest version (default)
python3 export.py

# Specific version
python3 export.py --version V3.5.4

# Custom output directory
python3 export.py --output ~/Desktop/renoise-shortcuts
```

### Import Options

```bash
# Import with automatic backup (default)
python3 import.py

# Preview changes without writing (dry run)
python3 import.py --dry-run

# Custom file paths
python3 import.py --markdown output/renoise-shortcuts.md \
                  --mapping output/renoise-shortcuts.mapping.json

# Skip backup (not recommended)
python3 import.py --no-backup

# Skip verification (not recommended)
python3 import.py --no-verify
```

## Markdown Format

The generated markdown follows this structure:

```markdown
# Renoise Keyboard Shortcuts
**Version:** 3.5.4

## Category Name

### Topic Name
| Shortcut | Action |
|----------|--------|
| Command + S | Save Song |
| Option + F | Attach/Detach Mixer View |

**Unbound Actions:**
- Action Without Shortcut
- Another Unbound Action

---
```

### Key Notation

- `Command` - Command/⌘ key (macOS)
- `Option` - Option/⌥ key (macOS Alt)
- `Shift` - Shift key
- `Control` - Control key
- `+` - Combines keys
- Letters, numbers, F-keys, and special keys (Space, Tab, Return, etc.)

**Examples:**
- `Command + S`
- `Shift + Option + N`
- `F5`
- `Option + Left`

## Examples

### Example 1: Change a Single Shortcut

**Goal:** Change "Attach/Detach Mixer View" from `Option + F` to `Command + M`

```bash
# Export
python3 export.py

# Edit output/renoise-shortcuts.md
# Find: | Option + F | Attach/Detach Mixer View |
# Change to: | Command + M | Attach/Detach Mixer View |

# Import
python3 import.py

# Restart Renoise
```

### Example 2: Bind an Unbound Action

**Goal:** Bind "Toggle Metronome Precount" to `Shift + Command + P`

```bash
# Export
python3 export.py

# Edit output/renoise-shortcuts.md
# Move "Toggle Metronome Precount" from the **Unbound Actions:** section
# to the table with the shortcut:
# | Shift + Command + P | Toggle Metronome Precount |

# Import
python3 import.py

# Restart Renoise
```

### Example 3: Preview Changes

**Goal:** See what would change without modifying the XML

```bash
# Export
python3 export.py

# Edit output/renoise-shortcuts.md
# Make your changes...

# Preview (dry run)
python3 import.py --dry-run

# If everything looks good, import for real
python3 import.py
```

### Example 4: Restore from Backup

**Goal:** Undo changes by restoring from backup

```bash
# Find the backup (they're timestamped)
ls -lt ~/Library/Preferences/Renoise/V3.5.4/KeyBindings.xml.backup.*

# Restore from backup
cp ~/Library/Preferences/Renoise/V3.5.4/KeyBindings.xml.backup.20260228_153045 \
   ~/Library/Preferences/Renoise/V3.5.4/KeyBindings.xml

# Restart Renoise
```

## AI Agent Usage

This project is designed to work with AI coding assistants like Claude Code. See [AGENT_INSTRUCTIONS.md](AGENT_INSTRUCTIONS.md) for detailed instructions on how AI agents can modify keybindings through natural language.

**Example interaction with Claude Code:**

```
You: "Change the mixer view shortcut to Command+M"

Claude Code:
1. Runs export.py
2. Edits the markdown file
3. Runs import.py
4. Verifies the change was applied

Done! Restart Renoise to load the new keybinding.
```

## Project Structure

```
renoise-cheatsheet/
├── export.py                      # XML → Markdown + Mapping
├── import.py                      # Markdown → XML writer
├── AGENT_INSTRUCTIONS.md          # Guide for AI agents
├── README.md                      # This file
├── requirements.txt               # Empty (no dependencies)
├── .gitignore                     # Ignore output/ and backups
└── output/                        # Generated files (gitignored)
    ├── renoise-shortcuts.md       # Editable markdown
    └── renoise-shortcuts.mapping.json  # Mapping to XML
```

## How It Works

### Export Process

1. Auto-detects latest Renoise version (or uses specified version)
2. Parses `KeyBindings.xml` using Python's stdlib XML parser
3. Organizes data by Category → Topic → Bound/Unbound actions
4. **Checks for within-category collisions** (invalid configuration)
5. Generates clean markdown with tables for shortcuts
6. Creates mapping file with XPath expressions to XML locations

### Import Process

1. Parses modified markdown file
2. **Validates no within-category collisions** (same shortcut for multiple actions in one category)
3. Loads mapping file (unchanged from export)
4. Detects changes by comparing markdown with mapping
5. Creates timestamped backup of original XML
6. Applies changes to XML using precise XPath locations
7. Verifies all changes were applied correctly

### Collision Detection

Collision detection prevents invalid keybinding configurations:

- **Within-category collisions** are **BLOCKED**:
  - Same shortcut for different actions in the same category (e.g., both "Save Song" and "Save Song As..." using `Command + S` in "Global")
  - These are invalid - Renoise can't distinguish which action to trigger
  - Import will fail with a clear error message listing the conflicts
  - Must be fixed before import can proceed

- **Across-category collisions** are **ALLOWED**:
  - Same shortcut in different categories is normal and intentional
  - Example: `Command + Up` does different things in "Pattern Editor" vs "Mixer" vs "Sample Editor"
  - Context-dependent shortcuts are how Renoise works
  - Not detected or warned about

Example error when trying to import with collision:
```
❌ Error: Found 1 keyboard shortcut collision(s) within categories!
The same shortcut cannot be used for multiple actions in the same category.

  Command + S in Global:
    - File > Save Song As...
    - File > Save Song...

Please fix these collisions in the markdown file before importing.
```

### Safety Features

- ✅ **Collision prevention** - Blocks imports with within-category shortcut conflicts
- ✅ Automatic timestamped backups before any modification
- ✅ Dry-run mode to preview changes
- ✅ Change verification after writing
- ✅ Detailed error messages with recovery suggestions
- ✅ Round-trip export-import-export consistency checking

## Limitations

- **macOS only** (currently) - Paths and key notation are macOS-specific
- **Read-only new actions** - Can only modify existing actions, not add new ones
- **Single version** - Works with one Renoise version at a time

## Troubleshooting

### "Renoise preferences directory not found"

**Solution:** Ensure Renoise is installed. The preferences should be at:
```
~/Library/Preferences/Renoise/V3.5.4/KeyBindings.xml
```

### "No changes detected"

**Solution:** Make sure you actually modified the markdown file. Check that the shortcuts in the table differ from the original export.

### "Changes don't appear in Renoise"

**Solution:** Restart Renoise. Keybindings are only loaded at startup.

### "Verification failed"

**Solution:**
1. Check the error message for details
2. Verify markdown table syntax is correct
3. Try re-exporting with `python3 export.py`
4. Check file permissions on KeyBindings.xml

### "Warning: New action found in markdown"

**Solution:** This usually means you mistyped an action name. Compare with the original export and fix the typo.

## Contributing

Contributions are welcome! Some ideas for future enhancements:

- [ ] Cross-platform support (Windows, Linux)
- [x] ~~Conflict detection (warn about duplicate shortcuts)~~ - **Implemented!**
- [ ] HTML output using Renoise's existing XSLT styles
- [ ] Diff tool to compare keybindings between versions
- [ ] Search/filter functionality
- [ ] Web-based editor
- [ ] Validation of shortcut conventions
- [ ] Import/export custom presets

## License

MIT License - see LICENSE file for details.

## Credits

Created by Yann Hodique (@sigma)

Inspired by Renoise's built-in XSLT stylesheet for KeyBindings.xml visualization.

## Support

- **Issues:** https://github.com/sigma/renoise-cheatsheet/issues
- **Renoise Forum:** https://forum.renoise.com/
- **Renoise Documentation:** https://tutorials.renoise.com/

## Version History

### 1.0.0 (2026-02-28)
- Initial release
- Export to markdown and JSON mapping
- Import from markdown back to XML
- Automatic backups and verification
- Collision detection for duplicate shortcuts
- AI agent instructions
